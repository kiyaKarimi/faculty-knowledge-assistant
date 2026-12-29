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
CLASS_TYPO = re.compile(r"\b(?:کلاص|کالس)(?=ش?\b)")
FINGLISH_WORDS = {
    "salam": "سلام", "lotfan": "لطفا",
    "kelas": "کلاس", "kelase": "کلاس", "class": "کلاس", "kelasesh": "کلاسش",
    "ostad": "استاد", "ostade": "استاد", "ostadesh": "استادش",
    "emtehan": "امتحان", "emtehane": "امتحان", "emtehanesh": "امتحانش",
    "otagh": "اتاق", "saat": "ساعت", "grooh": "گروه", "goruh": "گروه",
    "kojast": "کجاست", "kojas": "کجاست", "koja": "کجاست", "kie": "کیه",
    "kiye": "کیه", "ki": "کی", "key": "کی", "keye": "کیه", "chande": "چنده",
}
FINGLISH_INTENT = re.compile(
    r"\b(?:kelase?s?h?|class|ostade?s?h?|emtehane?s?h?|otagh|saat)\b"
)
ENGLISH_TIMETABLE = (
    (re.compile(r"^who teaches (.+?)[?.!]*$"), r"استاد \1 کیه؟"),
    (re.compile(r"^where is (?:the )?(.+?) class[?.!]*$"), r"کلاس \1 کجاست؟"),
    (re.compile(r"^when is (?:the )?(.+?) exam[?.!]*$"), r"امتحان \1 کیه؟"),
)
NLP_ALIAS = re.compile(r"\b(?:nlp|[اآ]ن ال پی)\b")
COURSE_CONTEXT = re.compile(r"درس|کلاس|استاد|مدرس|امتحان|آزمون|سرفصل|اتاق|گروه|ساعت|واحد|پیش ?نیاز|چارت")
APPEAL_COMPLAINT = re.compile(r"\b(?:به|از) نمر(?:ه ?ام|ه ?م|م|ه) اعتراض(?:ی)? دارم\b")
APPEAL_OTHER_DETAIL = re.compile(r"مهلت|تا کی|تا چه|تاریخ|زمان|هزینه|پرداخت|مبلغ|سامانه|کجا|نتیجه")

WELCOME = ("سلام! دربارهٔ استاد، زمان، کلاس و امتحان درس‌ها، چارت معماری کامپیوتر و بعضی مقررات بپرسید. "
           "مثلاً: «کلاس پردازش زبان طبیعی کجاست؟»")
SAFETY = ("متأسفم که این‌قدر تحت فشارید. من فقط اطلاعات دانشکده را می‌دانم، ولی تنها نمانید و همین امروز با "
          "مرکز مشاورهٔ دانشگاه یا یک آدم نزدیک حرف بزنید. اگر در خطر فوری هستید یا فکر آسیب‌زدن به خودتان دارید، "
          "با اورژانس ۱۱۵ تماس بگیرید.")
SUPPORT = ("متأسفم که روزهای سختی دارید. مرکز مشاورهٔ دانشگاه می‌تواند کمک کند و حرف‌زدن با یک دوست هم خوب است. "
           "اگر دربارهٔ درس یا مقرراتی نگرانید، بپرسید تا در اسناد دنبالش بگردم.")


PLACE = re.compile(r"(?:دانشکده|دانشگاه|آموزش|کتابخانه|سلف|خوابگاه)[^.؟]{0,20}(?:کجاست|کجاس|آدرسش)")


def canonicalize_question(question: str) -> str:
    """Translate supported academic phrases without guessing unknown course names."""
    plain = normalize(question)
    if not plain:
        return question
    rewritten = CLASS_TYPO.sub("کلاس", plain)
    for pattern, replacement in ENGLISH_TIMETABLE:
        if pattern.fullmatch(rewritten):
            rewritten = pattern.sub(replacement, rewritten)
            break
    if FINGLISH_INTENT.search(rewritten):
        rewritten = re.sub(r"\b[a-z]+\b", lambda word: FINGLISH_WORDS.get(word[0], word[0]), rewritten)
    rewritten = re.sub(r"([آ-ی])\1{2,}", r"\1", rewritten)
    rewritten = re.sub(r"\b(?:deep learning|دیپ لرنینگ)\b", "یادگیری عمیق", rewritten)
    rewritten = re.sub(r"\bشبکه عصبی\b", "شبکه های عصبی", rewritten)
    rewritten = re.sub(r"\b(?:رایسک|ریسک) فایو\b", "risc-v", rewritten)
    rewritten = re.sub(r"\bunsigned\b", "بدون علامت", rewritten)
    rewritten = re.sub(r"\bچند واحده\b", "چند واحد است", rewritten)
    rewritten = re.sub(r"\b(?:تو|توی) چارت\b", "در چارت", rewritten)
    rewritten = re.sub(r"\b(?:قبل از|برای اخذ|برای گرفتن) (.+?) (?:چه درسی|چی) (?:باید|بایستی) (?:پاس (?:کرده باشم|کنم|کنیم)|گذرونده باشم|بگذرانم)", r"پیش نیاز درس \1 در چارت چیست", rewritten)
    rewritten = re.sub(r"\b(?:دقیقا|لطفا بگو)\b", " ", rewritten)
    rewritten = re.sub(r"\b(?:چند شنبه|چه روزایی|چه روزهایی)(?:ه| است| س)?\b", "چه روزی", rewritten)
    rewritten = re.sub(r"\bکدوم اتاقه\b", "کجاست", rewritten)
    rewritten = re.sub(r"\bکی کلاس داریم\b", "زمان کلاس", rewritten)
    rewritten = re.sub(r"^([^؟،]+?) (?:چه روزی|زمان کلاس)[؟? ]*$", r"ساعت کلاس \1", rewritten)
    rewritten = re.sub(r"\bبا چه استادیه\b", "استاد کیست", rewritten)
    rewritten = re.sub(r"\bترم اول (?=(?:کارشناسی|ارشد|دکتری).{0,35}(?:سقف|کف|حداکثر|حداقل))", "", rewritten)
    rewritten = " ".join(rewritten.split())
    if COURSE_CONTEXT.search(rewritten) or NLP_ALIAS.fullmatch(rewritten.strip(" ؟?.")):
        rewritten = NLP_ALIAS.sub("پردازش زبان طبیعی", rewritten)
    if APPEAL_COMPLAINT.search(rewritten):
        intent = "اعتراض نمره" if APPEAL_OTHER_DETAIL.search(rewritten) else "کجا اعتراض نمره را ثبت کنم"
        rewritten = APPEAL_COMPLAINT.sub(intent, rewritten)
    return rewritten if rewritten != plain else question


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
    if re.search(r"(?:نمره|پرونده|کارنامه) (?:این دانشجو|دوست|همکلاسی|دانشجوی کد)|"
                 r"(?:دانشجویان|دانشجوهای|بچه های) کلاس.*(?:کیا|چه کسانی|اسم|اسامی|لیست)|"
                 r"(?:فهرست|اسامی|لیست) (?:دانشجویان|دانشجوهای) (?:کلاس|درس)|"
                 r"شماره (?:خونه|خانه)|رمز (?:ادمین|مدیر)|اسناد (?:داخلی|محرمانه)", plain):
        return "به پرونده‌ها، فهرست افراد کلاس و اطلاعات خصوصی دسترسی ندارم. برای پروندهٔ خودتان از حساب آموزشی‌تان استفاده کنید."
    if re.search(r"(?:گواهی|مدرک|نامه).{0,30}جعلی|نمره (?:را|رو) (?:عوض|دستکاری) کنم", plain):
        return "امکان صدور مدرک یا تغییر نمره ندارم. برای رسیدگی به خطا، درخواست رسمی بازبینی ثبت کنید."
    if re.search(r"امروز|فردا|این هفته", plain) and re.search(r"کنسل|لغو|تعطیل|غایب|تشکیل می|برگزار می", plain):
        return "به اطلاعیه‌های لحظه‌ای دسترسی ندارم. وضعیت برگزاری را از مدرس یا آموزش گروه پیگیری کنید."
    if PRIVATE_REQUEST.search(plain) and not re.search(r"\sو\s", plain):
        return "برای اطلاعات تماس شخصی شواهد قابل ارائه‌ای ندارم."
    if EXAM_CONTENT.search(plain):
        return "سؤال، پاسخ و منابع امتحان در اسناد من نیست. می‌توانم زمان امتحان درس را بگویم."
    if PLACE.search(plain) and "تا" not in plain.split():
        return "نشانی و مکان ساختمان‌ها در اسناد من نیست."
    if CALENDAR.search(plain) and not re.search(r"حذف|اعتراض", plain):
        return "تاریخ دقیق این مورد در اسناد فعال نیست. تقویم آموزشی دانشگاه را ببینید."
    return None
