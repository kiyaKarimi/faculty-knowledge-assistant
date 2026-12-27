"""Everyday wording around a question: greetings, fillers, sensitive requests and follow-ups."""
import re

from .scope import normalize

OPENERS = re.compile(
    r"^(?:(?:سلام(?: علیکم)?|درود|وقت(?: شما)? ?بخیر|صبح بخیر|روز بخیر|خسته نباشید|ببخشید|عذر ?می ?خوام|لطفا|استادجان|"
    r"(?:می ?شه|میشه|ممکنه|می ?شود)(?: لطفا)? (?:بگید|بگی|بگین|بگویید|بفرمایید)|بگید|بگین|بگو|بفرمایید|"
    r"(?:می ?خواستم|میخواستم|می ?خوام|میخوام) (?:بدونم|بپرسم)|یه سوال(?: داشتم)?|سوال داشتم)(?![\w])[\s،,.!:؛-]*)+"
)
CLOSERS = re.compile(r"(?:[\s،,.!]+(?:لطفا|ممنون(?: میشم)?|مرسی|تشکر|رو (?:می ?خواستم|میخواستم|می ?خوام|میخوام)))+(?=[\s؟?.!]*$)")
GREETING_ONLY = re.compile(r"(?:سلام|درود|وقت بخیر|صبح بخیر|خسته نباشید|خوبی|خوبین|خوب هستید|چطوری|چه خبر|[\s،,.!؟?])+")
THANKS_ONLY = re.compile(r"(?:ممنون(?:م)?|مرسی|متشکرم|تشکر|دمت گرم|خداحافظ|[\s،,.!])+")
DANGER = re.compile(r"خودکشی|خودم ?را ?بکشم|خودمو بکشم|می ?خوام بمیرم|میخوام بمیرم|دیگه نمی ?کشم|به خودم آسیب|خودزنی|زندگی(?:م)? بی ?معنی")
DISTRESS = re.compile(r"حالم (?:خیلی )?(?:بده|خرابه)|خیلی خسته ?(?:شدم|ام)|افسرده|استرس دارم|اضطراب دارم|ناامید(?:م| شدم)")
PRIVATE_REQUEST = re.compile(r"ایمیل|پست الکترونیک|(?:آدرس|ادرس|نشانی)(?: خانه| خونه| منزل)|شماره(?: ی)? (?:تماس|موبایل|تلفن)")
EXAM_CONTENT = re.compile(r"(?:منابع|منبع|رفرنس|کتاب|جزوه)(?: ی)? امتحان|(?:سوال|سؤال|جواب|پاسخ ?نامه)(?:ات| ?های| ?ای|های)?(?: ی)? امتحان|نمونه سوال")
CALENDAR = re.compile(r"انتخاب واحد(?: ترم(?: بعد| جدید)?)? (?:کی|چه زمانی)|(?:امتحان(?:ات| ?ها)(?:ی پایان ?ترم)?|انتخاب واحد|کلاس ?ها)\s*(?:از )?(?:کی|چه تاریخی|چه زمانی)\s*(?:شروع|است|هست)|"
                      r"(?:امتحانات|انتخاب واحد)\s*(?:از )?کیه?\b|(?:کی|چه تاریخی) (?:امتحانات|انتخاب واحد) شروع")
FOLLOWUP = re.compile(r"\b(?:کلاسش|اتاقش|امتحانش|استادش|مدرسش|ساعتش|زمانش|واحدش|تاریخش|گروهش)\b")

WELCOME = ("سلام! دربارهٔ استاد، زمان، کلاس و امتحان درس‌ها، چارت معماری کامپیوتر و بعضی مقررات بپرسید. "
           "مثلاً: «کلاس پردازش زبان طبیعی کجاست؟»")
SAFETY = ("متأسفم که این‌قدر تحت فشارید. من فقط اطلاعات دانشکده را می‌دانم، ولی تنها نمانید و همین امروز با "
          "مرکز مشاورهٔ دانشگاه یا یک آدم نزدیک حرف بزنید. اگر در خطر فوری هستید یا فکر آسیب‌زدن به خودتان دارید، "
          "با اورژانس ۱۱۵ تماس بگیرید.")
SUPPORT = ("متأسفم که روزهای سختی دارید. مرکز مشاورهٔ دانشگاه می‌تواند کمک کند و حرف‌زدن با یک دوست هم خوب است. "
           "اگر دربارهٔ درس یا مقرراتی نگرانید، بپرسید تا در اسناد دنبالش بگردم.")


PLACE = re.compile(r"(?:دانشکده|دانشگاه|آموزش|کتابخانه|سلف|خوابگاه)[^.؟]{0,20}(?:کجاست|کجاس|آدرسش)")


def strip_politeness(question: str) -> str:
    """Drop greetings and thanks so they are not read as part of a course name."""
    text = " ".join(question.split())
    cleaned = OPENERS.sub("", text)
    cleaned = CLOSERS.sub("", cleaned).strip()
    return cleaned or text


def reply_without_search(question: str) -> str | None:
    """Return a fixed reply for messages that no source document should answer."""
    plain = normalize(question)
    if DANGER.search(plain):
        return SAFETY
    if DISTRESS.search(plain):
        return SUPPORT
    if GREETING_ONLY.fullmatch(plain):
        return WELCOME
    if THANKS_ONLY.fullmatch(plain):
        return "خواهش می‌کنم. اگر پرسش دیگری دارید، بفرستید."
    if PRIVATE_REQUEST.search(plain) and not re.search(r"\sو\s", plain):
        return "برای اطلاعات تماس شخصی شواهد قابل ارائه‌ای ندارم."
    if EXAM_CONTENT.search(plain):
        return "سؤال، پاسخ و منابع امتحان در اسناد من نیست. می‌توانم زمان امتحان درس را بگویم."
    if PLACE.search(plain) and "تا" not in plain.split():
        return "نشانی و مکان ساختمان‌ها در اسناد من نیست."
    if CALENDAR.search(plain) and not re.search(r"حذف|اعتراض", plain):
        return "تاریخ دقیق این مورد در اسناد فعال نیست. تقویم آموزشی دانشگاه را ببینید."
    return None
