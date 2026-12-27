"""Parse text sources and retain PDF page boundaries."""
import re
import unicodedata

import pymupdf

from faculty_assistant.config import Settings
from faculty_assistant.curriculum_pdf import extract_curriculum_page, syllabus_paragraphs
from faculty_assistant.timetable_pdf import extract_schedule_page

RUNNING_HEADER = re.compile(r"(?m)^کارشناسی ارشد مهندسی کامپیوتر گرایش معمار[یي] سیستم[^\n]{0,30}?/ \d+")


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def page_flags(text: str) -> tuple[str, ...]:
    if not text.strip():
        return ("empty",)
    flags = []
    if re.search(r"\(cid:\d+\)|\ufffd", text):
        flags.append("unmapped")
    labels = unicodedata.normalize("NFKC", text).translate(str.maketrans("يك", "یک"))
    if labels.count("شروع") >= 3 and labels.count("پایان") >= 3 and (
        "شماره درس" in labels or len(re.findall(r"\d+:\d{2}", labels)) >= 8
    ):
        flags.append("schedule_grid")
    letters = [char for char in text if char.isalpha()]
    persian = sum(unicodedata.bidirectional(char) == "AL" for char in letters)
    if persian and persian / len(letters) < 0.25:
        flags.append("low_persian_ratio")
    return tuple(flags)


def generic_pdf(data: bytes, max_pages: int, warnings: list[str] | None, *, curriculum: bool = False):
    labels = {
        "empty": "صفحهٔ بدون متن، احتمال نیاز به OCR",
        "unmapped": "نویسه‌های خراب در استخراج",
        "low_persian_ratio": "نسبت پایین حروف فارسی، نیازمند بازبینی",
    }
    pages = []
    category = ""
    with open_pdf(data, max_pages) as pdf:
        for page in pdf:
            number = page.number + 1
            content = page.get_text()
            flags = page_flags(content)
            if "schedule_grid" in flags:
                try:
                    pages.extend(schedule_rows(page, warnings))
                except ValueError:
                    if warnings is not None:
                        warnings.append(f"صفحهٔ {number} · قالب جدول زمانی شناخته نشد و به بازبینی نیاز دارد.")
                continue
            if flags and warnings is not None:
                warnings.append(f"صفحهٔ {number} · " + " / ".join(labels[flag] for flag in flags))
            if not {"empty", "unmapped"}.intersection(flags):
                if curriculum:
                    content, row_count, category = curriculum_page(page, category)
                    if not row_count and page.find_tables().tables and warnings is not None:
                        warnings.append(f"صفحهٔ {number} · سطر چارت با ستون‌های قابل تشخیص استخراج نشد.")
                pages.append((number, content))
    return pages


def open_pdf(data: bytes, max_pages: int):
    try:
        pdf = pymupdf.open(stream=data, filetype="pdf")
    except (ValueError, RuntimeError) as exc:
        raise ValueError("ساختار فایل PDF خوانده نشد.") from exc
    if pdf.needs_pass or len(pdf) > max_pages:
        pdf.close()
        raise ValueError(f"یک PDF بدون رمز و حداکثر {max_pages} صفحه وارد کنید.")
    return pdf


def curriculum_page(page, category: str):
    """Real page text, with structured course rows and the syllabus topic list."""
    text, rows, category = extract_curriculum_page(page, category)
    text = RUNNING_HEADER.sub("", text)
    syllabus = syllabus_paragraphs(page)
    return "\n\n".join([*syllabus, text]), rows + len(syllabus), category


def recognized_curriculum(data: bytes, max_pages: int, warnings: list[str] | None):
    pages = []
    category = ""
    with open_pdf(data, max_pages) as pdf:
        for page in pdf:
            content, _, category = curriculum_page(page, category)
            if content.strip():
                pages.append((page.number + 1, content))
    if warnings is not None:
        warnings.append("همهٔ صفحه‌های چارت برای استخراج متن بررسی شدند. دامنهٔ اعتبار چارت هنوز تأیید نشده است.")
    return pages


def schedule_rows(page, warnings):
    rows, issues = extract_schedule_page(page)
    if not rows:
        raise ValueError("سطر قابل نمایه‌سازی پیدا نشد.")
    if warnings is not None:
        warnings.extend(f"صفحهٔ {page.number + 1} · {issue}" for issue in issues)
    return [(page.number + 1, sentence) for _, _, _, sentence, _ in rows]


def timetable(data: bytes, settings: Settings, warnings: list[str] | None):
    extracted = []
    with open_pdf(data, settings.max_pdf_pages) as pdf:
        for page in pdf:
            extracted.extend(schedule_rows(page, warnings))
    if not extracted:
        raise ValueError("جدول شناخته شد اما سطر قابل نمایه‌سازی پیدا نشد.")
    if sum(len(text) for _, text in extracted) > settings.max_document_chars:
        raise ValueError("حجم متن استخراج‌شده بیشتر از حد مجاز است.")
    if warnings is not None:
        warnings.insert(0, "سطرهای جدول از نسخهٔ مشخصِ آینه‌شده استخراج شدند و تأیید انسانی همچنان لازم است.")
    return extracted
