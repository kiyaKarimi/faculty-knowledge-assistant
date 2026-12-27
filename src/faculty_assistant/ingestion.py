"""Select a document parser and chunk its page-preserving output."""
import re
from hashlib import sha256
from pathlib import Path

from ingestion.documents import (
    clean, curriculum_page, generic_pdf, open_pdf, page_flags, recognized_curriculum, schedule_rows, timetable,
)

from .config import Settings, load_settings
from .timetable_pdf import SNAPSHOTS

CURRICULUM_SNAPSHOT = "a149dd98d002923a8a5a5c2d3869acf9947212f4def11a320e2cb5def5911c69"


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
                pages = recognized_curriculum(data, settings.max_pdf_pages, warnings)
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
