from faculty_assistant.answering import answer
from faculty_assistant.storage import KnowledgeBase, SourceMetadata


def test_conjunction_inside_a_cited_name_is_not_a_second_subject(tmp_path):
    kb = KnowledgeBase(tmp_path / "kb.sqlite3")
    kb.put("برنامه", "s.txt",
           "مدرس پایگاه داده و بازیابی اطلاعات دکتر رضایی است و کلاس شنبه از ۱۰:۰۰ تا ۱۱:۳۰ در کلاس ۳ برگزار می‌شود.".encode(),
           metadata=SourceMetadata(source_kind="schedule"))
    result = answer(kb, "کلاس پایگاه داده و بازیابی اطلاعات چه ساعتی و در کدام اتاق برگزار می‌شود؟", "bm25")
    assert result.action == "answer"
    assert "۱۰:۰۰" in result.text



def test_compound_title_is_not_rewritten_into_a_different_plural_name(tmp_path):
    kb = KnowledgeBase(tmp_path / "kb.sqlite3")
    kb.put("برنامه", "s.txt",
           "درس شبکه عصبی و یادگیری عمیق با کد درس 8111042 و گروه 01؛ مدرس دکتر کلهر؛ کلاس 5؛ "
           "زمان دوشنبه از 15:00 تا 16:30.".encode(),
           metadata=SourceMetadata(source_kind="schedule", institution="دانشگاه تهران"))
    result = answer(kb, "کلاس شبکه عصبی و یادگیری عمیق چه ساعتی و در کدام اتاق برگزار می‌شود؟", "bm25")
    assert result.action == "answer"
    assert "15:00" in result.text and "کلاس 5" in result.text


def test_unknown_second_name_is_still_reported_as_missing(tmp_path):
    kb = KnowledgeBase(tmp_path / "kb.sqlite3")
    kb.put("برنامه", "s.txt",
           "مدرس پایگاه داده دکتر رضایی است و کلاس شنبه از ۱۰:۰۰ تا ۱۱:۳۰ در کلاس ۳ برگزار می‌شود.".encode(),
           metadata=SourceMetadata(source_kind="schedule"))
    result = answer(kb, "کلاس پایگاه داده و معماری سازمانی چه ساعتی برگزار می‌شود؟", "bm25")
    assert result.action != "answer"
