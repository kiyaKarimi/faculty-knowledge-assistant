"""Record answer traces for a custodian-supplied question file without labels."""
import argparse
from contextlib import closing
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter

from faculty_assistant.answering import Answer, AnswerTrace, SYSTEM_PROMPT, answer, llm_from_env
from faculty_assistant.config import ROOT, load_embedding_settings, load_model_settings, load_settings
from faculty_assistant.embeddings import hybrid_retriever
from faculty_assistant.retrieval import lexical_retriever
from faculty_assistant.storage import KnowledgeBase


def read_questions(data: bytes):
    questions = []
    identifiers = set()
    for number, line in enumerate(data.decode("utf-8-sig").splitlines(), start=1):
        try:
            item = json.loads(line)
            if set(item) != {"id", "question"} or any(
                not isinstance(item[key], str) or not item[key].strip() for key in ("id", "question")
            ) or item["id"] in identifiers:
                raise ValueError
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"Line {number}: expected a unique string id and a nonempty question only.") from exc
        identifiers.add(item["id"])
        questions.append(item)
    if not questions:
        raise ValueError("The question file is empty.")
    return questions


def encoded(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def rankings(hits):
    return [{"rank": position, "chunk_id": chunk.id, "score": score}
            for position, (chunk, score) in enumerate(hits, start=1)]


def citation_data(citation):
    return {"chunk_id": citation.chunk.id, "quote": citation.quote}


def git_identity():
    try:
        top = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "--show-toplevel"], text=True, stderr=subprocess.DEVNULL,
        ).strip()
        if Path(top).resolve() != ROOT.resolve():
            return {"commit": None, "dirty": None}
        version = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL,
        ).strip()
        changes = subprocess.check_output(
            ["git", "-C", str(ROOT), "status", "--porcelain"], text=True, stderr=subprocess.DEVNULL,
        )
        return {"commit": version, "dirty": bool(changes.strip())}
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "dirty": None}


def make_record(kb, item, method, retrieve, generate, snapshot):
    trace = AnswerTrace()
    started = perf_counter()
    error = None
    try:
        result = answer(kb, item["question"], method, generate, retrieve=retrieve, trace=trace)
    except (RuntimeError, ValueError) as exc:
        error = str(exc)
        result = Answer(message=error, invalid=True, mode="model" if trace.model_prompt else "extractive")
    elapsed = (perf_counter() - started) * 1000
    before_scope = []
    diagnostic_error = None
    try:
        before_scope = rankings(retrieve(item["question"], snapshot, max(10, kb.settings.retrieval_limit)))
    except (RuntimeError, ValueError) as exc:
        diagnostic_error = str(exc)
    if result.invalid:
        action = "error"
        error = error or result.message
    elif result.partial:
        action = "partial"
    else:
        action = "answer" if result.citations else "abstain"
    return {
        **item, "action": action, "answer_mode": result.mode, "answer": result.text,
        "error": error, "revision": trace.revision, "elapsed_ms": round(elapsed, 2),
        "unscoped_diagnostic_ranking": before_scope, "unscoped_diagnostic_error": diagnostic_error,
        "scoped_chunk_ids": trace.scoped_chunk_ids, "retrieval_query": trace.retrieval_query,
        "retrieval_pool_ids": trace.retrieval_pool_ids, "actual_retrieval": rankings(trace.ranked_chunks),
        "structured_candidates": [citation_data(c) for c in trace.structured_candidates],
        "model_candidates": [{"id": number, **citation_data(c)} for number, c in trace.model_candidates.items()],
        "model_prompt": trace.model_prompt, "citations": [citation_data(c) for c in result.citations],
    }


def run(question_bytes, database, method, use_model, system_ref):
    questions = read_questions(question_bytes)
    settings = load_settings()
    model = load_model_settings() if use_model else None
    embeddings = load_embedding_settings() if method == "hybrid" else None
    generate = llm_from_env(settings) if use_model else None
    if use_model and generate is None:
        raise ValueError("--llm requires a configured model endpoint.")
    retrieve = hybrid_retriever(settings) if method == "hybrid" else lexical_retriever(method, settings)
    with TemporaryDirectory() as work:
        copy_path = Path(work) / "corpus.sqlite3"
        source_uri = database.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(source_uri, uri=True)) as source, closing(sqlite3.connect(copy_path)) as target:
            source.backup(target)
        kb = KnowledgeBase(copy_path, settings=settings)
        revision, snapshot = kb.snapshot()
        if not snapshot:
            raise ValueError("The supplied database has no active corpus.")
        chunks = [asdict(chunk) for chunk in snapshot]
        records = [make_record(kb, item, method, retrieve, generate, snapshot) for item in questions]
        if kb.index_revision() != revision:
            raise RuntimeError("The corpus changed during the evaluation.")
    return {
        "format": "faculty-custodian-run-v1", "system_ref": system_ref, "git": git_identity(),
        "question_file_sha256": sha256(question_bytes).hexdigest(),
        "corpus_sha256": sha256(encoded(chunks)).hexdigest(), "corpus_revision": revision,
        "retrieval_method": method, "model": model.model if model else None,
        "embedding_model": embeddings.model if embeddings else None,
        "system_prompt": SYSTEM_PROMPT if use_model else None,
        "settings": {key: value for key, value in asdict(settings).items() if key != "database_path"},
        "chunks": chunks, "records": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", required=True, type=Path, help="UTF-8 JSONL containing only id and question.")
    parser.add_argument("--db", required=True, type=Path, help="SQLite corpus supplied by the evaluation custodian.")
    parser.add_argument("--out", required=True, type=Path, help="New results JSON file in the custodian's workspace.")
    parser.add_argument("--system-ref", help="Locked build ID or revision when running an exported source archive.")
    parser.add_argument("--method", default="bm25", choices=("bm25", "char3", "hybrid"))
    parser.add_argument("--llm", action="store_true", help="Enable the configured model endpoint.")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("--out must identify a new file.")
    try:
        data = run(args.questions.read_bytes(), args.db, args.method, args.llm, args.system_ref)
        with args.out.open("x", encoding="utf-8") as destination:
            json.dump(data, destination, ensure_ascii=False, indent=2, allow_nan=False)
            destination.write("\n")
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
