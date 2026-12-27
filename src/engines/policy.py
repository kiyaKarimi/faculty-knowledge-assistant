"""Small evidence contracts for academic policy and campus-service questions."""
import re

PAYMENT = re.compile(r"هزینه|شهریه|پرداخت|مبلغ")
GPA = re.compile(r"معدل|میانگین نمره")
MINIMUM = re.compile(r"حداقل|کمینه|دست کم|نباید کمتر")
AMOUNT = re.compile(r"\d[\d٬،,.]*\s*(?:تومان|ریال)\b|رایگان|بدون هزینه")
PHD = re.compile(r"دکتری|رساله")
MASTER = re.compile(r"ارشد")
LIBRARY = re.compile(r"کتابخانه|کتابخونه")
OPEN_HOURS = re.compile(r"ساعت ?های? (?:کاری|کار|بازگشایی)|ساعت کاری|چه ساعتی باز|کی باز")
TIME_RANGE = re.compile(r"\d{1,2}(?::\d{2})?\s*(?:صبح|عصر|تا|الی)|ساعت\s+\d")
VISITING = re.compile(r"\b(?:میهمان|مهمان|مهمون)(?:ی|یم|ی گرفتن)?\b")
ABSENCE = re.compile(r"غیبت|غیاب|(?:جلسه|کلاس) ن(?:رم|رفتن|رفتم)")
DURATION = re.compile(r"سنوات|چند ترم|سقف ترم|سقف نیمسال|حداکثر (?:مدت|ترم|نیمسال)|طول دوره")
COUNT = re.compile(r"\d|یک|دو|سه|چهار|پنج|شش|هفت|هشت|نه|ده")
SEMESTERS = re.compile(r"ترم|نیم ?سال|سال تحصیلی")


def policy_signals(question: str) -> tuple[re.Pattern, ...] | None:
    if LIBRARY.search(question) and re.search(r"بسته|تعطیل", question):
        return LIBRARY, re.compile(r"بسته|تعطیل"), re.compile(r"شنبه|جمعه|ساعت|روز")
    if VISITING.search(question) and re.search(r"درخواست|دانشگاه|ترم|چطور|چجور|بگیرم|شرایط|موافقت|می ?شه|میشه|چیکار", question):
        return VISITING, re.compile(r"درخواست|موافقت|شرط|مجاز|مهلت|تایید")
    if ABSENCE.search(question):
        return ABSENCE, re.compile(r"جلسه|ساعت|حداکثر|حذف|مجاز|نمره")
    if DURATION.search(question) and (MASTER.search(question) or PHD.search(question)):
        degree = MASTER if MASTER.search(question) else PHD
        return degree, DURATION, SEMESTERS, COUNT
    return None


ATTRIBUTES = (
    (PAYMENT, AMOUNT),
    (GPA, COUNT),
    (OPEN_HOURS, TIME_RANGE),
    (re.compile(r"مهلت|تا چه تاریخی|تا چه زمانی|تا کی"), re.compile(r"مهلت|بازه|تا پایان|پیش از|تا \d")),
    (re.compile(r"چند واحد|تعداد واحد|حداکثر واحد"), re.compile(r"(?:\d+|یک|دو|سه|چهار|پنج|شش) واحد")),
    (re.compile(r"چند (?:نفر|جلسه|روز|هفته)"), COUNT),
    (re.compile(r"نام (?:مدرس|استاد)|چه کسی تدریس"), re.compile(r"(?:دکتر|مهندس|مدرس|استاد)\s+\S+")),
    (re.compile(r"در کدام اتاق|شماره اتاق"), re.compile(r"اتاق\s+\S+")),
)


def supports_attributes(question: str, evidence: str, degree: str = "") -> bool:
    """Check requested value types independently of the question's subject."""
    for requested, witness in ATTRIBUTES:
        if requested.search(question) and not witness.search(evidence):
            return False
    if GPA.search(question) and MINIMUM.search(question) and not MINIMUM.search(evidence):
        return False
    qualification = evidence + " " + degree
    return all(not level.search(question) or level.search(qualification) for level in (PHD, MASTER))
