from pathlib import Path

from streamlit.testing.v1 import AppTest

from faculty_assistant.demo import seed
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.storage import KnowledgeBase


def test_streamlit_question_and_sources(tmp_path, monkeypatch):
    db = tmp_path / "test.sqlite3"
    seed(KnowledgeBase(db))
    monkeypatch.setenv("FACULTY_DB", str(db))
    monkeypatch.delenv("FACULTY_LLM_URL", raising=False)
    monkeypatch.delenv("FACULTY_LLM_MODEL", raising=False)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "ui/streamlit_app.py")).run()
    assert not app.exception
    app.text_input[0].set_value("مهلت حذف اضطراری چه زمانی است؟")
    app.button[0].click().run()
    assert not app.exception
    assert any("هفته دوازدهم" in text.value for text in app.text)
    assert any("آیین‌نامه" in expander.label for expander in app.expander)
    evidence = next(item.proto.body for item in app.get("html") if "<mark>" in item.proto.body)
    assert "هفته دوازدهم" in evidence.partition("<mark>")[2].partition("</mark>")[0]
    assert "عبارت پشتیبان در متن نمایه‌شده" in [caption.value for caption in app.caption]


def test_streamlit_displays_document_markup_as_text_in_highlight(tmp_path, monkeypatch):
    db = tmp_path / "source.sqlite3"
    kb = KnowledgeBase(db)
    kb.put("نمونه", "source.txt", "مدرس درس هندسه دکتر آزمایشی است <b>".encode())
    monkeypatch.setenv("FACULTY_DB", str(db))
    for name in ("LLM_BASE_URL", "LLM_MODEL", "FACULTY_LLM_URL", "FACULTY_LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "ui/streamlit_app.py")).run()
    app.text_input[0].set_value("مدرس درس هندسه کیست؟")
    app.button[0].click().run()
    assert not app.exception
    evidence = next(item.proto.body for item in app.get("html") if "<mark>" in item.proto.body)
    assert "&lt;b&gt;" in evidence
    assert "<b>" not in evidence


def test_streamlit_accepts_short_reply_to_group_clarification(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    db = tmp_path / "groups.sqlite3"
    seed_pilot(KnowledgeBase(db), root / "data/tehran-expanded/manifest.csv")
    monkeypatch.setenv("FACULTY_DB", str(db))
    for name in ("LLM_BASE_URL", "LLM_MODEL", "FACULTY_LLM_URL", "FACULTY_LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    app = AppTest.from_file(str(root / "ui/streamlit_app.py"), default_timeout=20).run()
    app.text_input[0].set_value("استاد فرآیندهای اتفاقی کیست؟")
    app.button[0].click().run()
    assert any("شمارهٔ گروه را بفرستید" in element.value for element in app.info)
    app.text_input[0].set_value("گروه ۲")
    app.button[0].click().run()
    assert not app.exception and not app.error
    assert any("دکتر سرافراز" in item.value for item in app.text)
    assert any("صفحهٔ 4" in item.label for item in app.expander)
    evidence = next(item.proto.body for item in app.get("html") if "<mark>" in item.proto.body)
    assert "دکتر سرافراز" in evidence.partition("<mark>")[2].partition("</mark>")[0]
    assert "section_clarification" not in app.session_state
