"""Score the sealed test set once per retrieval strategy, for retrieval, plain RAG and the full system.

The plain RAG baseline passes the top ranked passages straight to sentence extraction. The full system adds
scope checks, structured timetable matching and attribute grounding.
"""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import platform
import random
from statistics import mean
from tempfile import TemporaryDirectory
from time import perf_counter

from engines.evidence import direct_answer
from faculty_assistant.answering import answer
from faculty_assistant.config import ROOT
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.retrieval import LEXICAL_METHODS, rank
from faculty_assistant.scope import normalize
from faculty_assistant.storage import KnowledgeBase

QUESTIONS = ROOT / "data/eval/heldout.jsonl"
CORPUS = ROOT / "data/tehran-expanded"
MANIFESTS = ("manifest.csv", "manifest-supplement.csv", "manifest-policy.csv")
SYSTEMS = ("plain_rag", "full")


def supports(gold: dict, chunk, text: str) -> bool:
    return (gold["doc_key"] == chunk.source and gold["page"] == chunk.page and gold["version"] == chunk.version
            and normalize(gold["quote"]) in normalize(text))


def facts_of(case: dict) -> list[list[dict]]:
    """Each needed fact with every passage that states it equally well."""
    alternatives = case.get("alternatives") or [[] for _ in case["gold_evidence"]]
    return [[gold, *others] for gold, others in zip(case["gold_evidence"], alternatives, strict=True)]


def score_retrieval(case: dict, hits) -> dict:
    facts = facts_of(case)
    first = [next((position for position, (chunk, _) in enumerate(hits, 1)
                   if any(supports(gold, chunk, chunk.text) for gold in fact)), None) for fact in facts]
    found = [position for position in first if position]
    return {
        **{f"recall_at_{k}": sum(position <= k for position in found) / len(facts) for k in (1, 3, 5)},
        "mrr_at_10": 1 / min(found) if found else 0.0,
    }


def score_answer(case: dict, result) -> dict:
    facts = facts_of(case)
    quotes = [(citation.chunk, citation.quote) for citation in result.citations]
    if not facts:
        return {"passed": not quotes, "fact_correct": None, "citation_precision": None, "citation_recall": None}
    text = normalize(result.text)
    credited = [any(supports(gold, chunk, quote) for gold in fact for chunk, quote in quotes) for fact in facts]
    relevant = [any(supports(gold, chunk, quote) for fact in facts for gold in fact) for chunk, quote in quotes]
    fact_correct = bool(quotes) and all(normalize(check) in text for check in case["checks"])
    return {
        "passed": fact_correct and all(credited) and all(relevant),
        "fact_correct": fact_correct,
        "citation_precision": mean(relevant) if relevant else 0.0,
        "citation_recall": mean(credited),
    }


def interval(values: list[bool], seed: int = 0, samples: int = 2000) -> list[float]:
    """Percentile bootstrap over questions, 95%."""
    draw = random.Random(seed)
    means = sorted(mean(draw.choices(values, k=len(values))) for _ in range(samples))
    return [round(means[int(samples * 0.025)], 3), round(means[int(samples * 0.975) - 1], 3)]


def average(rows: list[dict], key: str) -> float | None:
    values = [row[key] for row in rows if row.get(key) is not None]
    return round(mean(values), 3) if values else None


def summarize(rows: list[dict]) -> dict:
    answerable = [row for row in rows if row["answerable"]]
    refusable = [row for row in rows if not row["answerable"]]
    times = sorted(row["ms"] for row in rows)
    categories = defaultdict(list)
    for row in rows:
        categories[row["category"]].append(row["passed"])
    return {
        "questions": len(rows), "passed": sum(row["passed"] for row in rows),
        "pass_rate": average(rows, "passed"), "pass_rate_95ci": interval([row["passed"] for row in rows]),
        "fact_correct": average(answerable, "fact_correct"),
        "citation_precision": average(answerable, "citation_precision"),
        "citation_recall": average(answerable, "citation_recall"),
        "correct_abstentions": f"{sum(row['passed'] for row in refusable)}/{len(refusable)}",
        "refused_answerable": sum(not row["citations"] for row in answerable),
        "p50_ms": times[ceil(len(times) * 0.5) - 1], "p95_ms": times[ceil(len(times) * 0.95) - 1],
        "by_category": {name: f"{sum(values)}/{len(values)}" for name, values in categories.items()},
    }


def evaluate(kb: KnowledgeBase, cases: list[dict], method: str) -> dict:
    chunks = kb.chunks()
    retrieval, rows = [], {system: [] for system in SYSTEMS}
    for case in cases:
        started = perf_counter()
        hits = rank(case["question"], chunks, method, 10, settings=kb.settings)
        search_ms = (perf_counter() - started) * 1000
        if case["answerable"]:
            retrieval.append({"id": case["id"], **score_retrieval(case, hits)})
        for system in SYSTEMS:
            started = perf_counter()
            if system == "plain_rag":
                top = [chunk for chunk, _ in hits[:kb.settings.retrieval_limit]]
                result = direct_answer(case["question"], top, kb.settings, set())
            else:
                result = answer(kb, case["question"], method)
            elapsed = (perf_counter() - started) * 1000 + (search_ms if system == "plain_rag" else 0)
            rows[system].append({
                "id": case["id"], "category": case["category"], "question": case["question"],
                "gold_answer": case["gold_answer"], "answerable": case["answerable"],
                **score_answer(case, result), "action": result.action, "answer": result.text,
                "citations": [{"source": c.chunk.source, "page": c.chunk.page, "version": c.chunk.version}
                              for c in result.citations],
                "ms": round(elapsed, 1),
            })
    return {
        "retrieval": {"questions": len(retrieval),
                      **{key: average(retrieval, key) for key in ("recall_at_1", "recall_at_3", "recall_at_5", "mrr_at_10")}},
        **{system: {"summary": summarize(rows[system]), "cases": rows[system]} for system in SYSTEMS},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, default=QUESTIONS)
    parser.add_argument("--output", type=Path, help="Write the full trace as JSON")
    parser.add_argument("--exclude", nargs="*", default=[], help="Question IDs to leave out")
    args = parser.parse_args()
    raw = args.questions.read_bytes().replace(b"\r\n", b"\n")
    cases = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    cases = [case for case in cases if case["id"] not in args.exclude]
    with TemporaryDirectory() as directory:
        kb = KnowledgeBase(Path(directory) / "heldout.sqlite3")
        for manifest in MANIFESTS:
            seed_pilot(kb, CORPUS / manifest)
        report = {
            "questions_sha256": sha256(raw).hexdigest(), "excluded": args.exclude, "python": platform.python_version(),
            "documents": len(kb.documents()), "chunks": len(kb.chunks()),
            "methods": {method: evaluate(kb, cases, method) for method in LEXICAL_METHODS},
        }
    if args.output:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("| Retrieval | R@1 | R@3 | R@5 | MRR@10 | System | Passed | 95% CI | Facts | Cite P | Cite R | Abstain | p95 ms |")
    print("| --- | ---: | ---: | ---: | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |")
    for method, data in report["methods"].items():
        found = data["retrieval"]
        for system in SYSTEMS:
            s = data[system]["summary"]
            low, high = s["pass_rate_95ci"]
            print(f"| {method} | {found['recall_at_1']} | {found['recall_at_3']} | {found['recall_at_5']} | {found['mrr_at_10']} "
                  f"| {system} | {s['passed']}/{s['questions']} | {low}–{high} | {s['fact_correct']} | {s['citation_precision']} "
                  f"| {s['citation_recall']} | {s['correct_abstentions']} | {s['p95_ms']} |")


if __name__ == "__main__":
    main()
