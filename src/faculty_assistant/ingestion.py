"""Parse text sources and retain PDF page boundaries."""
import io
import re
import unicodedata
from pathlib import Path

from pypdf import PdfReader

from .config import Settings, load_settings


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def parse(filename: str, data: bytes, settings: Settings | None = None) -> list[tuple[int | None, str]]:
    settings = settings or load_settings()
    if len(data) > settings.max_file_mib * 1024 * 1024:
        raise ValueError(f"حداکثر حجم فایل {settings.max_file_mib} مگابایت است.")
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        try:
            pdf = PdfReader(io.BytesIO(data))
            if pdf.is_encrypted or len(pdf.pages) > settings.max_pdf_pages:
                raise ValueError("PDF خارج از محدودیت صفحه یا رمزدار است.")
            pages = [(number, page.extract_text() or "")
                     for number, page in enumerate(pdf.pages, start=1)]
        except Exception as exc:
            # PDF libraries may raise multiple parser-specific exceptions.
            raise ValueError(f"PDF خوانده نشد. یک PDF متنی، بدون رمز و حداکثر {settings.max_pdf_pages} صفحه وارد کنید.") from exc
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
        raise ValueError("متن قابل استخراج پیدا نشد. PDF اسکن‌شده ابتدا به OCR نیاز دارد.")
    return result
