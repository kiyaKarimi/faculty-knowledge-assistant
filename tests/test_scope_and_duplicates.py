import pytest

from faculty_assistant.answering import answer
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.storage import KnowledgeBase, SourceMetadata


@pytest.mark.parametrize("query", [
    "در دانشگاه فردوسی کلاس مدل‌های مولد چه ساعتی است؟",
    "استاد مدل‌های مولد در امیرکبیر چه کسی است؟",
    "نیمسال دوم ۱۴۰۵ کلاس بینایی ماشین کی برگزار می‌شود؟",
    "استاد یادگیری تعاملی در سال تحصیلی ۱۴۰۷ کیست؟",
])
def test_unsupported_institution_or_term_never_cites_tehran(tmp_path, query):
    kb = KnowledgeBase(tmp_path / "pilot.sqlite3")
    seed_pilot(kb)
    result = answer(kb, query)
    assert not result.citations
    assert "دانشگاه یا نیمسال" in result.text


def test_correct_scope_and_metadata_based_offerings(tmp_path):
    kb = KnowledgeBase(tmp_path / "pilot.sqlite3")
    seed_pilot(kb)
    kb.put("another-schedule", "another.txt", "مدرس پردازش زبان طبیعی دکتر آزمایشی است.".encode(),
           metadata=SourceMetadata(institution="دانشگاه نمونه", term="۱۴۰۶، نیمسال دوم", source_kind="schedule"))
    selected = answer(kb, "مدرس پردازش زبان طبیعی دانشگاه نمونه در نیمسال دوم ۱۴۰۶ کیست؟")
    assert len(selected.citations) == 1
    assert selected.citations[0].chunk.source == "another-schedule"
    assert "آزمایشی" in selected.text and "فیلی" not in selected.text


def test_duplicate_is_rejected_without_revision_change(tmp_path):
    kb = KnowledgeBase(tmp_path / "kb.sqlite3")
    first = "مهلت اعتراض نمره تا ۲۵ خرداد است.".encode()
    other = "مهلت درخواست مرخصی تا ۳۰ تیر است.".encode()
    old = kb.put("تقویم", "timetable.txt", first)
    current = kb.put("قوانین", "rules.txt", other)
    revision = kb.index_revision()
    with pytest.raises(ValueError, match="قبلاً"):
        kb.put("نسخه تکراری", "copy.md", first)
    with pytest.raises(ValueError, match="قبلاً"):
        kb.put(current.source, "replacement.txt", first, replace_version=current.version)
    assert kb.index_revision() == revision
    assert {doc.source: doc.version for doc in kb.documents()} == {old.source: 1, current.source: 1}
    kb.delete(old.source, old.version)
    kb.put("دوباره فعال", "restored.txt", first)
    assert kb.index_revision() == revision + 2


def test_technical_question_does_not_cite_schedule(tmp_path):
    kb = KnowledgeBase(tmp_path / "pilot.sqlite3")
    seed_pilot(kb)
    result = answer(kb, "در مدل CNN پارامترهای هسته میان مکان‌های تصویر مشترک‌اند؟")
    assert len(result.citations) == 1
    assert result.citations[0].chunk.source == "d2l-cnn"
