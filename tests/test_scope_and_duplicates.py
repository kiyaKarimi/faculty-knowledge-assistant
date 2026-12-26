import pytest

from faculty_assistant.answering import AnswerTrace, answer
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


def test_verified_scope_counts_metadata_without_borrowing_another_source(tmp_path):
    kb = KnowledgeBase(tmp_path / "policy.sqlite3")
    for source, university, term, date in (
        ("eligible", "دانشگاه تهران", "نیمسال اول ۱۴۰۵", "۲۵ خرداد"),
        ("another-term", "دانشگاه تهران", "۱۴۰۴–۱۴۰۵، نیمسال اول", "۳۰ تیر"),
        ("another-university", "دانشگاه صنعتی شریف", "نیمسال اول ۱۴۰۵", "۱۲ مرداد"),
    ):
        kb.put(source, "policy.txt", f"مهلت ثبت درخواست آزمایشی تا {date} است.".encode(),
               metadata=SourceMetadata(institution=university, term=term, source_kind="regulation"))
    kb.put("general", "general.txt", "مهلت اعتراض نمره تا ۱۵ شهریور است.".encode(),
           metadata=SourceMetadata(source_kind="learning"))
    trace = AnswerTrace()
    result = answer(kb, "مهلت ثبت درخواست آزمایشی در دانشگاه تهران در نیمسال اول ۱۴۰۵ چیست؟", trace=trace)
    assert result.action == "answer"
    assert {citation.chunk.source for citation in result.citations} == {"eligible"}
    assert all(chunk.source == "eligible" for chunk, _ in trace.ranked_chunks)
    assert {"تهران", "1405", "اول"} <= set(trace.verified_scope_terms)
    assert answer(kb, "مهلت اعتراض نمره در دانشگاه تهران در نیمسال اول ۱۴۰۵ چیست؟").action == "abstain"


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


def test_unscoped_source_cannot_establish_university_or_term(tmp_path):
    kb = KnowledgeBase(tmp_path / "generic.sqlite3")
    kb.put("generic", "generic.txt", "مدرس درس هندسه دکتر آزمایشی است.".encode())
    assert answer(kb, "مدرس درس هندسه کیست؟").action == "answer"
    for query in (
        "مدرس درس هندسه دانشگاه تهران کیست؟",
        "مدرس درس هندسه دانشگاه فردوسی کیست؟",
        "مدرس درس هندسه در نیمسال اول ۱۴۰۵ کیست؟",
        "مدرس درس هندسه در نیمسال ۴۰۵۱ کیست؟",
    ):
        trace = AnswerTrace()
        result = answer(kb, query, trace=trace)
        assert result.action == "abstain" and not result.citations
        assert not trace.scoped_chunk_ids and not trace.ranked_chunks
    kb.put("replacement", "replacement.txt", "مدرس درس هندسه دکتر جایگزین است.".encode(),
           metadata=SourceMetadata(institution="دانشگاه تهران", term="نیمسال اول ۱۴۰۵",
                                   source_kind="schedule", source_status="unverified_replacement"))
    assert answer(kb, "مدرس درس هندسه دانشگاه تهران در نیمسال اول ۱۴۰۵ کیست؟").action == "abstain"


def test_compact_semester_code_filters_school_year_and_semester(tmp_path):
    kb = KnowledgeBase(tmp_path / "schedule.sqlite3")
    for source, term, teacher in (
        ("year-and-term", "۱۴۰۵–۱۴۰۶، نیمسال اول", "درست"),
        ("wrong-term", "۱۴۰۵–۱۴۰۶، نیمسال دوم", "دیگر"),
        ("wrong-year", "۱۴۰۴–۱۴۰۵، نیمسال اول", "قدیم"),
    ):
        kb.put(source, f"{source}.txt", f"مدرس درس هندسه دکتر {teacher} است.".encode(),
               metadata=SourceMetadata(institution="دانشگاه تهران", term=term, source_kind="schedule"))
    trace = AnswerTrace()
    result = answer(kb, "مدرس درس هندسه دانشگاه تهران در نیمسال ۴۰۵۱ کیست؟", trace=trace)
    assert [citation.chunk.source for citation in result.citations] == ["year-and-term"]
    assert {chunk.source for chunk, _ in trace.ranked_chunks} == {"year-and-term"}


def test_curriculum_entry_year_is_distinct_from_offering_year(tmp_path):
    kb = KnowledgeBase(tmp_path / "curriculum.sqlite3")
    title = "معماری آزمایشی"
    text = "درس " + title + "؛ تعداد واحد "
    kb.put("unknown", "unknown.txt", (text + "2.").encode())
    query = "در چارت، درس معماری آزمایشی برای سال ورود ۱۴۰۳ چند واحد است؟"
    assert answer(kb, query).action == "abstain"
    for source, cohort, term, status, units in (
        ("mirror", "", "نیمسال اول ۱۴۰۳", "staged_mirror", "3"),
        ("cohort", "۱۴۰۳", "نیمسال اول ۱۴۰۵", "", "4"),
        ("replacement", "۱۴۰۳", "نیمسال اول ۱۴۰۵", "unverified_replacement", "5"),
    ):
        kb.put(source, f"{source}.txt", (text + units + ".").encode(),
               metadata=SourceMetadata(institution="دانشگاه تهران", source_kind="curriculum",
                                       entry_years=cohort, term=term, source_status=status))
    for question in (query, "در چارت دانشگاه تهران در نیمسال اول ۱۴۰۵، درس معماری آزمایشی برای ورودی ۱۴۰۳ چند واحد است؟"):
        result = answer(kb, question)
        assert result.action == "answer"
        assert [citation.chunk.source for citation in result.citations] == ["cohort"]
        assert "تعداد واحد 4" in result.text
    for question in (
        query.replace("۱۴۰۳", "۱۴۰۵"),
        query.replace("۱۴۰۳", "۱۴۰۳ و ۱۴۰۴"),
        "در چارت دانشگاه تهران در نیمسال دوم ۱۴۰۵، درس معماری آزمایشی برای ورودی ۱۴۰۳ چند واحد است؟",
    ):
        result = answer(kb, question)
        assert result.action == "abstain"
        assert "سال ورود" in result.text
