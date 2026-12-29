"""Route common student requests to explicit facts in already scoped documents."""
import re

from core.answers import Answer, Citation
from faculty_assistant.scope import normalize


def matches(text, patterns):
    return all(re.search(pattern, text) for pattern in patterns)


# Each intent requires both a topic and evidence of the requested operation.
# Keep related sentences together when the second one refers to the first.
RULES = (
    ((r"امانت|قرض", r"کتاب", r"مدت|چند روز|چه مدت"), (r"امانت", r"\d+ روز")),
    ((r"کتاب", r"تمدید"), (r"تمدید", r"امانت", r"گزینه|انتخاب")),
    ((r"رمز|پسورد|گذرواژه", r"فراموش|یادم (?:رفته|نیست)|بازیابی|یادم نمی", r"آموزش|سامانه|ورود"),
     (r"بازیابی (?:رمز|گذرواژه)", r"ورود", r"هویت")),
    ((r"ریزنمر|ریز نمر", r"کجا|درخواست|پیگیری|بگیر"), (r"ریزنمر|ریز نمر", r"درخواست مدارک")),
    ((r"دفاع", r"داور|سالن|مراحل|درخواست دفاع", r"چطور|چگونه|مراحل|تعیین|رزرو"),
     (r"درخواست دفاع", r"داور", r"رزرو سالن")),
    ((r"مدرک|گواهی", r"ندارم|صادر نشده|نگرفتم|جایگزین", r"قبول|پذیرش|ثبت نام|مقطع قبلی"),
     (r"صادر نشده", r"جایگزین", r"پذیرش")),
    ((r"ظرفیت|جا ندار|جا نداشت|درس پر", r"استاد|درخواست|اضافه|افزایش", r"درس|انتخاب واحد"),
     (r"درخواست ظرفیت", r"استاد", r"کافی نیست|ثبت قطعی")),
    ((r"اعتراض|بازبینی", r"نمره", r"کجا|ثبت|مهلت|تا کی|سامانه|چطور"),
     (r"اعتراض", r"نمره", r"ثبت", r"سامانه")),
    ((r"حذف اضطراری", r"مهلت|تا کی|تا چه|چند روز|چند هفته|روز چند|قبل امتحان"),
     (r"حذف اضطراری", r"هفته پیش|روز \d+|هفته قبل|تا پایان")),
    ((r"شماره دانشجویی", r"دریافت|می گیرم|بگیرم|کی می"), (r"شماره دانشجویی", r"اعلام|دریافت")),
    ((r"ثبت نام", r"حضوری", r"مدارک|چی ببرم"), (r"ثبت نام حضوری", r"مدارک", r"عکس")),
    ((r"ثبت نام", r"شروع|اولین کار|از کجا", r"ورودی|قبول شد|پذیرش"), (r"شروع ثبت نام", r"فرم", r"مدارک")),
    ((r"انتخاب واحد", r"جا موندم|جا ماندم|یادم رفت|تأخیر|تاخیر|دیر شد"), (r"انتخاب واحد", r"تأخیر|تاخیر", r"درخواست")),
    ((r"پروپوزال|موضوع|راهنما", r"تغییر|عوض", r"استاد راهنما|موضوع پروپوزال"), (r"تغییر استاد راهنما", r"فرم")),
    ((r"معدل", r"محاسبه|حساب می|فرمول"), (r"معدل وزنی", r"تقسیم", r"واحد")),
)


def student_answer(q, chunks):
    if re.search(r"شماره تماس|خصوصی|دوستم|دیگران|رمز ادمین|شهریه|جریمه|پرداخت|هزینه|امروز|فردا|تاریخ دقیق|چند نفر|چقدر ظرفیت", q):
        return None
    limits = re.search(r"(?:حداکثر|حداقل|سقف|کف|کمترین|بیشترین) (?:تعداد |انتخاب |چند )?واحد|چند واحد (?:می ?تونم|می ?توانم)", q)
    if limits and re.search(r"مشروط|ترم آخر|تابستان|استثنا|حذف|جبرانی|معدل|پایان نامه", q):
        return None
    degree = "دکتری" if "دکتری" in q else "ارشد" if "ارشد" in q else "کارشناسی" if "کارشناسی" in q else ""
    if limits and not degree:
        if any(c.metadata.source_kind == "regulation" and
               re.search(r"(?:حداکثر|حداقل).{0,30}\d+ واحد", normalize(c.text)) for c in chunks):
            return Answer(mode="degree_clarification", followup="clarify", message="برای چه مقطعی می‌پرسید؟ کارشناسی، ارشد یا دکتری؟")
        return None
    requirements = [e for intent, e in RULES if matches(q, intent)]
    if limits:
        requirements = [(r"واحد", r"حداقل|حداکثر", r"\d+")]
    if not requirements:
        return None
    if len(requirements) > 1:
        return Answer(followup="clarify", message="چند موضوع در پرسش هست. لطفاً هر درخواست را جداگانه بفرستید.")
    needed = requirements[0]
    if "اعتراض" in needed and re.search(r"مهلت|تا کی|تا چه", q):
        needed += (r"مهلت|بازه",)
    if "حذف اضطراری" in needed and re.search(r"سنوات|چند درس|تأیید|تایید|چند واحد|تاریخ دقیق", q):
        return None
    found = []
    for chunk in chunks:
        if chunk.metadata.source_kind != "regulation":
            continue
        lines = re.split(r"(?<=[.!؟])\s+", chunk.text)
        for i in range(len(lines)):
            for size in (1, 2):
                if i + size > len(lines):
                    continue
                quote = " ".join(lines[i:i+size])
                plain = normalize(quote)
                if not matches(plain, needed) or quote not in chunk.text:
                    continue
                if size == 2 and matches(normalize(lines[i+1]), needed):
                    continue
                if limits and (size != 1 or degree not in plain or
                               any(x in q and x not in plain for x in ("حداقل", "حداکثر"))):
                    continue
                scope = normalize(chunk.metadata.degree + " " + quote)
                if degree and re.search(r"ارشد|دکتری|کارشناسی", scope):
                    if degree not in scope or (degree == "کارشناسی" and "ارشد" in scope):
                        continue
                if "اعتراض" in needed and "همان مهلت" in normalize(chunk.text):
                    quote = chunk.text
                if "درخواست ظرفیت" in needed and "موافقت استاد" in plain:
                    quote = chunk.text
                found.append(Citation(chunk, quote))
                break
    if not found:
        if limits and degree:
            return Answer(message="برای سقف یا کف واحد این مقطع سند کافی پیدا نشد.")
        return None
    if len({c.chunk.source for c in found}) > 1:
        return Answer(followup="clarify", message="چند سند مرتبط پیدا شد. لطفاً مقطع و دورهٔ موردنظر را مشخص کنید.")
    return Answer((min(found, key=lambda c: len(c.quote)),), mode="structured")

