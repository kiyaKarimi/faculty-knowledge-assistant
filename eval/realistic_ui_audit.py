"""Exercise the Streamlit widgets, visible answer, evidence, and reruns.

AppTest exercises the actual Python UI, not pixel rendering or a human browser.
Uses a temporary database snapshot and does not change the local live database.
"""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import tempfile

from streamlit.testing.v1 import AppTest
from faculty_assistant.config import ROOT


def visible(app):
    return "\n".join(item.proto.body for item in app.get("html"))


def ask(app, question):
    app.text_input(key="question").set_value(question)
    next(b for b in app.button if b.label == "بپرس").click().run()
    return visible(app)


def main():
    outcomes = []

    def check(name, passed, detail):
        outcomes.append(dict(name=name, passed=bool(passed), detail=detail))
        print(name, "PASS" if passed else "FAIL", detail, flush=True)

    with tempfile.TemporaryDirectory() as tmp:
        for mode, dbname in (("practice", "practice.sqlite3"), ("staged", "knowledge.sqlite3")):
            db = Path(tmp) / dbname
            live = ROOT / ".runtime" / dbname
            with closing(sqlite3.connect(live.as_uri() + "?mode=ro", uri=True)) as src, closing(sqlite3.connect(db)) as dst:
                src.backup(dst)
            os.environ["FACULTY_DB"] = str(db)
            os.environ["FACULTY_PRACTICE"] = "1" if mode == "practice" else "0"
            app = AppTest.from_file(str(ROOT / "ui/streamlit_app.py"), default_timeout=20).run()
            check(f"{mode}: opens", not app.exception, f"exceptions={len(app.exception)}")
            if mode == "practice":
                check("practice: warning", any("ساختگی" in w.value for w in app.warning), "prominent fictional-source warning")
                text = ask(app, "استاد درس بینایی ماشین کیست؟")
                check("practice: visible answer and source", "نمونه ب" in text and "تمرینی (ساختگی)" in text and "<mark>" in text and not app.exception, "teacher, highlighted and labelled source")
                # An unrelated interaction should not clear the visible prior answer.
                app.selectbox(key="bank-category").select_index(1).run()
                text = visible(app)
                check("practice: answer persists through widget rerun", "نمونه ب" in text and "<mark>" in text and not app.exception, "changing bank category")
                text = ask(app, "کلاسش کجاست؟")
                check("practice: conversational follow-up", "102" in text and "بینایی ماشین" in text and not app.exception, "same course after prior UI change")
                text = ask(app, "چه درسهایی این ترم ارائه میشن؟")
                check("practice: full catalog", bool(app.dataframe) and len(app.dataframe[0].value) == 15 and not app.exception, "expected 15 section rows")
                if app.dataframe:
                    app.selectbox(key="catalog-source").select_index(4).run()
                    check("practice: catalog selection preserves result", bool(app.dataframe) and len(app.dataframe[0].value) == 15 and "<mark>" in visible(app), "selecting another cited row")
                app.button(key="bank-ask").click().run()
                check("practice: choose a bank question", not app.exception and bool(app.text_input(key="question").value), "bank selection submits question")
                text = ask(app, "دانشگاه تهران کلاس بینایی ماشین کجاست؟")
                check("practice: no cross-institution answer", "<mark>" not in text and bool(app.info) and not app.exception, "explicit scope mismatch")
            else:
                text = ask(app, "ساعت کلاس ریاضی")
                check("staged: ambiguous title useful result", "ریاضی مهندسی" in text and "ریاضیات کامپیوتری" in text and not app.exception, "two plausible courses visible")
                text = ask(app, "چه درس هایی این ترم ارائه میشن؟")
                check("staged: catalog visible", bool(app.dataframe) and len(app.dataframe[0].value) >= 87 and not app.exception, "catalog contains at least all distinct course codes")
                text = ask(app, "مدرس مکانیک کوانتومی کیست؟")
                check("staged: real-source provenance", "عبدالاحد" in text and "تمرینی (ساختگی)" not in text and "<mark>" in text and not app.exception, "teacher and provenance")
    report = Path(os.getenv("FACULTY_REPORT_DIR", ROOT / "reports/runs")) / "realistic-ui-audit.json"
    report.write_text(json.dumps(outcomes, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
