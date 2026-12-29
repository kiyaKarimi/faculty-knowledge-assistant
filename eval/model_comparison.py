"""Compare extractive answers with a configured LLM on the same development cases.

These previously seen cases are not a blind benchmark. The model path is executed
without silent fallback and records calls, generation, abstentions, and errors.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from urllib.parse import urlsplit

from faculty_assistant.answering import answer, llm_from_env
from faculty_assistant.config import ROOT, load_model_settings, local_environment
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.storage import KnowledgeBase
from heldout import score_answer, summarize, CORPUS, MANIFESTS


def resolve_price(model: str, base_url: str):
    env = local_environment()
    input_raw = env.get("LLM_PRICE_INPUT_PER_MILLION")
    output_raw = env.get("LLM_PRICE_OUTPUT_PER_MILLION")
    if input_raw not in (None, "") and output_raw not in (None, ""):
        return float(input_raw), float(output_raw), "LLM_PRICE_*_PER_MILLION"
    host = urlsplit(base_url).hostname or ""
    if "free" in model.lower() or host in {"127.0.0.1", "localhost", "::1"}:
        return 0.0, 0.0, "free or local model"
    return None, None, "not configured"


def usage_totals(records: list[dict], price) -> tuple[dict, object]:
    if not records:
        return "not recorded", "not recorded"
    totals = {
        key: sum(int(record.get(key) or 0) for record in records)
        for key in ("prompt_tokens", "completion_tokens", "total_tokens")
    }
    totals["calls_with_usage"] = len(records)
    reported = [record["cost_reported"] for record in records if record.get("cost_reported") is not None]
    if reported:
        totals["cost_reported_usd"] = sum(float(value) for value in reported)
    input_price, output_price, _ = price
    if input_price is None or output_price is None:
        return totals, "not recorded"
    cost = (totals["prompt_tokens"] * input_price + totals["completion_tokens"] * output_price) / 1_000_000
    return totals, round(cost, 8)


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
    price = resolve_price(config.model, config.base_url)
    usage_records = getattr(model, "usage", None)
    report = {"dataset_sha256": sha256(raw).hexdigest(), "dataset": str(args.questions),
              "run_date": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "warning": "Previously used set; labels not human reviewed; results are not blind.",
              "model": config.model, "endpoint_host": urlsplit(config.base_url).hostname,
              "price_usd_per_million_tokens": {"prompt": price[0], "completion": price[1],
                                                "source": price[2]},
              "retrieval_method": args.method, "systems": {}}
    with TemporaryDirectory() as directory:
        kb = KnowledgeBase(Path(directory) / "test.sqlite3")
        for manifest in MANIFESTS:
            seed_pilot(kb, CORPUS / manifest)
        for system in ("extractive", "model_synthesis"):
            rows, total_calls = [], 0
            usage_start = len(usage_records) if isinstance(usage_records, list) else 0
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
                    row = {"action": result.action, "mode": result.mode, "invalid": result.invalid,
                           "answer": result.text,
                           "citations": [{"source": c.chunk.source, "page": c.chunk.page, "quote": c.quote}
                                         for c in result.citations], **score}
                except Exception as exc:
                    error = type(exc).__name__
                    row = {"action": "error", "mode": "error", "invalid": False, "answer": "",
                           "citations": [], "passed": False, "fact_correct": None,
                           "citation_precision": None, "citation_recall": None}
                row.update(id=case["id"], question=case["question"], category=case["category"],
                           answerable=case["answerable"], ms=round((perf_counter()-start)*1000, 1),
                           model_calls=calls[0], error=error)
                total_calls += calls[0]
                rows.append(row)
                print(f"{system} {case['id']}: {row['action']} ({row['mode']}) calls={calls[0]}", flush=True)
            new_usage = usage_records[usage_start:] if isinstance(usage_records, list) else []
            usage, cost = usage_totals(new_usage, price)
            report["systems"][system] = {
                "summary": summarize(rows), "model_calls": total_calls,
                "errors": sum(row["error"] is not None for row in rows),
                "validator_rejections": sum(bool(row.get("invalid")) for row in rows),
                "usage": usage, "cost_usd": cost,
                "modes": dict(Counter(r["mode"] for r in rows)), "cases": rows,
            }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {args.output}. Review all generated claims and citations manually.")
    if report["systems"]["model_synthesis"]["model_calls"] == 0:
        parser.exit(3, "Warning: no model calls occurred; select different eligible cases.\n")


if __name__ == "__main__":
    main()
