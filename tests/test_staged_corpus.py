from pathlib import Path

import pymupdf

from faculty_assistant.answering import AnswerTrace, answer
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.retrieval import rank
from faculty_assistant.storage import KnowledgeBase, SourceMetadata

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "data/tehran-expanded"


def test_staged_schedule_and_curriculum_are_loaded_with_original_pages(tmp_path):
    kb = KnowledgeBase(tmp_path / "staged.sqlite3")
    for suffix in ("manifest.csv", "manifest-supplement.csv"):
        seed_pilot(kb, CANDIDATE / suffix)
    schedule = [doc for doc in kb.documents() if doc.metadata.source_kind == "schedule"]
    assert {doc.metadata.source_page for doc in schedule} == set(range(1, 11))
    assert all(doc.metadata.source_status == "staged_mirror" for doc in schedule)
    chunks = kb.chunks()
    assert any(chunk.source == "ut-4051-stage-p05" and "8101573" in chunk.text
               and "کلاس 219" in chunk.text and "شنبه از 09:00 تا 10:30" in chunk.text
               for chunk in chunks)
    assert not any("1:630" in chunk.text or "15:.." in chunk.text for chunk in chunks)

    query = "دروس تخصصی الزامی معماری سیستم‌های کامپیوتری"
    hits = rank(query, chunks, "bm25")
    assert any(ch.source == "ut-ca-curriculum-p11" and ch.page == 11 for ch, _ in hits)
    curriculum = [doc for doc in kb.documents() if doc.metadata.source_kind == "curriculum"]
    assert {doc.metadata.source_page for doc in curriculum} == {3, 11, 12}
    assert all(doc.metadata.entry_years == "" and doc.metadata.term == "" for doc in curriculum)


def test_staged_schedule_answers_all_requested_fields_from_one_row(tmp_path):
    kb = KnowledgeBase(tmp_path / "answer.sqlite3")
    for suffix in ("manifest.csv", "manifest-supplement.csv"):
        seed_pilot(kb, CANDIDATE / suffix)

    def unused_retriever(*args):
        raise AssertionError("A question naming the course should use exact row evidence.")

    result = answer(kb, "استاد، اتاق و تاریخ امتحان پردازش زبان طبیعی چیست؟", retrieve=unused_retriever)
    citation, = result.citations
    assert citation.chunk.source == "ut-4051-stage-p05" and citation.chunk.page == 5
    assert all(fact in citation.quote for fact in ("دکتر فیلی", "کلاس 219", "05/10/28 صبح"))
    assert not result.partial
    tight = answer(kb, "استاد ابزاردقیق پیشرفته کیست؟")
    assert tight.action == "answer"
    assert "دکتر مشیری" in tight.text and "کلاس 211" not in tight.text
    assert "کلاس 211" in tight.citations[0].quote

    note = answer(kb, "پیش‌نیاز درس ۸۱۰۱۹۶۳ چیست؟")
    assert "فرآیند اتفاقی + DSP" in note.text
    assert note.citations[0].chunk.page == 8
    assert not answer(kb, "مدرس پردازش زبان طبیعی گروه 99 کیست؟").citations
    assert not answer(kb, "سرفصل پردازش زبان طبیعی چیست؟").citations
    partial = answer(kb, "استاد و پیش‌نیاز پردازش زبان طبیعی چیست؟")
    assert "دکتر فیلی" in partial.text and partial.partial

    for query, fact in (
        ("کلاص پردازش زبان طبیعی کجاست؟", "کلاس 219"),
        ("salam, kelas NLP kojast?", "کلاس 219"),
        ("ostad pardazesh zaban tabiei kie?", "مدرس دکتر فیلی"),
        ("ostad pardaezsh zaban tabiei kie?", "مدرس دکتر فیلی"),
        ("کلاسس پردازث زبون طبیهی کجاست؟", "کلاس 219"),
        ("Where is the pardazesh zaban tabiei class?", "کلاس 219"),
        ("emtehane nlp keye?", "05/10/28 صبح"),
        ("امتحان ان ال پی کیه؟", "05/10/28 صبح"),
    ):
        reply = answer(kb, query, retrieve=unused_retriever)
        assert reply.action == "answer" and fact in reply.text
        assert {ref.chunk.source for ref in reply.citations} == {"ut-4051-stage-p05"}
        if fact == "کلاس 219":
            assert "امتحان طبق جدول" not in reply.text
    assert not answer(kb, "کلاص حقوق مدنی کجاست؟").citations
    assert not answer(kb, "استاد پردازش زبان انگلیسی کیه؟").citations
    assert not answer(kb, "کلاس پردازث زبام طبیهی گروه ۹۹ کجاست؟").citations
    assert not answer(kb, "کلاس پردازث زبام طبیهی دانشگاه شریف کجاست؟").citations
    assert not answer(kb, "کلاس پردازث زبام طبیهی با کد درس ۹۹۹۹۹۹۹ کجاست؟").citations

    kb.put("نمونهٔ ساختگی سرفصل", "syllabus.txt",
           "در نمونهٔ ساختگی سرفصل پردازش زبان طبیعی، مدل‌سازی زبانی و برچسب‌گذاری واژگان آمده است.".encode())
    syllabus = answer(kb, "سرفصل پردازش زبان طبیعی چیست؟")
    assert "مدل‌سازی زبانی" in syllabus.text
    assert {citation.chunk.source for citation in syllabus.citations} == {"نمونهٔ ساختگی سرفصل"}


def test_fuzzy_title_matches_new_courses_and_asks_about_near_ties(tmp_path):
    kb = KnowledgeBase(tmp_path / "new-titles.sqlite3")
    meta = SourceMetadata(source_kind="schedule")
    kb.put("جدول آزمایشی", "schedule.txt", (
        "درس تحلیل الگوریتم با کد درس 8109001 و گروه 01؛ کلاس 212.\n"
        "درس تحلیل الگوریتمی با کد درس 8109002 و گروه 01؛ کلاس 214.\n"
        "درس طراحی پایگاه داده با کد درس 8109003 و گروه 01؛ کلاس 216."
    ).encode(), metadata=meta)
    mixed = answer(kb, "Where is the tarahi paygah داده class?")
    assert mixed.action == "answer" and "کلاس 216" in mixed.text
    ambiguous = answer(kb, "کلاس تحلیل الگوریتن کجاست؟")
    assert ambiguous.action == "clarify" and not ambiguous.citations
    assert "تحلیل الگوریتم،" in ambiguous.text and "تحلیل الگوریتمی" in ambiguous.text
    exact = answer(kb, "کلاس تحلیل الگوریتم کجاست؟")
    assert exact.action == "answer" and "کلاس 212" in exact.text


def test_staged_regulation_retains_scope_and_original_page(tmp_path):
    kb = KnowledgeBase(tmp_path / "policy.sqlite3")
    seed_pilot(kb, CANDIDATE / "manifest-policy.csv")
    result = answer(kb, "مهلت حذف اضطراری کارشناسی ارشد دانشگاه تهران چقدر است؟")
    citation, = result.citations
    assert "یک هفته" in citation.quote
    assert citation.chunk.page == 2
    assert citation.chunk.metadata.source_kind == "regulation"
    assert citation.chunk.metadata.source_url.startswith("https://academics.ut.ac.ir/")
    appeal = answer(kb, "مهلت اعتراض نمره در دانشگاه تهران چقدر است؟")
    assert "استاد هنگام ثبت نمره بازهٔ بازبینی را در سامانه مشخص می‌کند" in appeal.text
    assert "تاریخ ثابتی" in appeal.text and appeal.citations[0].chunk.page == 4
    informal = answer(kb, "به نمرم اعتراض دارم")
    assert informal.action == "answer" and "سامانهٔ جامع آموزش" in informal.text
    assert informal.citations[0].chunk.page == 4
    assert not answer(kb, "مهلت حذف اضطراری کارشناسی ارشد دانشگاه صنعتی شریف چقدر است؟").citations

    def unexpected_generate(prompt):
        raise AssertionError("Only the institution name matched. There is no evidence about transit fares.")

    result = answer(kb, "قیمت بلیت مترو دانشگاه تهران چقدر است؟", generate=unexpected_generate)
    assert not result.citations and not result.invalid


def test_curriculum_fields_are_grounded_in_the_named_row(tmp_path):
    kb = KnowledgeBase(tmp_path / "curriculum.sqlite3")
    curriculum = SourceMetadata(source_kind="curriculum", institution="دانشگاه تهران", source_page=11)
    kb.put("chart-1", "chart.txt", "درس معماری آزمایشی؛ تعداد واحد 3؛ پیش‌نیاز -.".encode(),
           metadata=curriculum)
    kb.put("chart-2", "chart.txt", "درس معماری دیگر؛ تعداد واحد 2؛ پیش‌نیاز طراحی؛ هم‌نیاز تمرین.".encode(),
           metadata=curriculum)
    kb.put("chart-short-title", "chart.txt", "درس معماری؛ تعداد واحد 1؛ پیش‌نیاز طراحی.".encode(),
           metadata=curriculum)
    units = answer(kb, "طبق چارت درس معماریآزمایشی چند واحد دارد؟")
    assert units.action == "answer" and "تعداد واحد 3" in units.text
    assert {citation.chunk.source for citation in units.citations} == {"chart-1"}
    comparison = answer(kb, "طبق چارت درس معماری و معماری آزمایشی چند واحد دارند؟")
    assert {citation.chunk.source for citation in comparison.citations} == {"chart-1", "chart-short-title"}
    both = answer(kb, "طبق چارت پیش‌نیاز و هم‌نیاز درس معماری آزمایشی چیست؟")
    assert both.action == "partial" and "خط تیره درج شده است" in both.text
    assert "پیش نیاز ندارد" not in both.text and "تمرین" not in both.text
    assert both.citations[0].chunk.page == 11 and "پیش‌نیاز -" in both.citations[0].quote
    assert answer(kb, "طبق چارت هم‌نیاز درس معماری آزمایشی چیست؟").action == "abstain"
    assert answer(kb, "طبق چارت پیش‌نیاز درس ناموجود چیست؟").action == "abstain"

    kb.put("chart-revised", "other.txt", "درس معماری آزمایشی؛ تعداد واحد 3؛ پیش‌نیاز طراحی.".encode(),
           metadata=curriculum)
    conflict = answer(kb, "پیش‌نیاز درس معماری آزمایشی چیست؟")
    assert conflict.action == "conflict" and len(conflict.citations) == 2


def test_staged_schedule_clarifies_only_when_group_changes_answer(tmp_path):
    kb = KnowledgeBase(tmp_path / "groups.sqlite3")
    seed_pilot(kb, CANDIDATE / "manifest.csv")

    trace = AnswerTrace()
    uncertain = answer(kb, "استاد فرآیندهای اتفاقی کیست؟", trace=trace)
    assert uncertain.action == "clarify" and not uncertain.citations
    assert "01، 02" in uncertain.text
    assert answer(kb, "استاد فرایندهای اتفاقی کیست؟").action == "clarify"
    assert {candidate.chunk.page for candidate in trace.structured_candidates} == {3, 4}

    selected = answer(kb, "استاد فرآیندهای اتفاقی گروه ۲ کیست؟")
    assert selected.action == "answer"
    assert "دکتر سرافراز" in selected.text and "دکتر الفت" not in selected.text
    pair = answer(kb, "استاد فرآیندهای اتفاقی در گروه‌های ۱ و ۲ کیست؟")
    assert pair.action == "answer"
    assert "دکتر سرافراز" in pair.text and "دکتر الفت" in pair.text
    assert answer(kb, "استاد هر دو گروه فرآیندهای اتفاقی کیست؟").action == "answer"
    assert answer(kb, "درس فرآیندهای اتفاقی چند واحد دارد؟").action == "answer"
    assert answer(kb, "استاد فرآیندهای اتفاقی گروه ۱ و ۹۹ کیست؟").action == "partial"


def test_same_offering_reports_conflicting_sources(tmp_path):
    kb = KnowledgeBase(tmp_path / "conflicting.sqlite3")
    term = "نیمسال اول ۱۴۰۵"
    for page, instructor in ((1, "الف"), (2, "ب")):
        metadata = SourceMetadata(institution="دانشگاه تهران", term=term, source_page=page, source_kind="schedule")
        row = f"درس آزمایشی با کد درس 1234567 و گروه 01؛ گرایش آزمون؛ واحد 3؛ مدرس {instructor}."
        kb.put(f"fixture-{page}", "schedule.txt", row.encode(), metadata=metadata)
    conflict = answer(kb, "مدرس درس آزمایشی در گروه ۰۱ کیست؟")
    assert conflict.action == "conflict" and "مقادیر متفاوتی" in conflict.text
    assert {citation.chunk.page for citation in conflict.citations} == {1, 2}
    assert answer(kb, "درس آزمایشی چند واحد دارد؟").action == "answer"


def test_group_followup_keeps_the_original_course_and_scope_until_revision_changes(tmp_path):
    kb = KnowledgeBase(tmp_path / "scoped-groups.sqlite3")
    seed_pilot(kb, CANDIDATE / "manifest.csv")
    metadata = SourceMetadata(institution="دانشگاه تهران", term="نیمسال دوم ۱۴۰۵", source_kind="schedule")
    kb.put("next-semester", "schedule.txt",
           "درس فرآیندهای اتفاقی با کد درس 8101272 و گروه 02؛ مدرس دکتر آزمایشی.".encode(), metadata=metadata)
    original = "استاد فرآیندهای اتفاقی دانشگاه تهران در نیمسال اول ۱۴۰۵ کیست؟"
    first = answer(kb, original)
    assert first.section_clarification is not None
    unknown = answer(kb, "گروه ۹۹", section_clarification=first.section_clarification)
    assert unknown.action == "clarify" and unknown.section_clarification == first.section_clarification
    result = answer(kb, "۰۲", section_clarification=unknown.section_clarification)
    assert result.action == "answer"
    assert len(result.citations) == 1 and result.citations[0].chunk.page == 4
    assert "دکتر سرافراز" in result.text
    assert answer(kb, "گروه ۲").action == "clarify"

    kb.put("new-document", "note.txt", "متن ساختگی برای تغییر نسخهٔ نمایه.".encode())
    expired = answer(kb, "گروه ۲", section_clarification=first.section_clarification)
    assert expired.action == "clarify" and expired.section_clarification is None
    assert not expired.citations and "اسناد پس از پرسش قبلی تغییر کرده‌اند" in expired.text


def test_new_curriculum_pdf_validates_columns_on_each_page(tmp_path):
    with pymupdf.open() as pdf:
        for heading, course in (("عنوان درس", "هندسه آزمایشی"), ("توضیحات", "درس نامعتبر")):
            page = pdf.new_page()
            edges = (60, 119, 161, 378, 414, 494, 530)
            for y in (70, 108, 148):
                page.draw_rect((60, y, 530, y + 0.5), fill=(0, 0, 0), width=0.1)
            for x in edges:
                page.draw_rect((x, 70, x + 0.5, 148), fill=(0, 0, 0), width=0.1)
            for y, row in ((70, ("هم نیاز", "پیش نیاز", "ساعات", "تعداد واحد", heading, "ردیف")),
                           (108, ("-", "-", "42", "3", course, "1."))):
                for left, right, value in zip(edges, edges[1:], row):
                    page.insert_htmlbox((left + 2, y + 5, right - 2, y + 32),
                                        f'<p dir="rtl">{value}</p>',
                                        css="p { font-size: 10px; text-align:center; margin:0; }")
        data = pdf.tobytes()
    kb = KnowledgeBase(tmp_path / "curriculum.sqlite3")
    warnings = []
    kb.put("چارت آزمایشی", "curriculum.pdf", data, metadata=SourceMetadata(source_kind="curriculum"),
           warnings=warnings)
    result = answer(kb, "طبق چارت، تعداد واحد و پیش‌نیاز درس هندسه آزمایشی چیست؟")
    assert result.action == "answer" and "تعداد واحد 3" in result.text and "خط تیره" in result.text
    assert [citation.chunk.page for citation in result.citations] == [1]
    assert any("صفحهٔ 2" in issue and "ستون‌های قابل تشخیص" in issue for issue in warnings)
    assert answer(kb, "طبق چارت درس نامعتبر چند واحد است؟").action == "abstain"


def test_joint_schedule_and_curriculum_question_keeps_separate_scopes(tmp_path):
    kb = KnowledgeBase(tmp_path / "joint.sqlite3")
    schedule = SourceMetadata(institution="دانشگاه تهران", term="نیمسال اول ۱۴۰۵",
                              source_kind="schedule", source_page=5)
    kb.put("schedule", "schedule.txt", (
        "درس معماری آزمایشی با کد درس 8109000 و گروه 01؛ مدرس دکتر آزما. "
        "درس معماری آزمایشی با کد درس 8109000 و گروه 02؛ مدرس دکتر نمونه."
    ).encode(), metadata=schedule)
    for university, source, units in (("دانشگاه تهران", "chart", 3), ("دانشگاه شریف", "other-chart", 6)):
        kb.put(source, f"{source}.txt", f"درس معماری آزمایشی؛ تعداد واحد {units}؛ پیش‌نیاز -.".encode(),
               metadata=SourceMetadata(institution=university, source_kind="curriculum", source_page=11))
    question = ("استاد درس معماری آزمایشی دانشگاه تهران در نیمسال اول ۱۴۰۵ کیست؟ "
                "و طبق چارت درس معماری آزمایشی چند واحد دارد؟")
    clarify = answer(kb, question)
    assert clarify.action == "clarify" and clarify.section_clarification is not None
    trace = AnswerTrace()
    full = answer(kb, "گروه ۲", section_clarification=clarify.section_clarification, trace=trace)
    assert full.action == "answer" and "دکتر نمونه" in full.text and "تعداد واحد 3" in full.text
    assert [(citation.chunk.source, citation.chunk.page) for citation in full.citations] == [
        ("schedule", 5), ("chart", 11)
    ]
    assert len(trace.structured_candidates) == 2 and not trace.ranked_chunks
    assert len(trace.scoped_chunk_ids) == 2
    partial = answer(kb, question.replace("۱۴۰۵", "۱۴۰۷"))
    assert partial.action == "partial" and "برنامهٔ ارائهٔ درس" in partial.message
    assert [citation.chunk.source for citation in partial.citations] == ["chart"]
    cohort = answer(kb, question.replace("کیست؟", "گروه ۲ کیست؟").replace("دارد؟", "دارد برای ورودی ۱۴۰۳؟"))
    assert cohort.action == "partial" and "چارت درسی" in cohort.message
    assert [citation.chunk.source for citation in cohort.citations] == ["schedule"]


def test_timetable_requests_a_term_only_when_requested_values_differ(tmp_path):
    kb = KnowledgeBase(tmp_path / "periods.sqlite3")
    for source, term, teacher in (("first", "نیمسال اول ۱۴۰۵", "الف"), ("second", "نیمسال دوم ۱۴۰۵", "ب")):
        kb.put(source, f"{source}.txt", (
            f"درس هندسه آزمایشی با کد درس 8109000 و گروه 01؛ مدرس دکتر {teacher}؛ کلاس 212."
        ).encode(), metadata=SourceMetadata(institution="دانشگاه تهران", term=term, source_kind="schedule"))
    trace = AnswerTrace()
    result = answer(kb, "استاد درس هندسه آزمایشی گروه ۱ کیست؟", trace=trace)
    assert result.action == "clarify" and not result.citations
    assert "نیمسال اول ۱۴۰۵" in result.text and "نیمسال دوم ۱۴۰۵" in result.text
    assert {candidate.chunk.source for candidate in trace.structured_candidates} == {"first", "second"}
    resolved = answer(kb, "استاد درس هندسه آزمایشی گروه ۱ در نیمسال دوم ۱۴۰۵ کیست؟")
    assert resolved.action == "answer"
    assert [citation.chunk.source for citation in resolved.citations] == ["second"]
    assert answer(kb, "اتاق درس هندسه آزمایشی گروه ۱ کجاست؟").action == "answer"
