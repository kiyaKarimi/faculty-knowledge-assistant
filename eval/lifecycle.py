"""Measure document lifecycle and scope isolation on synthetic fixtures."""
import argparse
from dataclasses import asdict, dataclass, replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from custodian_run import git_identity, make_record
from faculty_assistant.embeddings import hybrid_retriever
from faculty_assistant.retrieval import lexical_retriever
from faculty_assistant.scope import contains, normalize
from faculty_assistant.storage import KnowledgeBase, SourceMetadata

SOURCE = "synthetic-main"
OTHER_TERM = "synthetic-other-term"
OTHER_UNIVERSITY = "synthetic-other-university"


@dataclass(frozen=True)
class Scenario:
    name: str
    question: str
    sentence: str
    values: tuple[str, str, str, str, str]
    source_kind: str


SCENARIOS = (
    Scenario(
        "regulation",
        "مهلت ثبت درخواست آزمایشی در دانشگاه تهران در نیمسال اول ۱۴۰۵ چیست؟",
        "مهلت ثبت درخواست آزمایشی تا {value} است.",
        ("۲۵ خرداد", "۳۰ تیر", "۱۲ مرداد", "۸ آذر", "۲۲ دی"),
        "regulation",
    ),
    Scenario(
        "timetable",
        "اتاق درس آزمایشی با کد درس ۹۹۰۰۰۰۱ گروه ۰۱ در دانشگاه تهران در نیمسال اول ۱۴۰۵ چیست؟",
        "درس آزمایشی با کد درس 9900001 و گروه 01؛ گرایش آزمون؛ کلاس {value}.",
        ("۲۱۵", "۳۱۹", "۴۲۶", "۶۱۳", "۵۸۷"),
        "schedule",
    ),
)


def probe(kb, scenario, retrieve, method, operation, index_ms, expected_revision, expected_version, expected_value,
          old_chunks, old_values):
    revision, snapshot = kb.snapshot()
    known = {chunk.id: chunk for chunk in (*old_chunks, *snapshot)}
    inactive_ids = {chunk.id for chunk in old_chunks} - {chunk.id for chunk in snapshot}
    wrong_scope_ids = {chunk.id for chunk in snapshot if chunk.source in (OTHER_TERM, OTHER_UNIVERSITY)}
    record = make_record(kb, {"id": scenario.name, "question": scenario.question}, method, retrieve, None, snapshot)
    retrieval_ids = {entry["chunk_id"] for key in ("actual_retrieval", "structured_candidates", "model_candidates")
                     for entry in record[key]}
    citation_ids = {entry["chunk_id"] for entry in record["citations"]}
    active_versions = {chunk.version for chunk in snapshot if chunk.source == SOURCE}
    citation_versions = {known[cid].version for cid in citation_ids if cid in known and known[cid].source == SOURCE}
    answer = normalize(record["answer"])
    leaks = {
        "inactive_retrieval": bool(retrieval_ids & inactive_ids),
        "inactive_answer": any(contains(normalize(value), answer) for value in old_values),
        "inactive_citation": bool(citation_ids & inactive_ids),
        "wrong_scope_retrieval": bool(retrieval_ids & wrong_scope_ids),
        "wrong_scope_answer": any(contains(normalize(value), answer) for value in scenario.values[-2:]),
        "wrong_scope_citation": bool(citation_ids & wrong_scope_ids),
    }
    expected_versions = {expected_version} if expected_version is not None else set()
    correct_answer = (
        record["action"] == "answer" and contains(normalize(expected_value), answer)
        if expected_value is not None else record["action"] == "abstain"
    )
    checks = {
        "revision": revision == record["revision"] == expected_revision,
        "active_version": active_versions == expected_versions,
        "answer": correct_answer,
        "cited_version": citation_versions == expected_versions and citation_ids <= known.keys(),
        "no_errors": record["error"] is None and record["unscoped_diagnostic_error"] is None,
    }
    return {
        "operation": operation, "index_update_ms": round(index_ms, 2),
        "expected_version": expected_version, "expected_value": expected_value,
        "checks": checks, "leakage": leaks, "passed": all(checks.values()) and not any(leaks.values()),
        "record": record, "chunks": [asdict(chunk) for chunk in snapshot],
    }


def exercise(kb, scenario, method):
    retrieve = hybrid_retriever(kb.settings) if method == "hybrid" else lexical_retriever(method, kb.settings)
    old, new, restored, wrong_term, wrong_university = scenario.values
    metadata = SourceMetadata(institution="دانشگاه تهران", term="نیمسال اول ۱۴۰۵",
                              source_kind=scenario.source_kind, source_status="synthetic", source_page=1)

    def put(source, value, info, version=None):
        return kb.put(source, f"{source}.txt", scenario.sentence.format(value=value).encode(),
                      replace_version=version, metadata=info)

    put(OTHER_TERM, wrong_term, replace(metadata, term="نیمسال دوم ۱۴۰۵"))
    put(OTHER_UNIVERSITY, wrong_university, replace(metadata, institution="دانشگاه صنعتی شریف"))
    states = []
    previous_chunks = []
    initial_revision = kb.index_revision()

    def capture(operation, elapsed_ms, version, value, old_values):
        states.append(probe(kb, scenario, retrieve, method, operation, elapsed_ms,
                            initial_revision + len(states) + 1, version, value, previous_chunks, old_values))
        previous_chunks.extend(chunk for chunk in kb.chunks() if chunk.source == SOURCE)

    start = perf_counter()
    first = put(SOURCE, old, metadata)
    capture("add", (perf_counter() - start) * 1000, 1, old, ())

    start = perf_counter()
    second = put(SOURCE, new, replace(metadata, source_page=2), first.version)
    capture("replace", (perf_counter() - start) * 1000, 2, new, (old,))

    unchanged = kb.snapshot()
    rejected = False
    try:
        kb.delete(SOURCE, first.version)
    except ValueError:
        rejected = kb.snapshot() == unchanged

    start = perf_counter()
    kb.delete(SOURCE, second.version)
    capture("delete", (perf_counter() - start) * 1000, None, None, (old, new))

    start = perf_counter()
    put(SOURCE, restored, replace(metadata, source_page=3))
    capture("restore", (perf_counter() - start) * 1000, 3, restored, (old, new))

    return {"scenario": scenario.name, "stale_delete_rejected_atomically": rejected, "steps": states,
            "passed": rejected and all(state["passed"] for state in states)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--method", action="append", choices=("bm25", "char3", "hybrid"),
                        help="Retriever to exercise. Repeat for more methods. Defaults to BM25 and char3.")
    args = parser.parse_args()
    methods = tuple(dict.fromkeys(args.method or ("bm25", "char3")))
    report = {"scope": "synthetic_lifecycle_development", "git": git_identity(), "methods": {}}
    with TemporaryDirectory() as work:
        for method in methods:
            report["methods"][method] = [
                exercise(KnowledgeBase(Path(work) / f"{method}-{scenario.name}.sqlite3"), scenario, method)
                for scenario in SCENARIOS
            ]
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    if not all(row["passed"] for group in report["methods"].values() for row in group):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
