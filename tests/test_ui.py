from pathlib import Path

from streamlit.testing.v1 import AppTest

from faculty_assistant.demo import seed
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
