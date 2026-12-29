"""Check a manually authored session answer table against saved evidence and known gold.

This lexical check is not independent judging or semantic verification.
"""
import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "eval"))
from heldout import score_answer
from core.answers import Answer, Citation
from faculty_assistant.chat_session import prepare_question
from faculty_assistant.config import ROOT
from faculty_assistant.storage import KnowledgeBase


def main():
    questions = ROOT / "data/eval/heldout2.jsonl"
    exported = (ROOT / "reports/runs/chat-session-questions.md").read_text(encoding="utf-8")
    result_text = (ROOT / "reports/runs/chat-session-answers.md").read_text(encoding="utf-8")
    cases = [json.loads(line) for line in questions.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    rows = {}
    for line in result_text.splitlines():
        parts = [part.strip() for part in line.strip().strip("|").split("|")]
        if len(parts) == 3 and re.fullmatch(r"k\d{2}", parts[0]):
            if parts[0] in rows:
                raise ValueError("Duplicate response: " + parts[0])
            rows[parts[0]] = (parts[1], re.findall(r"S\d+", parts[2]))
    if set(rows) != {case["id"] for case in cases}:
        raise ValueError("Answers do not match the test cases.")
    kb = KnowledgeBase(ROOT / ".runtime/knowledge.sqlite3")
    chunks = kb.chunks()
    scored = []
    for case in cases:
        payload = prepare_question(kb, case["question"])
        if payload["request_id"] not in exported:
            raise ValueError("Sources or index changed since export: " + case["id"])
        content, ids = rows[case["id"]]
        citations = []
        for ident in ids:
            source = next((s for s in payload["sources"] if s["id"] == ident), None)
            if not source:
                raise ValueError(f"Invalid evidence {ident} in {case['id']}")
            chunk = next((c for c in chunks if c.source == source["source"] and c.text == source["text"] and c.version == source["version"] and c.page == source["page"]), None)
            if chunk is None:
                raise ValueError("Evidence not found in active snapshot.")
            citations.append(Citation(chunk, chunk.text))
        result = Answer(tuple(citations), synthesized=(content,))
        check = score_answer(case, result)
        # A refusal should not pass merely because it has no references.
        if not case["answerable"]:
            check["passed"] = not citations and bool(re.search(r"نیست|وجود ندارد|مشخص نیست|مشخص نشده|نمی.?کن", content))
        scored.append({"id": case["id"], "answer": content, "evidence": ids, **check})
    passed = sum(item["passed"] for item in scored)
    out = ROOT / "reports/runs/chat-session-score.md"
    lines = ["# نتیجهٔ بررسی خودکار پاسخ‌های دستی", "",
             "این مقایسه از همان پاسخ‌های مرجع پیش‌تر استفاده‌شده و بررسی لفظی استفاده می‌کند. آزمون کور یا داوری انسانی مستقل نیست. قبولی صرفاً به معنای تطبیق معیار خودکار است و صحت معنایی، مفید بودن، پوشش کامل یا استناد دقیق در همهٔ موارد را تضمین نمی‌کند.", "",
             f"تعداد پرسش‌ها: {len(scored)}", f"موارد منطبق با معیار خودکار: {passed} از {len(scored)}", "",
             "| شناسه | پاسخ دستی | شاهد | نتیجهٔ خودکار |", "|---|---|---|---|"]
    for item in scored:
        lines.append(f"| {item['id']} | {item['answer']} | {', '.join(item['evidence']) or '—'} | {'منطبق' if item['passed'] else 'نیازمند بررسی'} |")
    lines += ["", "روش: از شناسهٔ درخواست برای تشخیص تغییر پایگاه استفاده شد. شمارهٔ شاهد به قطعهٔ فعال و سپس به شناسه و صفحه و نسخهٔ مرجع تطبیق داده شد. نبود استناد در سؤال بی‌پاسخ همراه با واژهٔ خودداری سنجیده شد. معیار نمی‌تواند به‌تنهایی ارتباط معنایی یا دقیق بودن نقل قول را تضمین کند."]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Checked {len(scored)} cases: {passed} matched, {len(scored)-passed} need review. {out}")


if __name__ == "__main__":
    main()
