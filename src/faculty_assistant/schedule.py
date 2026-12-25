"""Select verified fields from the indexed, row-preserving schedule excerpts."""
import re

from .scope import contains, normalize
from .storage import Chunk

INSTRUCTOR = re.compile(r"استاد|مدرس|درس می د(?:ه|هد)|تدریس")
TIME = re.compile(r"ساعت|زمان|برگزار|اتاق|کدوم کلاس|کدام کلاس|چه روز")
PRIVATE = re.compile(r"ایمیل|پست الکترونیکی|شماره تماس|نشانی خصوصی")
UNSUPPORTED = re.compile(r"پیش نیاز|هم نیاز|آیین نامه|منبع رسمی|رفرنس|تکلیف|سرفصل")
TECHNICAL_PART = re.compile(r"\s+و\s+(?=(?:مدل\s+)?(?:[a-z][a-z0-9-]*|در\s+[a-z]|وزن|برای یادگیری)\b)")
ROW_TITLE = re.compile(r"مدرس (.+?) دکتر|جدول درس ([^،,]+)")


def evidence_for_schedule(question: str, chunks: list[Chunk]) -> tuple[list[tuple[Chunk, str]], str | None] | None:
    query = normalize(question)
    asks_instructor = bool(INSTRUCTOR.search(query))
    asks_time = bool(TIME.search(query))
    unsupported = bool(UNSUPPORTED.search(query))
    if not (asks_instructor or asks_time or unsupported or PRIVATE.search(query)):
        return None
    if unsupported:
        return [], None

    found = []
    for chunk in chunks:
        if chunk.metadata.source_kind != "schedule":
            continue
        for line in re.split(r"(?<=[.!؟؛])\s+", chunk.text):
            plain = normalize(line)
            title = ROW_TITLE.search(plain)
            if title and contains(title[1] or title[2], query):
                if (asks_instructor and title[1]) or (asks_time and re.search(r"\d{1,2}:\d{2}", plain)):
                    found.append((chunk, line))
            elif asks_time and "بهستان" in query and "بهستان" in plain and found and found[-1][0].id == chunk.id:
                found.append((chunk, line))

    if not found:
        return None
    _, *extra = TECHNICAL_PART.split(query, maxsplit=1)
    if PRIVATE.search(query):
        return found, ""
    return found, extra[0] if extra else None
