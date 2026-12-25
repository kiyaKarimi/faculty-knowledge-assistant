"""Parse text sources and retain PDF page boundaries."""
import io
import re
import unicodedata
from pathlib import Path

from pypdf import PdfReader

MAX_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 100
MAX_CHARS = 500_000


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def parse(filename: str, data: bytes) -> list[tuple[int | None, str]]:
    if len(data) > MAX_BYTES:
        raise ValueError("حداکثر حجم فایل ۱۰ مگابایت است.")
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        try:
            pdf = PdfReader(io.BytesIO(data))
            if pdf.is_encrypted or len(pdf.pages) > MAX_PDF_PAGES:
                raise ValueError("PDF باید بدون رمز و حداکثر ۱۰۰ صفحه باشد.")
            pages = [(number, page.extract_text() or "")
                     for number, page in enumerate(pdf.pages, start=1)]
        except Exception as exc:
            # PDF libraries may raise multiple parser-specific exceptions.
            raise ValueError("PDF خوانده نشد. یک PDF متنی، بدون رمز و حداکثر ۱۰۰ صفحه وارد کنید.") from exc
    elif suffix in {".txt", ".md", ".markdown"}:
        try:
            pages = [(None, data.decode("utf-8-sig"))]
        except UnicodeDecodeError as exc:
            raise ValueError("فایل متنی باید با UTF-8 ذخیره شده باشد.") from exc
    else:
        raise ValueError("فرمت‌های مجاز PDF، TXT و Markdown هستند.")

    if sum(len(text) for _, text in pages) > MAX_CHARS:
        raise ValueError("حجم متن استخراج‌شده بیشتر از حد مجاز است.")
    result = []
    for page, text in pages:
        paragraphs = [clean(p) for p in re.split(r"\r?\n[ \t]*\r?\n", text)]
        for paragraph in filter(None, paragraphs):
            words = paragraph.split()
            for start in range(0, len(words), 155):
                result.append((page, " ".join(words[start:start + 180])))
                if start + 180 >= len(words):
                    break
    if not result:
        raise ValueError("متن قابل استخراج پیدا نشد. PDF اسکن‌شده ابتدا به OCR نیاز دارد.")
    return result
