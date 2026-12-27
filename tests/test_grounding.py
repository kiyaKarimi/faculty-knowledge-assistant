"""A passage that only shares common words with the question is not an answer."""
from pathlib import Path

import pytest

from faculty_assistant.answering import answer
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.storage import KnowledgeBase

CORPUS = Path(__file__).resolve().parents[1] / "data/tehran-expanded"


@pytest.fixture(scope="module")
def kb(tmp_path_factory):
    base = KnowledgeBase(tmp_path_factory.mktemp("grounding") / "tehran.sqlite3")
    for manifest in ("manifest.csv", "manifest-supplement.csv", "manifest-policy.csv"):
        seed_pilot(base, CORPUS / manifest)
    return base


@pytest.mark.parametrize("question", [
    "سقف واحد در هر نیمسال چند است؟",
    "حذف اضطراری برای دانشجوی کارشناسی چند درس است؟",
    "مهلت حذف اضطراری دانشجوی کارشناسی کی است؟",
    "پیش‌نیاز درس سیگنال‌ها و سیستم‌ها چیست؟",
    "پیش‌نیاز شبکه‌های کامپیوتری چیه؟",
    "حداکثر چند درس جبرانی در نمرهٔ معدل حساب می‌شود؟",
    "ظرفیت پذیرش گرایش معماری چند نفر است؟",
    "الکترونیک قدرت ۳ تو کدوم کلاسه؟",
    "توی بازنگری برنامهٔ ارشد معماری چه درس‌هایی حذف شدن؟",
    "معماری RV32I چند تا ثبات عدد صحیح دارد؟",
    "طول هر دستور در RV32I چند بیت است؟",
])
def test_shared_vocabulary_is_not_an_answer(kb, question):
    result = answer(kb, question)
    assert result.action == "abstain" and not result.citations


@pytest.mark.parametrize("question, expected", [
    ("دانشجوی ارشد چند درس را می‌تواند حذف اضطراری کند؟", "فقط برای یک درس"),
    ("مهلت حذف اضطراری چه زمانی است؟", "یک هفته پیش از شروع امتحانات"),
    ("حداکثر چند درس جبرانی باید گرفت؟", "حداکثر چهار درس جبرانی"),
    ("رجیسترهای عدد صحیح در RV32I چندبیتی هستند؟", "۳۲ بیت"),
    ("فرق DIV با DIVU چیه؟", "DIVU"),
    ("به نمره‌م اعتراض دارم، کجا باید ثبتش کنم؟", "سامانه"),
    ("درس‌های جبرانی معماری سیستم‌های کامپیوتری کدام‌اند؟", "سیستم‌های عامل"),
    ("از جدول ۳ چند درس باید انتخاب کنم؟", "حداقل سه درس و حداکثر هفت درس"),
])
def test_stated_rules_are_still_answered(kb, question, expected):
    assert expected in answer(kb, question).text
