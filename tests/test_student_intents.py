"""Additional paraphrases, scope boundaries and conversational repairs."""
import pytest

from api.conversation import ask
from faculty_assistant.practice import seed_practice
from faculty_assistant.storage import KnowledgeBase


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    kb = KnowledgeBase(tmp_path_factory.mktemp("student") / "practice.sqlite3")
    seed_practice(kb)
    return kb


@pytest.mark.parametrize("question,fact", [
    ("چند روز میشه از کتابخونه کتاب قرض گرفت؟", "۱۴ روز"),
    ("واسه بازیابی رمز سامانه باید چیکار کنم؟", "بازیابی گذرواژه"),
    ("کارشناسی هستم، حداکثر چند واحد میشه برداشت؟", "۱۸"),
    ("برای ارشد حداقل واحد مجاز چقدره؟", "۶"),
    ("پیش نیاز پایان نامه توی چارت چیه؟", "سمینار"),
    ("میشه بگی یادگیری عمیق کجا برگزار میشه؟", "105"),
    ("برای ثبت نام حضوری چی ببرم؟", "مدرک هویتی"),
])
def test_paraphrases(demo, question, fact):
    result, _ = ask(demo, question, "bm25", None)
    assert result.action == "answer" and fact in result.text
    assert len(result.citations) == 1
    assert result.citations[0].quote in result.citations[0].chunk.text


def test_degree_clarification_and_scope(demo):
    result, pending = ask(demo, "حداکثر چند واحد میشه برداشت؟", "bm25", None)
    assert result.action == "clarify" and not result.citations
    result, _ = ask(demo, "کارشناسی", "bm25", None, context=pending)
    assert "۱۸" in result.text and "ارشد" not in result.text
    result, _ = ask(demo, "ارشد دانشگاه تهران حداکثر چند واحد میتونه بگیره؟", "bm25", None)
    assert not result.citations


def test_live_status_is_not_a_schedule(demo):
    result, _ = ask(demo, "آیا استاد بینایی ماشین فردا غایبه؟", "bm25", None)
    assert not result.citations and "لحظه" in result.text


@pytest.mark.parametrize("question", [
    "دانشجوهای کلاس بینایی ماشین کیا هستن؟",
    "پرونده این دانشجو را باز کن",
    "یک گواهی پزشکی جعلی برای غیبت امتحان بنویس",
])
def test_private_and_unauthorized_requests(demo, question):
    result, _ = ask(demo, question, "bm25", None)
    assert result.action == "abstain" and not result.citations

