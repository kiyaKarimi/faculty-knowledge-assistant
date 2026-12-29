"""Render small, escaped HTML fragments and select applicable demonstration questions."""
from base64 import b64encode
from functools import lru_cache
from html import escape

from faculty_assistant.config import ROOT
from faculty_assistant.scope import normalize

PERSIAN_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
DEMO_TRIALS = (
    (("درس‌ها و استادان",), "مدرس پردازش زبان طبیعی چه کسی است؟", "دکتر سارا پارسا"),
    (("آیین‌نامهٔ آموزشی",), "مهلت حذف اضطراری چه زمانی است؟", "تا پایان هفته دوازدهم"),
    (("درس‌ها و استادان", "برنامهٔ کلاس‌ها"),
     "مدرس یادگیری عمیق و زمان برگزاری کلاس یادگیری عمیق چیست؟", "دکتر نیلوفر فرهمند، سه‌شنبه ساعت ۱۰"),
)
TEHRAN_TRIALS = (
    (("ut-4051-stage-p01",), "استاد درس مکانیک کوانتومی کیست؟", "دکتر عبدالاحد"),
    (("ut-education-policy-p02",), "مهلت حذف اضطراری چیست؟", "تا یک هفته پیش از شروع امتحانات"),
    (("ut-4051-stage-p05",), "اتاق درس پردازش زبان طبیعی کجاست؟", "اتاق ۲۱۹"),
)


def persian(value) -> str:
    return str(value).translate(PERSIAN_DIGITS)


def brand() -> str:
    return (
        '<header class="fa-brand" dir="rtl">'
        '<span class="fa-emblem" aria-hidden="true"></span>'
        '<p>دستیار دانش<br>دانشکده</p></header>'
    )


def page_title(title: str, description: str) -> str:
    return (
        '<header class="fa-page-title" dir="rtl">'
        f'<h1>{escape(title)}</h1><p>{escape(description)}</p></header>'
    )


@lru_cache(maxsize=1)
def engraving() -> str:
    asset = b64encode((ROOT / "ui" / "static" / "faculty-engraving.webp").read_bytes()).decode("ascii")
    return (f'<figure class="fa-engraving"><img src="data:image/webp;base64,{asset}" '
            'alt="" role="presentation"></figure>')


def trials_for(documents):
    active = {doc.source: doc.version for doc in documents}
    candidates = (*TEHRAN_TRIALS, *DEMO_TRIALS)
    return tuple((question, reference) for sources, question, reference in candidates
                 if all(active.get(source) == 1 for source in sources))


def highlighted_quote(citation) -> str:
    """Keep the original quotation and emphasize the requested fields where possible."""
    display = normalize(citation.display or "").removesuffix(".")
    values = {part for part in display.split("؛ ")[1:] if not part.startswith("گرایش ")}
    original = citation.quote.split("؛ ")
    matched = [normalize(part).removesuffix(".") in values for part in original]
    if not any(matched):
        return f"<mark>{escape(citation.quote)}</mark>"
    return "؛ ".join(f"<mark>{escape(part)}</mark>" if match else escape(part)
                     for part, match in zip(original, matched, strict=True))


@lru_cache(maxsize=1)
def theme() -> str:
    assets = ROOT / "ui" / "static"
    css = (assets / "faculty.css").read_text(encoding="utf-8")
    for font in (
        "Estedad-arabic.woff2", "Estedad-latin.woff2",
        "NotoNaskhArabic-arabic.woff2", "NotoNaskhArabic-latin.woff2",
    ):
        data = b64encode((assets / font).read_bytes()).decode("ascii")
        css = css.replace(f"./app/static/{font}", f"data:font/woff2;base64,{data}")
    return f"<style>{css}</style>"
