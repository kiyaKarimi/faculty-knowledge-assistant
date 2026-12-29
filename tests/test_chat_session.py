import json
import subprocess
import sys

from faculty_assistant.chat_session import markdown, prepare_question
from faculty_assistant.storage import KnowledgeBase, SourceMetadata


def test_export_tracks_revision_scope_and_evidence(tmp_path):
    kb = KnowledgeBase(tmp_path / "sample.sqlite3")
    metadata = SourceMetadata(institution="دانشگاه نمونه", source_kind="regulation", source_status="synthetic_practice")
    kb.put("policy", "policy.md", "در دانشگاه نمونه، زمان درخواست روز هفتم است.".encode(), metadata=metadata)
    data = prepare_question(kb, "زمان درخواست در دانشگاه نمونه چیست؟")
    document = markdown(data)
    assert data["sources"] and data["sources"][0]["source"] == "policy"
    assert data["request_id"] in document and "روز هفتم" in document and "synthetic_practice" in document
    absent = prepare_question(kb, "زمان درخواست در دانشگاه تهران چیست؟")
    assert absent["scope_missing"] and not absent["sources"]
    assert "شاهد تأییدشده‌ای وجود ندارد" in markdown(absent)


def test_export_omits_gold_and_checks_database(tmp_path):
    path = tmp_path / "source.sqlite3"
    kb = KnowledgeBase(path)
    kb.put("one", "one.txt", "ثبت نام با ارائه فرم امکان پذیر است.".encode())
    inp, out = tmp_path / "questions.jsonl", tmp_path / "out.md"
    inp.write_text(json.dumps({"id": "A1", "question": "ثبت نام چطور است؟", "gold_answer": "SECRET-GOLD"}, ensure_ascii=False), encoding="utf-8")
    subprocess.run([sys.executable, "scripts/chat_session_export.py", "--questions", str(inp), "--output", str(out), "--db", str(path)], check=True)
    content = out.read_text(encoding="utf-8")
    assert "مورد A1" in content and "ثبت نام" in content and "SECRET-GOLD" not in content


def test_streamlit_manual_handoff_is_available(tmp_path, monkeypatch):
    from streamlit.testing.v1 import AppTest
    path = tmp_path / "ui.sqlite3"
    kb = KnowledgeBase(path)
    kb.put("policy", "policy.md", "مهلت درخواست دانشجو تا روز هفتم است.".encode())
    monkeypatch.setenv("FACULTY_DB", str(path))
    app = AppTest.from_file("ui/streamlit_app.py", default_timeout=20).run()
    app.text_input(key="question").set_value("مهلت درخواست دانشجو چیست؟")
    next(b for b in app.button if b.label == "بپرس").click().run()
    assert not app.exception
    assert any("بررسی دستی در همین گفت‌وگو" in expander.label for expander in app.expander)
    assert app.get("download_button")
