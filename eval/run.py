"""Compare two retrieval strategies on fictional development questions."""
import argparse
import json
from pathlib import Path
import tempfile
from time import perf_counter

from faculty_assistant.answering import Answer, answer, llm_from_env
from faculty_assistant.demo import seed
from faculty_assistant.embeddings import hybrid_retriever
from faculty_assistant.retrieval import rank
from faculty_assistant.storage import KnowledgeBase


def run(kb, questions, method, generate, *, synthesize=False):
    rows = []
    hybrid = hybrid_retriever(kb.settings) if method == "hybrid" else None
    for case in questions:
        started = perf_counter()
        ranked = (hybrid(case["question"], kb.chunks(), 3) if hybrid
                  else rank(case["question"], kb.chunks(), method, limit=3))
        model_error = None
        try:
            result = answer(kb, case["question"], method, generate, synthesize=synthesize)
        except RuntimeError as exc:
            model_error = str(exc)
            result = Answer(message=model_error, invalid=True, mode="model")
        expected = set(case["sources"])
        cited = {citation.chunk.source for citation in result.citations}
        retrieved = {chunk.source for chunk, _ in ranked}
        rows.append({
            "id": case["id"], "expected": sorted(expected), "cited": sorted(cited),
            "recall_at_3": len(expected & retrieved) / len(expected) if expected else None,
            "facts_present": all(fact in result.text for fact in case["facts"]),
            "sources_match": not model_error and not result.invalid and cited == expected,
            "abstained": result.action == "abstain",
            "invalid_output": result.invalid, "error": model_error, "answer": result.text, "answer_mode": result.mode,
            "ms": round((perf_counter() - started) * 1000, 1),
        })
    eligible = [r for r in rows if r["expected"]]
    missing = [r for r in rows if not r["expected"]]
    multi = [r for r in eligible if len(r["expected"]) > 1]
    return {
        "recall_at_3": sum(r["recall_at_3"] for r in eligible) / len(eligible),
        "facts_present": sum(r["facts_present"] and not r["abstained"] and not r["error"] and not r["invalid_output"] for r in eligible) / len(eligible),
        "source_set_match": sum(r["sources_match"] for r in eligible) / len(eligible),
        "multi_document_pass": sum(r["sources_match"] and r["facts_present"] for r in multi) / len(multi),
        "abstention": sum(r["abstained"] for r in missing) / len(missing),
        "invalid_outputs": sum(r["invalid_output"] for r in rows),
        "model_calls": sum(r["answer_mode"] in {"model", "generation"} for r in rows),
        "structured_cases": sum(r["answer_mode"] == "structured" for r in rows),
        "mean_ms": round(sum(r["ms"] for r in rows) / len(rows), 1),
        "cases": rows,
    }


def lifecycle(kb):
    source = "سند آزمون تغییر"
    question = "مهلت اعتراض نمره چه زمانی است؟"
    old = "مهلت اعتراض نمره تا ۲۵ خرداد است."
    new = "مهلت اعتراض نمره تا ۳۰ تیر است."
    doc = kb.put(source, "old.txt", old.encode())
    before = answer(kb, question)
    updated = kb.put(source, "new.txt", new.encode(), replace_version=doc.version)
    replaced = answer(kb, question)
    kb.delete(source, updated.version)
    deleted = answer(kb, question)
    return {
        "initial_version": any(c.chunk.source == source and c.chunk.version == 1 for c in before.citations),
        "replacement_has_new_text": new in replaced.text and old not in replaced.text,
        "replacement_has_new_version": any(c.chunk.source == source and c.chunk.version == 2 for c in replaced.citations),
        "deletion_removes_source": not any(c.chunk.source == source for c in deleted.citations)
        and not any(chunk.source == source for chunk in kb.chunks()),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--llm", action="store_true", help="Select evidence with the configured LLM")
    modes.add_argument("--synthesize", action="store_true", help="Generate validated claims with the configured LLM")
    parser.add_argument("--hybrid", action="store_true", help="Also evaluate configured E5 embeddings fused with BM25")
    args = parser.parse_args()
    generate = llm_from_env(synthesize=args.synthesize) if args.llm or args.synthesize else None
    if (args.llm or args.synthesize) and not generate:
        parser.error("The selected model path requires LLM_BASE_URL and LLM_MODEL")
    questions = json.loads(Path(__file__).with_name("questions.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as directory:
        kb = KnowledgeBase(Path(directory) / "eval.sqlite3")
        seed(kb)
        methods = ("bm25", "char3", "hybrid") if args.hybrid else ("bm25", "char3")
        results = {method: run(kb, questions, method, generate, synthesize=args.synthesize) for method in methods}
        results["lifecycle_extractive"] = lifecycle(kb)
    print(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
