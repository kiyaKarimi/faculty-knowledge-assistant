"""Attributes missing from the corpus, version history, and lexical rank fusion."""
import pytest

from faculty_assistant.answering import answer
from faculty_assistant.retrieval import rank
from faculty_assistant.storage import KnowledgeBase, SourceMetadata

ROW = ("درس {title} با کد درس {code} و گروه 01؛ گرایش قدرت؛ واحد 3؛ مدرس دکتر {teacher}؛ کلاس 201؛ "
       "زمان دوشنبه از 09:00 تا 10:30؛ امتحان طبق جدول 05/10/29 صبح{extra}.")
SCHEDULE = SourceMetadata(institution="دانشگاه نمونه", term="نیمسال اول ۱۴۰۵", source_kind="schedule")


@pytest.fixture
def kb(tmp_path):
    kb = KnowledgeBase(tmp_path / "kb.sqlite3")
    rows = [ROW.format(title="ماشین الکتریکی", code="8100001", teacher="نمونه‌ای", extra=""),
            ROW.format(title="مدار مجتمع", code="8100002", teacher="آزمایشی", extra="؛ یادداشت ظرفیت 18 نفر")]
    kb.put("برنامه", "schedule.md", "\n\n".join(rows).encode(), metadata=SCHEDULE)
    return kb


@pytest.mark.parametrize("question", [
    "کتاب مرجع درس ماشین الکتریکی چیست؟",
    "ظرفیت درس 8100001 چند نفر است؟",
    "دستیار آموزشی درس ماشین الکتریکی کیه؟",
    "حل تمرین درس 8100001 چه ساعتی است؟",
    "لینک کلاس آنلاین 8100001 چیه؟",
    "نمره قبولی درس 8100001 چند است؟",
])
def test_course_row_does_not_answer_an_undocumented_attribute(kb, question):
    result = answer(kb, question)
    assert result.action == "abstain"
    assert not result.citations


def test_documented_side_attribute_cites_its_own_course(kb):
    result = answer(kb, "ظرفیت درس 8100002 چند نفر است؟")
    assert "18 نفر" in result.text
    assert all("8100002" in citation.quote for citation in result.citations)


def test_answerable_half_is_kept_when_the_other_attribute_is_missing(kb):
    result = answer(kb, "استاد ماشین الکتریکی کیه و کتاب مرجعش چیه؟")
    assert result.action == "partial"
    assert "نمونه‌ای" in result.text
    assert "کتاب" in result.message


@pytest.fixture
def versions(tmp_path):
    kb = KnowledgeBase(tmp_path / "versions.sqlite3")
    first = kb.put("آیین‌نامه", "v1.txt", "مهلت حذف اضطراری تا پایان هفته دهم است.".encode())
    kb.put("آیین‌نامه", "v2.txt", "مهلت حذف اضطراری تا پایان هفته دوازدهم است.".encode(), replace_version=first.version)
    return kb


def test_ordinary_questions_use_only_the_active_version(versions):
    result = answer(versions, "مهلت حذف اضطراری چه زمانی است؟")
    assert "دوازدهم" in result.text and "دهم است" not in result.text.replace("دوازدهم", "")
    assert not result.notice


@pytest.mark.parametrize("phrase", ["در نسخهٔ ۱", "طبق نسخه قبلی"])
def test_explicit_version_question_cites_the_archived_version(versions, phrase):
    result = answer(versions, f"مهلت حذف اضطراری {phrase} چه زمانی است؟")
    assert "هفته دهم" in result.text
    assert {citation.chunk.version for citation in result.citations} == {1}
    assert "بایگانی" in result.notice


def test_unknown_version_and_deleted_history_are_not_answered(versions):
    assert not answer(versions, "مهلت حذف اضطراری در نسخه 9 چه زمانی است؟").citations
    versions.delete("آیین‌نامه", 2)
    assert versions.archived_versions() == {}
    assert not answer(versions, "مهلت حذف اضطراری در نسخه 1 چه زمانی است؟").citations


def test_fusion_ranks_a_misspelled_title_and_rejects_unknown_methods(kb):
    assert rank("مدارمجتمع آزمایشی", kb.chunks(), "fusion")
    with pytest.raises(ValueError):
        rank("مدار", kb.chunks(), "unknown")
