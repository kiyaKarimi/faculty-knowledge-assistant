"""Select verified fields from the indexed, row-preserving schedule excerpts."""
import re

from .scope import contains, normalize
from .storage import Chunk

INSTRUCTOR = re.compile(r"استاد|مدرس|درس می د(?:ه|هد)|تدریس")
TIME = re.compile(r"ساعت|زمان|برگزار|اتاق|کدوم کلاس|کدام کلاس|چه روز")
PRIVATE = re.compile(r"ایمیل|پست الکترونیکی|شماره تماس|نشانی خصوصی")
PREREQUISITE = re.compile(r"پیش ?نیاز|هم ?نیاز")
UNSUPPORTED = re.compile(r"آیین نامه|منبع رسمی|رفرنس|تکلیف|سرفصل")
TECHNICAL_PART = re.compile(r"\s+و\s+(?=(?:مدل\s+)?(?:[a-z][a-z0-9-]*|در\s+[a-z]|وزن|برای یادگیری)\b)")
ROW_TITLE = re.compile(r"مدرس (.+?) دکتر|جدول درس ([^،,]+)")
STRUCTURED_ROW = re.compile(r"^درس (.+?) با کد درس (\d{7,9}) و گروه (\d+|در سند مشخص نشده)(?:؛|\.$)")
SENTENCES = re.compile(r"(?<=[.!؟])\s+")
SECTION = re.compile(r"\bگروه\s+(\d{1,2})\b")
FIELDS = (
    (INSTRUCTOR, "مدرس"),
    (re.compile(r"اتاق|کلاس[^؟.!]*\b(?:کجاست|کجاس|چنده|چند است)|(?:کدام|کدوم) کلاس"), "کلاس"),
    (re.compile(r"امتحان|آزمون"), "امتحان طبق جدول"),
    (re.compile(r"ساعت|زمان|چه روز"), "زمان"),
    (re.compile(r"واحد"), "واحد"),
    (PREREQUISITE, "یادداشت ستون پیش نیاز و هم نیاز"),
)


def structured_rows(chunk: Chunk):
    for line in SENTENCES.split(chunk.text):
        if match := STRUCTURED_ROW.match(normalize(line)):
            yield match, line


def evidence_for_structured_schedule(question: str, chunks: list[Chunk]) -> tuple[list[tuple[Chunk, str]], bool] | None:
    """Keep row provenance and require explicit cell values for requested fields."""
    query = normalize(question)
    if UNSUPPORTED.search(query):
        return None
    requested = {label for pattern, label in FIELDS if pattern.search(query)}
    if "امتحان طبق جدول" in requested and not re.search(r"زمان کلاس|ساعت کلاس|روز کلاس", query):
        requested.discard("زمان")
    if not requested:
        return None
    section = SECTION.search(query)
    results = []
    seen = set()
    matched_course = False
    missing = False
    for chunk in chunks:
        for match, line in structured_rows(chunk):
            title, code, group = match.groups()
            if not (contains(code, query) or (title != "عنوان نامشخص" and contains(title, query))):
                continue
            matched_course = True
            if section and (not group.isdigit() or int(group) != int(section[1])):
                continue
            fields = normalize(line).split("؛ ")[1:]
            available = {label for label in requested if any(part.startswith(label + " ") for part in fields)}
            missing |= available != requested
            if not available:
                continue
            key = (code, group, *(part for part in fields if any(part.startswith(label + " ") for label in requested)))
            if key not in seen:
                seen.add(key)
                results.append((chunk, line))
    return (results, missing or bool(PRIVATE.search(query))) if matched_course else None


def evidence_for_schedule(question: str, chunks: list[Chunk]) -> tuple[list[tuple[Chunk, str]], str | None] | None:
    query = normalize(question)
    asks_instructor = bool(INSTRUCTOR.search(query))
    asks_time = bool(TIME.search(query))
    if not (asks_instructor or asks_time or PRIVATE.search(query)):
        return None

    found = []
    if not any(chunk.metadata.source_kind == "schedule" for chunk in chunks):
        return None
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
