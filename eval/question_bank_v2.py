"""Import the user-supplied development bank and measure observed actions, not accuracy."""
import argparse
from collections import Counter, defaultdict
import os
import json
from pathlib import Path
import re
import tempfile

from api.conversation import ask
from faculty_assistant.config import ROOT
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.practice import seed_practice
from faculty_assistant.storage import KnowledgeBase

BANK = ROOT / "data/eval/question-bank-v2.md"
MAPPING = {
    "ADM": "admission", "REG": "registration", "DRP": "drop-leave", "SCH": "schedule",
    "CUR": "curriculum", "EXM": "assessment", "GPA": "standing", "LEV": "drop-leave",
    "TRN": "transfer", "SUP": "supervision", "THS": "thesis", "PHD": "doctoral", "GRD": "graduation",
    "MIL": "welfare", "FIN": "welfare", "DRM": "welfare", "INT": "internship", "INL": "international",
    "SYS": "services", "TAL": "talent-rights", "DSC": "talent-rights", "WEL": "privacy-safety",
    "STF": "staff-faculty", "FAC": "staff-faculty", "SAF": "privacy-safety",
}


def load_bank(path=BANK):
    rows = []
    expected = {}
    category = ""
    details = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if match := re.fullmatch(r"## (.+) \((\d+)\)", line):
            category, count = match.groups()
            expected[category] = int(count)
            details = {}
        elif match := re.fullmatch(r"- (سند لازم|ارجاع|پاسخ خوب باید شامل باشد): (.+)", line):
            field, value = match.groups()
            details[{"سند لازم": "source_needed", "ارجاع": "referral", "پاسخ خوب باید شامل باشد": "answer_criteria"}[field]] = value
        elif match := re.fullmatch(r"- `([A-Z]+-\d{3})` (.+)", line):
            ident, original = match.groups()
            prefix = ident.split("-")[0]
            question = re.sub(r"[🔴🟡✅◐❓]+", "", original).strip()
            rows.append(dict(id=ident, category=category, role={"FAC": "faculty", "STF": "staff"}.get(prefix, "student"),
                             question=question, turns=[t.strip() for t in question.split("←")], original=original,
                             risk="high" if "🔴" in original else "medium" if "🟡" in original else "low",
                             draft_coverage="available" if "✅" in original else "partial" if "◐" in original else "uncovered_or_unsafe",
                             draft_clarification="❓" in original, **details,
                             practice_source_candidate="practice-" + MAPPING[prefix] if prefix in MAPPING else None,
                             gold_answer=None, gold_evidence=[]))
    if Counter(r["category"] for r in rows) != expected or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Bank category counts or IDs do not match the document.")
    return rows


def inspect(kb, rows):
    counts = Counter()
    categories = defaultdict(Counter)
    outcomes = []
    for case in rows:
        context = clarification = None
        turns = []
        for question in case["turns"]:
            try:
                result, context = ask(kb, question, "bm25", None, context=context, section_clarification=clarification)
                clarification = result.section_clarification
                turns.append(dict(question=question, action=result.action, answer=result.text,
                                  sources=sorted({c.chunk.source for c in result.citations}), citations=len(result.citations)))
            except Exception as exc:
                turns.append(dict(question=question, action="error", error=str(exc)))
                context = clarification = None
        actions = [turn["action"] for turn in turns]
        overall = next((a for a in ("error", "conflict", "abstain", "clarify", "partial") if a in actions), actions[-1])
        counts[overall] += 1
        categories[case["category"]][overall] += 1
        outcomes.append(dict(id=case["id"], action=overall, turns=turns))
    return dict(documents=len(kb.documents()), chunks=len(kb.chunks()), actions=counts, categories=categories, cases=outcomes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    rows = load_bank()
    BANK.with_suffix(".jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(f"Imported {len(rows)} development cases in {len(set(r['category'] for r in rows))} categories.", flush=True)
    if not args.audit:
        return
    output = dict(note="Observed BM25 actions; not accuracy, not blind, no verified gold answers. Practice sources are fictional.")
    with tempfile.TemporaryDirectory() as tmp:
        normal = KnowledgeBase(Path(tmp) / "normal.sqlite3")
        for name in ("manifest.csv", "manifest-supplement.csv", "manifest-policy.csv"):
            seed_pilot(normal, ROOT / "data/tehran-expanded" / name)
        practice = KnowledgeBase(Path(tmp) / "practice.sqlite3")
        seed_practice(practice)
        for label, kb in (("staged", normal), ("practice", practice)):
            print(f"Auditing {label}...", flush=True)
            output[label] = inspect(kb, rows)
            print(dict(output[label]["actions"]), flush=True)
    report = Path(os.getenv("FACULTY_REPORT_DIR", ROOT / "reports/runs")) / "question-bank-v2-coverage.json"
    report.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
