from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from faculty_assistant.answering import answer
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.storage import KnowledgeBase, SourceMetadata
from faculty_assistant.schedule import structured_rows
from presentation.view import catalog_rows


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def tehran(tmp_path):
    kb = KnowledgeBase(tmp_path / "tehran.sqlite3")
    for manifest in ("manifest.csv", "manifest-supplement.csv", "manifest-policy.csv"):
        seed_pilot(kb, ROOT / "data/tehran-expanded" / manifest)
    return kb


def test_short_math_name_returns_both_grounded_options(tehran):
    result = answer(tehran, "ساعت کلاس ریاضی")
    assert result.action == "partial"
    assert "نام کامل" in result.message
    assert len(result.citations) == 2
    assert "ریاضی مهندسی پیشرفته" in result.text and "13:30" in result.text
    assert "ریاضیات کامپیوتری پیشرفته" in result.text and "15:00" in result.text
    assert all(c.quote in c.chunk.text for c in result.citations)
    assert not answer(tehran, "ساعت کلاس ریاضی عمومی ۱").citations


@pytest.mark.parametrize("question", ["چه درس هایی این ترم ارائه میشن؟", "دروس ارائه شده این ترم", "لیست دروس این نیمسال"])
def test_catalog_lists_all_documented_courses(tehran, question):
    result = answer(tehran, question)
    expected_codes = {match[2] for chunk in tehran.chunks() for match, _ in structured_rows(chunk)
                      if match[1] != "عنوان نامشخص"}
    rows = catalog_rows(result)
    assert result.action == "answer" and result.mode == "catalog"
    assert {row["کد"] for row in rows} == expected_codes
    assert len(rows) == len(result.citations) > 15
    assert "تحصیلات تکمیلی" in result.notice and "تأیید نشده" in result.notice
    assert all(c.chunk.metadata.source_kind == "schedule" and c.quote in c.chunk.text for c in result.citations)


def test_catalog_does_not_invent_undergrad_next_term_or_unknown_teacher(tehran):
    for question in ("چه درس هایی کارشناسی این ترم ارائه میشن؟", "چه درس هایی ترم بعد ارائه میشن؟",
                     "دکتر ناموجود چه درسایی این ترم ارائه میده؟", "چه درس هایی گرایش ناموجود ارائه میشن؟"):
        assert not answer(tehran, question).citations
    result = answer(tehran, "چه درس هایی گرایش معماری کامپیوتر این ترم ارائه میشن؟")
    assert result.action == "answer" and result.citations
    assert all("گرایش معماری کامپیوتر" in c.quote for c in result.citations)


def test_catalog_requires_scope_when_two_terms_are_available(tehran):
    tehran.put("old", "old.txt", "درس آزمایشی با کد درس 8100001 و گروه 01؛ مدرس دکتر آزمایشی.".encode(),
               metadata=SourceMetadata(source_kind="schedule", term="نیمسال دوم ۱۴۰۴", institution="دانشگاه تهران"))
    assert answer(tehran, "چه درس هایی این ترم ارائه میشن؟").action == "clarify"
    result = answer(tehran, "چه درس هایی ترم اول ۱۴۰۵ ارائه میشن؟")
    assert result.action == "answer" and "8100001" not in result.text


def test_catalog_ui_source_selection_preserves_result(tehran, monkeypatch):
    monkeypatch.setenv("FACULTY_DB", str(tehran.path))
    app = AppTest.from_file(str(ROOT / "ui/streamlit_app.py")).run()
    app.text_input[0].set_value("چه درس هایی این ترم ارائه میشن؟")
    app.button[0].click().run()
    assert not app.exception
    assert len(app.dataframe[0].value) > 15
    app.selectbox(key="catalog-source").select_index(1).run()
    assert not app.exception
    assert len(app.dataframe[0].value) > 15
    assert any("<mark>" in item.proto.body for item in app.get("html"))
