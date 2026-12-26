from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import pytest

from faculty_assistant.storage import KnowledgeBase

SCORER = Path(__file__).resolve().parents[1] / "eval/custodian_score.py"
RUNNER = SCORER.with_name("custodian_run.py")


def test_runner_checks_pinned_corpus_and_commit(tmp_path):
    database = tmp_path / "synthetic.sqlite"
    kb = KnowledgeBase(database)
    kb.put("fixture", "fixture.txt", "در آزمایش ساختگی شمارهٔ اتاق ۱۲ است.".encode())
    questions = tmp_path / "questions.jsonl"
    questions.write_text('{"id":"fixture","question":"شمارهٔ اتاق چیست؟"}\n', encoding="utf-8")
    output = tmp_path / "run.json"
    command = [sys.executable, str(RUNNER), "--db", str(database)]
    fingerprint = subprocess.check_output(
        [*command, "--corpus-sha256-only"], text=True
    ).strip()
    command += ["--questions", str(questions), "--out", str(output)]
    for flag, value, message in (
        ("--expect-commit", "0" * 40, "pinned Git commit"),
        ("--expect-corpus-sha256", "0" * 64, "pinned SHA-256"),
    ):
        rejected = subprocess.run([*command, flag, value], capture_output=True, text=True)
        assert rejected.returncode == 2 and message in rejected.stderr
        assert not output.exists()
    subprocess.run([*command, "--expect-corpus-sha256", fingerprint], check=True)
    data = json.loads(output.read_text(encoding="utf-8"))
    assert data["corpus_sha256"] == fingerprint
    assert {record["id"] for record in data["records"]} == {"fixture"}


def write_json(path, data):
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


@pytest.fixture
def scoring_files(tmp_path):
    examples = [
        ("catalogue", "Room 12"),
        ("schedule", "Starts Saturday"),
        ("catalogue", "Alternative room 12"),
        ("schedule", "Starts at noon"),
        ("different course", "Room 12"),
    ]
    chunks = [{"id": number, "source": source, "page": 1, "version": 1, "text": text}
              for number, (source, text) in enumerate(examples, 1)]

    def atom(chunk_id, span):
        return {"doc": chunks[chunk_id - 1]["source"], "page": 1, "version": 1, "span": span,
                "row": "synthetic course", "column": "synthetic field", "approved_chunk_ids": [chunk_id]}

    def claim(cid, *groups):
        return {"id": cid, "essential": True, "evidence_groups": groups}

    rows = [
        ("q1", "answer", "answer", "fixture-a", [5, 1, 2, 3, 4], [1, 2],
         [claim("room", [atom(1, "12")], [atom(3, "12")]),
          claim("time", [atom(2, "Saturday"), atom(4, "noon")])],
         0.5, [("room", 1, True), ("time", 2, True)]),
        ("q2", "abstain", "answer", "fixture-b", None, [5], [],
         0, [(None, 1, False)]),
        ("q3", "abstain", "abstain", "fixture-b", None, [], [], 1, []),
        ("q4", "answer", "answer", "fixture-c", None, [1],
         [claim("room", [atom(1, "12")])], 1, [("room", 1, True)]),
        ("q5", "answer", "error", "fixture-d", [], [],
         [claim("room", [atom(1, "12")])], 0, []),
    ]
    records, items, reviews = [], [], []
    for identifier, expected, actual, family, ranks, cited, claims, correctness, support in rows:
        records.append({
            "id": identifier, "action": actual, "answer_mode": "extractive", "elapsed_ms": 10,
            "retrieval_query": "fixture" if ranks is not None else None,
            "actual_retrieval": [{"rank": position, "chunk_id": cid}
                                 for position, cid in enumerate(ranks or [], 1)],
            "citations": [{"chunk_id": cid, "quote": chunks[cid - 1]["text"]} for cid in cited],
        })
        items.append({"id": identifier, "action": expected, "family": family, "slice": "synthetic", "claims": claims})
        reviews.append({"id": identifier, "correctness": correctness,
                        "claim_support": [{"claim": cid, "citation": index, "supports": supports}
                                          for cid, index, supports in support]})
    items[0]["passage_relevance"] = [{"chunk_id": i, "grade": grade}
                                      for i, grade in enumerate((2, 1, 1, 2, 0), 1)]
    questions_hash = sha256(b"fictional question fixture").hexdigest()
    corpus_hash = sha256(json.dumps(chunks, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    common = {"question_file_sha256": questions_hash, "corpus_sha256": corpus_hash}
    run = tmp_path / "run.json"
    gold = tmp_path / "gold.json"
    judgments = tmp_path / "judgments.json"
    run_hash = write_json(run, {**common, "format": "faculty-custodian-run-v1", "retrieval_method": "bm25",
                                "records": records, "chunks": chunks})
    gold_hash = write_json(gold, {**common, "items": items})
    write_json(judgments, {"run_sha256": run_hash, "gold_sha256": gold_hash, "items": reviews})
    return run, gold, judgments, tmp_path / "score.json"


def call_scorer(files, *extra):
    run, gold, judgments, score = files
    return subprocess.run([sys.executable, str(SCORER), "--run", str(run), "--gold", str(gold),
                           "--judgments", str(judgments), "--out", str(score), *extra],
                          capture_output=True, text=True)


def test_scoring_keeps_ranking_citations_and_abstention_separate(scoring_files):
    run, _, judgments, score = scoring_files
    result = call_scorer(scoring_files, "--baseline-run", str(run), "--baseline-judgments", str(judgments))
    assert result.returncode == 0, result.stderr
    report = json.loads(score.read_text())
    metrics = report["overall"]
    assert metrics["human_correctness"] == {"numerator": 2.5, "denominator": 5, "value": 0.5}
    assert metrics["retrieval_eligible_questions"] == 2
    assert metrics["retrieval_bypassed_for_answerable"] == 1
    assert metrics["claim_recall_at_5"]["value"] == pytest.approx(2 / 3)
    assert metrics["all_evidence_at_5"]["value"] == 0.5
    assert metrics["mrr_at_10"]["value"] == 0.25
    assert 0 < metrics["ndcg_at_10"]["value"] < 1 and metrics["ndcg_at_10"]["denominator"] == 1
    assert metrics["citation_required_evidence_recall"]["value"] == 0.5
    assert metrics["citation_support_precision"]["value"] == 0.75
    assert metrics["abstention_f1"]["value"] == pytest.approx(2 / 3)
    assert metrics["false_answer_rate"]["value"] == 0.5
    assert metrics["system_errors"] == 1
    assert report["paired_human_correctness"]["interval_95"] == [0, 0]
    assert report["baseline_overall"] == metrics
    assert report["baseline_slices"] == report["slices"]
    assert "items" not in report and "records" not in report


def test_scoring_rejects_judgments_for_changed_run(scoring_files):
    run, _, _, score = scoring_files
    run.write_bytes(run.read_bytes() + b"\n")
    result = call_scorer(scoring_files)
    assert result.returncode != 0 and "different run file" in result.stderr
    assert not score.exists()


def test_retrieval_only_comparison_checks_recorded_run_conditions(scoring_files):
    run, _, judgments, score = scoring_files
    other_run = run.with_name("baseline.json")
    other_judgments = judgments.with_name("baseline-judgments.json")
    trace = json.loads(run.read_bytes())
    reviews = json.loads(judgments.read_bytes())
    git = {"commit": "a" * 40, "dirty": False}
    settings = {"retrieval_limit": 8, "retrieval_method": "bm25"}
    trace.update(git=git, settings=settings, model="fixture-model", system_prompt="fixture prompt")
    write_json(judgments, {**reviews, "run_sha256": write_json(run, trace)})
    baseline = {**trace, "retrieval_method": "hybrid", "embedding_model": "fixture-embedding"}
    flags = ("--baseline-run", str(other_run), "--baseline-judgments", str(other_judgments),
             "--require-retrieval-only")

    def compare(other):
        digest = write_json(other_run, other)
        write_json(other_judgments, {**reviews, "run_sha256": digest})
        return call_scorer(scoring_files, *flags)

    for changed, message in (
        ({"git": {**git, "dirty": True}}, "same clean Git revision"),
        ({"git": {**git, "commit": "b" * 40}}, "same clean Git revision"),
        ({"settings": {**settings, "retrieval_limit": 3}}, "matching recorded settings"),
        ({"model": "another-model"}, "same answer model and system prompt"),
        ({"system_prompt": "changed prompt"}, "same answer model and system prompt"),
        ({"retrieval_method": "bm25"}, "different retrieval methods"),
    ):
        rejected = compare({**baseline, **changed})
        assert rejected.returncode == 2 and message in rejected.stderr
        assert not score.exists()
    accepted = compare({**baseline, "settings": {**settings, "retrieval_method": "hybrid"}})
    assert accepted.returncode == 0, accepted.stderr
    report = json.loads(score.read_bytes())
    assert report["comparison_kind"] == "retrieval_only"
    assert report["identity"]["settings_sha256"] == report["baseline_identity"]["settings_sha256"]
    assert report["baseline_identity"]["embedding_model"] == "fixture-embedding"
    assert "fixture prompt" not in score.read_text()
