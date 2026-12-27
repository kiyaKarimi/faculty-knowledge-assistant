"""Measure both lexical baselines on a development-only trial corpus."""
import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import ceil, log2
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from time import perf_counter
import unicodedata

from faculty_assistant.answering import Answer, AnswerTrace, answer, llm_from_env
from faculty_assistant.config import ROOT, load_settings
from faculty_assistant.embeddings import RRF_OFFSET, hybrid_retriever
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.retrieval import VARIANTS, rank
from faculty_assistant.storage import KnowledgeBase

QUESTIONS = ROOT / "data/eval/pilot.jsonl"


def normalized(text):
    text = unicodedata.normalize("NFKC", text).translate(VARIANTS)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return " ".join(text.replace("\u200c", " ").casefold().split())


def covered(gold, chunk, text=None):
    return (
        gold["doc_key"] == chunk.source and gold["page"] == chunk.page
        and gold["version"] == chunk.version
        and normalized(gold["quote"]) in normalized(chunk.text if text is None else text)
    )


def measure(kb, method, case, generate=None):
    start = perf_counter()
    chunks = kb.chunks()
    if method == "hybrid":
        hits = hybrid_retriever(kb.settings)(case["question"], chunks, 10)
    else:
        hits = rank(case["question"], chunks, method, 10, settings=kb.settings)
    model_error = None
    trace = AnswerTrace()
    try:
        result = answer(kb, case["question"], method, generate, trace=trace)
    except RuntimeError as error:
        model_error = str(error)
        result = Answer(message=model_error, invalid=True, mode="model")
    elapsed = (perf_counter() - start) * 1000
    gold = case["gold_evidence"]
    remaining = set(range(len(gold)))
    remaining_at_five = len(remaining)
    for position, (chunk, _) in enumerate(hits, 1):
        newly_seen = {i for i in remaining if covered(gold[i], chunk)}
        remaining -= newly_seen
        if position <= 5:
            remaining_at_five = len(remaining)
    text = normalized(result.text)
    checks = case["checks"]
    fact_matches = sum(normalized(check) in text for check in checks)
    expected_action = case.get("action") or ("partial" if case.get("partial") else "answer" if gold else "abstain")
    source_checks = [any(covered(e, cite.chunk, cite.quote) for e in gold) for cite in result.citations]
    credited = sum(any(covered(e, cite.chunk, cite.quote) for cite in result.citations) for e in gold)
    candidate_recall = None
    if gold and trace.model_prompt is not None:
        candidate_recall = sum(
            any(covered(e, cite.chunk, cite.quote) for cite in trace.model_candidates.values()) for e in gold
        ) / len(gold)
    hit_recall = (len(gold) - remaining_at_five) / len(gold) if gold else None
    # Rank-based metrics use binary relevance. Recall counts distinct gold spans.
    relevance = [any(covered(e, chunk) for e in gold) for chunk, _ in hits]
    dcg = sum(1 / log2(i + 2) for i, relevant in enumerate(relevance) if relevant)
    ideal_hits = sum(any(covered(e, chunk) for e in gold) for chunk in chunks)
    ideal = sum(1 / log2(i + 2) for i in range(min(ideal_hits, 10)))
    return {
        "id": case["id"], "category": case["category"], "question": case["question"],
        "answerable": case["answerable"], "answered": bool(result.citations), "answer": result.text,
        "valid_output": not result.invalid, "model_error": model_error, "answer_mode": result.mode,
        "action": result.action, "expected_action": expected_action,
        "practical_pass": (result.action == expected_action and fact_matches == len(checks)
                           and credited == len(gold) and all(source_checks)),
        "fact_proxy": (1.0 if fact_matches == len(checks) else 0.5 if fact_matches else 0.0) if checks else None,
        "citation_proxy_precision": sum(source_checks) / len(source_checks) if source_checks else None,
        "citation_proxy_recall": credited / len(gold) if gold else None,
        "model_candidate_recall": candidate_recall,
        "recall_at_5": hit_recall, "all_evidence_at_5": hit_recall == 1 if gold else None,
        "mrr_at_10": next((1 / (i + 1) for i, v in enumerate(relevance) if v), 0) if gold else None,
        "ndcg_at_10": dcg / ideal if ideal else 0 if gold else None,
        "citations": [{"source": c.chunk.source, "version": c.chunk.version, "page": c.chunk.page,
                       "quote": c.quote} for c in result.citations],
        "elapsed_ms": round(elapsed, 2),
    }


def summarize(rows):
    def average(key):
        values = [row[key] for row in rows if row[key] is not None]
        return round(mean(values), 4) if values else None

    times = sorted(r["elapsed_ms"] for r in rows)
    negatives = sum(r["expected_action"] == "abstain" for r in rows)
    correct_refusals = sum(r["expected_action"] == r["action"] == "abstain" for r in rows)
    refusals = sum(r["action"] == "abstain" for r in rows)
    return {
        "questions": len(rows), "practical_passes": sum(r["practical_pass"] for r in rows),
        **{key: average(key) for key in ("recall_at_5", "all_evidence_at_5", "mrr_at_10",
                                       "ndcg_at_10", "fact_proxy", "citation_proxy_precision",
                                       "citation_proxy_recall", "model_candidate_recall")},
        "abstention_f1": round(2 * correct_refusals / (negatives + refusals), 4) if negatives + refusals else None,
        "false_answers_unanswerable": sum(r["expected_action"] == "abstain" and r["action"] in {"answer", "partial"} for r in rows),
        "invalid_outputs": sum(not r["valid_output"] for r in rows),
        "model_calls": sum(r["answer_mode"] == "model" for r in rows),
        "structured_cases": sum(r["answer_mode"] == "structured" for r in rows),
        "over_refusals": refusals - correct_refusals,
        "p50_ms": times[ceil(0.5 * len(times)) - 1], "p95_ms": times[ceil(0.95 * len(times)) - 1],
    }


def lifecycle(kb, method):
    origin = "synthetic-version-fixture"
    question = "مهلت اعتراض نمره درس آزمایشی چقدر است؟"
    old = "مهلت اعتراض نمره درس آزمایشی تا ۲۵ خرداد است."
    new = "مهلت اعتراض نمره درس آزمایشی تا ۳۰ تیر است."
    v1 = kb.put(origin, "test-old.txt", old.encode())
    before = answer(kb, question, method)
    v2 = kb.put(origin, "test-new.txt", new.encode(), replace_version=v1.version)
    after = answer(kb, question, method)
    kb.delete(origin, v2.version)
    deleted = answer(kb, question, method)
    return {
        "observed_v1": old in before.text and any(c.chunk.source == origin and c.chunk.version == 1 for c in before.citations),
        "observed_v2": new in after.text and any(c.chunk.source == origin and c.chunk.version == 2 for c in after.citations),
        "stale_evidence": old in after.text or any(c.chunk.source == origin and c.chunk.version == 1 for c in after.citations),
        "deleted_evidence": any(c.chunk.source == origin for c in deleted.citations) or old in deleted.text or new in deleted.text,
        "abstained_after_delete": not deleted.citations,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", action="append", help="Run a pilot question by ID. Repeat to select multiple questions.")
    parser.add_argument("--llm", action="store_true", help="Use the configured model endpoint.")
    parser.add_argument("--compare-chunking", action="store_true", help="Run a second configuration on this development-only data")
    parser.add_argument("--hybrid", action="store_true", help="Also evaluate configured E5 embeddings fused with BM25")
    parser.add_argument("--method", action="append", choices=("bm25", "char3", "hybrid"),
                        help="Evaluate only the selected retrieval methods. Repeat to select more than one.")
    args = parser.parse_args()
    raw = QUESTIONS.read_bytes()
    questions = [json.loads(row) for row in raw.decode("utf-8").splitlines()]
    if args.id:
        questions = [case for case in questions if case["id"] in args.id]
        if set(args.id) != {case["id"] for case in questions}:
            parser.error("unknown pilot question ID")
    generate = llm_from_env() if args.llm else None
    if args.llm and generate is None:
        parser.error("--llm requires a configured model endpoint")
    result = {"answer_mode": "model_enabled" if generate else "extractive",
              "scope": "development_pilot_unreviewed",
              "questions_sha256": sha256(raw).hexdigest(), "runs": {}}
    methods = list(dict.fromkeys(args.method or ("bm25", "char3")))
    if args.hybrid and "hybrid" not in methods:
        methods.append("hybrid")
    if "hybrid" in methods:
        result["hybrid_rrf_offset"] = RRF_OFFSET
    settings = load_settings()
    variants = {"configured": settings}
    if args.compare_chunking:
        variants["longer"] = replace(settings, chunk_words=300, chunk_overlap_words=50)
    with TemporaryDirectory() as location:
        for name, config in variants.items():
            bucket = {"chunk_words": config.chunk_words, "chunk_overlap_words": config.chunk_overlap_words, "methods": {}}
            for method in methods:
                kb = KnowledgeBase(Path(location) / f"{name}-{method}.sqlite3", settings=config)
                start = perf_counter()
                seed_pilot(kb)
                index_ms = round((perf_counter() - start) * 1000, 2)
                rows = [measure(kb, method, case, generate) for case in questions]
                per_category = {c: summarize([r for r in rows if r["category"] == c])
                                for c in sorted({r["category"] for r in rows})}
                bucket["methods"][method] = {"summary": summarize(rows), "categories": per_category,
                                             "seed_ms": index_ms, "lifecycle_extractive": lifecycle(kb, method), "cases": rows}
            result["runs"][name] = bucket
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
