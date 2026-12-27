"""Count irrelevant answers: questions that share the documents' vocabulary but have no answer in them."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from faculty_assistant.answering import answer
from faculty_assistant.config import ROOT
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.storage import KnowledgeBase

MANIFESTS = ("manifest.csv", "manifest-supplement.csv", "manifest-policy.csv")


def passed(case: dict, citations) -> bool:
    if not case["answerable"]:
        return not citations
    return any(case["quote"] in citation.quote or citation.quote in case["quote"] for citation in citations)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, default=ROOT / "data/eval/nearmiss2.jsonl")
    args = parser.parse_args()
    cases = [json.loads(line) for line in args.questions.read_text(encoding="utf-8").splitlines() if line.strip()]
    with TemporaryDirectory(ignore_cleanup_errors=True) as directory:
        kb = KnowledgeBase(Path(directory) / "nearmiss.sqlite3")
        for manifest in MANIFESTS:
            seed_pilot(kb, ROOT / "data/tehran-expanded" / manifest)
        results = [(case, passed(case, answer(kb, case["question"], "bm25").citations)) for case in cases]
    for answerable, label in ((False, "Unanswerable, correctly refused"), (True, "Answerable, expected passage cited")):
        group = [(case, ok) for case, ok in results if case["answerable"] is answerable]
        print(f"{label}: {sum(ok for _, ok in group)}/{len(group)}")
        for case, ok in group:
            if not ok:
                print(f"  {case['id']} {case['question']}")


if __name__ == "__main__":
    main()
