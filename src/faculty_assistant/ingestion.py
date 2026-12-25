"""Parse text sources and retain PDF page boundaries."""
import re
import unicodedata
from pathlib import Path

import pymupdf

from .config import Settings, load_settings


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def pdf_pages(data: bytes, max_pages: int) -> list[tuple[int, str]]:
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        if pdf.needs_pass or len(pdf) > max_pages:
            raise ValueError("PDF outside page limit or password-protected.")
        return [(index, page.get_text()) for index, page in enumerate(pdf, start=1)]


def page_flags(text: str) -> tuple[str, ...]:
    if not text.strip():
        return ("empty",)
    flags = []
    if re.search(r"\(cid:\d+\)|\ufffd", text):
        flags.append("unmapped")
    labels = unicodedata.normalize("NFKC", text).translate(str.maketrans("يك", "یک"))
    if labels.count("شروع") >= 3 and labels.count("پایان") >= 3 and len(re.findall(r"\d+:\d{2}", labels)) >= 8:
        flags.append("schedule_grid")
    letters = [char for char in text if char.isalpha()]
    persian = sum(unicodedata.bidirectional(char) == "AL" for char in letters)
    if persian and persian / len(letters) < 0.25:
        flags.append("low_persian_ratio")
    return tuple(flags)


def parse(filename: str, data: bytes, settings: Settings | None = None,
          *, warnings: list[str] | None = None) -> list[tuple[int | None, str]]:
    settings = settings or load_settings()
    if len(data) > settings.max_file_mib * 1024 * 1024:
        raise ValueError(f"حداکثر حجم فایل {settings.max_file_mib} مگابایت است.")
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        try:
            extracted = pdf_pages(data, settings.max_pdf_pages)
        except Exception as exc:
            # PDF libraries may raise multiple parser-specific exceptions.
            raise ValueError(f"PDF خوانده نشد. یک PDF متنی، بدون رمز و حداکثر {settings.max_pdf_pages} صفحه وارد کنید.") from exc
        pages = []
        for number, content in extracted:
            flags = page_flags(content)
            if flags and warnings is not None:
                labels = {
                    "empty": "صفحهٔ بدون متن، احتمال نیاز به OCR",
                    "unmapped": "نویسه‌های خراب در استخراج",
                    "low_persian_ratio": "نسبت پایین حروف فارسی، نیازمند بازبینی",
                    "schedule_grid": "جدول زمانی، ورود خودکار غیرفعال است و نیاز به بازبینی سطرها دارد",
                }
                warnings.append(f"صفحهٔ {number} · " + " / ".join(labels[flag] for flag in flags))
            if not {"empty", "unmapped", "schedule_grid"}.intersection(flags):
                pages.append((number, content))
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
