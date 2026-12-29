"""Compare extractive answers with a configured LLM on the same development cases.

These previously seen cases are not a blind benchmark. The model path is executed
without silent fallback and records calls, generation, abstentions, and errors.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.parse import urlsplit

from faculty_assistant.answering import answer, llm_from_env
from faculty_assistant.config import ROOT, load_model_settings
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.storage import KnowledgeBase
from heldout import score_answer, summarize, CORPUS, MANIFESTS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, default=ROOT / "data/eval/heldout2.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "reports/runs/model-comparison.json")
    parser.add_argument("--limit", type=int, default=0, help="Limit cases for an inexpensive smoke test")
    parser.add_argument("--method", choices=("bm25", "char3", "fusion"), default="bm25")
    args = parser.parse_args()
    config = load_model_settings()
    if not config:
        parser.exit(2, "Model not configured. Set LLM_BASE_URL and LLM_MODEL; see docs/MODEL_AND_EVALUATION_FA.md.\n")
    model = llm_from_env(synthesize=True)
    raw = args.questions.read_bytes()
    cases = [json.loads(line) for line in raw.decode("utf-8-sig").splitlines() if line.strip()]
    if args.limit:
        cases = cases[:args.limit]
    if not cases:
        parser.exit(2, "No evaluation cases.\n")
    report = {"dataset_sha256": sha256(raw).hexdigest(), "dataset": str(args.questions),
              "warning": "Previously used set; labels not human reviewed; results are not blind.",
              "model": config.model, "endpoint_host": urlsplit(config.base_url).hostname,
              "retrieval_method": args.method, "systems": {}}
    with TemporaryDirectory() as directory:
        kb = KnowledgeBase(Path(directory) / "test.sqlite3")
        for manifest in MANIFESTS:
            seed_pilot(kb, CORPUS / manifest)
        for system in ("extractive", "model_synthesis"):
            rows, total_calls = [], 0
            for case in cases:
                calls = [0]
                def counted(prompt):
                    calls[0] += 1
                    return model(prompt)
                start = perf_counter()
                error = None
                try:
                    result = answer(kb, case["question"], args.method,
                                    counted if system == "model_synthesis" else None,
                                    synthesize=(system == "model_synthesis"))
                    score = score_answer(case, result)
                    row = {"action": result.action, "mode": result.mode, "answer": result.text,
                           "citations": [{"source": c.chunk.source, "page": c.chunk.page, "quote": c.quote}
                                         for c in result.citations], **score}
                except Exception as exc:
                    error = type(exc).__name__
                    row = {"action": "error", "mode": "error", "answer": "", "citations": [],
                           "passed": False, "fact_correct": None, "citation_precision": None, "citation_recall": None}
                row.update(id=case["id"], question=case["question"], category=case["category"],
                           answerable=case["answerable"], ms=round((perf_counter()-start)*1000, 1),
                           model_calls=calls[0], error=error)
                total_calls += calls[0]
                rows.append(row)
                print(f"{system} {case['id']}: {row['action']} ({row['mode']}) calls={calls[0]}", flush=True)
            report["systems"][system] = {"summary": summarize(rows), "model_calls": total_calls,
                                          "modes": dict(Counter(r["mode"] for r in rows)), "cases": rows}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}. Review all generated claims and citations manually.")
    if report["systems"]["model_synthesis"]["model_calls"] == 0:
        parser.exit(3, "Warning: no model calls occurred; select different eligible cases.\n")


if __name__ == "__main__":
    main()
