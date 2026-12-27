"""Parse text sources and retain PDF page boundaries."""
import re
import unicodedata
from hashlib import sha256
from pathlib import Path

import pymupdf

from .config import Settings, load_settings
from .curriculum_pdf import extract_curriculum_page, syllabus_paragraphs
from .timetable_pdf import SNAPSHOTS, extract_schedule_page

RUNNING_HEADER = re.compile(r"(?m)^کارشناسی ارشد مهندسی کامپیوتر گرایش معمار[یي] سیستم[^\n]{0,30}?/ \d+")
CURRICULUM_SNAPSHOT = "a149dd98d002923a8a5a5c2d3869acf9947212f4def11a320e2cb5def5911c69"
DEVELOPMENT_PAGES = (3, 11, 12)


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


def parse(filename: str, data: bytes, settings: Settings | None = None,
          *, warnings: list[str] | None = None, source_kind: str = "") -> list[tuple[int | None, str]]:
    settings = settings or load_settings()
    if len(data) > settings.max_file_mib * 1024 * 1024:
        raise ValueError(f"حداکثر حجم فایل {settings.max_file_mib} مگابایت است.")
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        digest = sha256(data).hexdigest()
        try:
            if digest in SNAPSHOTS:
                return timetable(data, settings, warnings)
            if digest == CURRICULUM_SNAPSHOT:
                pages = development_curriculum(data, settings.max_pdf_pages, warnings)
            else:
                pages = generic_pdf(data, settings.max_pdf_pages, warnings, curriculum=source_kind == "curriculum")
        except RuntimeError as exc:
            raise ValueError("خواندن صفحه‌های PDF کامل نشد.") from exc
    elif suffix in {".txt", ".md", ".markdown"}:
        try:
            pages = [(None, data.decode("utf-8-sig"))]
        except UnicodeDecodeError as exc:
            raise ValueError("فایل متنی باید با UTF-8 ذخیره شده باشد.") from exc
    else:
        raise ValueError("فرمت‌های مجاز PDF، TXT و Markdown هستند.")

    if sum(len(text) for _, text in pages) > settings.max_document_chars:
        raise ValueError("حجم متن استخراج‌شده بیشتر از حد مجاز است.")
    result = []
    step = settings.chunk_words - settings.chunk_overlap_words
    for page, text in pages:
        paragraphs = [clean(p) for p in re.split(r"\r?\n[ \t]*\r?\n", text)]
        for paragraph in filter(None, paragraphs):
            words = paragraph.split()
            for start in range(0, len(words), step):
                result.append((page, " ".join(words[start:start + settings.chunk_words])))
                if start + settings.chunk_words >= len(words):
                    break
    if not result:
        raise ValueError("متن قابل نمایه‌سازی پیدا نشد. صفحهٔ اسکن‌شده یا جدول زمانی به بازبینی نیاز دارد.")
    return result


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


def development_curriculum(data: bytes, max_pages: int, warnings: list[str] | None):
    pages = []
    category = ""
    with open_pdf(data, max_pages) as pdf:
        for number in DEVELOPMENT_PAGES:
            content, _, category = curriculum_page(pdf[number - 1], category)
            if content.strip():
                pages.append((number, content))
    if warnings is not None:
        warnings.append("متن واقعی صفحات توسعهٔ ۳، ۱۱ و ۱۲ استخراج شد. دامنهٔ اعتبار چارت هنوز تأیید نشده است.")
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
