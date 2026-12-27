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


def test_dropped_conjunction_and_function_words_still_match_the_title(tmp_path):
    kb = KnowledgeBase(tmp_path / "titles.sqlite3")
    kb.put("برنامه", "s.md", ROW.format(title="خودروهای برقی و ترکیبی", code="8100003", teacher="راننده", extra="").encode(),
           metadata=SCHEDULE)
    assert "کلاس 201" in answer(kb, "برا خودروهای برقی ترکیبی باید برم کدوم کلاس؟").text
    assert "راننده" in answer(kb, "درس خودروهای برقی و ترکیبی توسط کدام استاد تدریس می‌شود؟").text
    assert not answer(kb, "مدرس خودروهای برقی و ترکیبی کوانتومی کیست؟").citations


def test_code_lookup_works_both_ways_with_one_citation(kb):
    for question in ("کد درس ماشین الکتریکی را می‌خواستم", "کد 8100001 مربوط به کدام درس است؟"):
        result = answer(kb, question)
        assert "ماشین الکتریکی" in result.text and "8100001" in result.text
        assert len(result.citations) == 1


def test_unrecognised_second_course_is_reported(kb):
    result = answer(kb, "ماشین الکتریکی و فیزیک خیالی به ترتیب در کدام کلاس برگزار می‌شوند؟")
    assert result.action == "partial"
    assert "یکی از درس‌ها" in result.message


def test_technical_question_needs_the_named_extension_and_the_closest_sentence(tmp_path):
    kb = KnowledgeBase(tmp_path / "learning.sqlite3")
    text = ("در افزونهٔ M معماری RISC-V، دستور MUL بخش پایین حاصل ضرب را برمی‌گرداند. "
            "MULH بخش بالای حاصل ضرب علامت‌دار و MULHU بخش بالای حاصل ضرب بدون علامت را برمی‌گرداند.")
    kb.put("riscv", "m.md", text.encode(), metadata=SourceMetadata(source_kind="learning"))
    assert "MULHU" in answer(kb, "در افزونهٔ M معماری RISC-V کدام دستور بخش بالای حاصل‌ضرب بدون علامت را می‌دهد؟").text
    assert not answer(kb, "در افزونهٔ F معماری RISC-V چند ثبات ممیز شناور هست؟").citations


def test_two_named_tracks_of_one_code_do_not_ask_for_a_group(tmp_path):
    kb = KnowledgeBase(tmp_path / "tracks.sqlite3")
    rows = [ROW.format(title=f"روش تحقیق گرایش {track}", code="8100004", teacher=teacher, extra="").replace("گروه 01", f"گروه {group}")
            for track, teacher, group in (("مخابرات", "یکم", "01"), ("رباتیک", "دوم", "02"))]
    kb.put("برنامه", "s.md", "\n\n".join(rows).encode(), metadata=SCHEDULE)
    result = answer(kb, "مدرس روش تحقیق مخابرات و روش تحقیق گرایش رباتیک چه کسانی هستند؟")
    assert result.action == "answer"
    assert "یکم" in result.text and "دوم" in result.text


def test_silent_omission_is_reported_without_an_explicit_list_marker(kb):
    result = answer(kb, "تاریخ امتحان ماشین الکتریکی و هندسه فضایی خیالی را بنویسید")
    assert result.action == "partial"
    assert answer(kb, "استاد و کلاس درس ماشین الکتریکی چیست؟").action == "answer"
