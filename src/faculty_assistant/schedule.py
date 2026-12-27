"""Select verified fields from the indexed, row-preserving schedule excerpts."""
from dataclasses import dataclass
import re

from .scope import SEMESTER, SEMESTER_NUMBER, YEAR, contains, normalize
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
SECTIONS = re.compile(r"\bگروه(?: های?)?\s+(\d{1,2}\b(?:\s*(?:،|,|و|یا)\s*(?:گروه\s+)?\d{1,2}\b)*)")
ALL_SECTIONS = re.compile(r"\b(?:(?:همه(?: ی)?|تمام(?:ی)?) گروه ها|هر (?:دو|سه|چهار|چند) گروه)\b")
TITLE_LETTERS = str.maketrans("آأإٱ", "اااا")
FIELDS = (
    (INSTRUCTOR, "مدرس"),
    (re.compile(r"اتاق|کلاس[^؟.!]*\b(?:کجاست|کجاس|چنده|چند است)|(?:کدام|کدوم) کلاس"), "کلاس"),
    (re.compile(r"امتحان|آزمون"), "امتحان طبق جدول"),
    (re.compile(r"ساعت|زمان|چه روز"), "زمان"),
    (re.compile(r"واحد"), "واحد"),
    (PREREQUISITE, "یادداشت ستون پیش نیاز و هم نیاز"),
)


@dataclass(frozen=True)
class ScheduleMatch:
    rows: tuple[tuple[Chunk, str, str], ...]
    missing: bool
    clarify_groups: tuple[str, ...] = ()
    conflict: bool = False
    clarify_terms: tuple[str, ...] = ()


def title_spans(title: str, query: str):
    title = title.translate(TITLE_LETTERS)
    pattern = r"\s*".join(map(re.escape, "".join(title.split())))
    if pattern:
        yield from (match.span() for match in re.finditer(rf"(?<!\w){pattern}(?!\w)", query.translate(TITLE_LETTERS)))


def title_matches(title: str, query: str) -> bool:
    return contains(title, query) or next(title_spans(title, query), None) is not None


def structured_rows(chunk: Chunk):
    for line in SENTENCES.split(chunk.text):
        if match := STRUCTURED_ROW.match(normalize(line)):
            yield match, line


def evidence_for_structured_schedule(question: str, chunks: list[Chunk],
                                     *, selected_section: int | None = None) -> ScheduleMatch | None:
    """Keep row provenance and require explicit cell values for requested fields."""
    query = normalize(question)
    if UNSUPPORTED.search(query):
        return None
    requested = {label for pattern, label in FIELDS if pattern.search(query)}
    if "امتحان طبق جدول" in requested and not re.search(r"زمان کلاس|ساعت کلاس|روز کلاس", query):
        requested.discard("زمان")
    if not requested:
        return None
    sections = {int(group) for match in SECTIONS.finditer(query) for group in re.findall(r"\d+", match[1])}
    if selected_section is not None:
        sections = {selected_section}
    results = []
    seen = set()
    matched_course = False
    missing = False
    course_codes = set()
    observed_sections = set()
    section_values = {}
    offering_values = {}
    period_values = {}
    period_labels = {}
    for chunk in chunks:
        for match, line in structured_rows(chunk):
            title, code, group = match.groups()
            if group.isdigit():
                group = f"{int(group):02d}"
            if not (contains(code, query) or (title != "عنوان نامشخص" and title_matches(title, query))):
                continue
            matched_course = True
            if sections and (not group.isdigit() or int(group) not in sections):
                continue
            fields = normalize(line).split("؛ ")[1:]
            available = {label: part.removeprefix(label + " ") for label in sorted(requested) for part in fields
                         if part.startswith(label + " ")}
            missing |= available.keys() != requested
            if not available:
                continue
            course_codes.add(code)
            track = next((part.removeprefix("گرایش ") for part in fields if part.startswith("گرایش ")), "")
            context = (normalize(chunk.metadata.institution), normalize(chunk.metadata.term), code, group, track)
            term = SEMESTER.search(context[1])
            year = YEAR.search(context[1])
            period = (year[0], SEMESTER_NUMBER.get(term[1], term[1])) if term and year else None
            if period:
                period_labels.setdefault(period, chunk.metadata.term)
            for label, value in available.items():
                offering_values.setdefault((context, label), set()).add(value)
                if period:
                    period_values.setdefault((context[0], code, label), {}).setdefault(period, set()).add(value)
                if group.isdigit():
                    observed_sections.add(int(group))
                    section_values.setdefault((code, label), {}).setdefault(group, set()).add(value)
            key = (context[:4], *available.items())
            if key not in seen:
                seen.add(key)
                heading, *original_fields = line.removesuffix(".").split("؛ ")
                relevant = [part for part in original_fields
                            if any(normalize(part).startswith(label + " ") for label in requested | {"گرایش"})]
                results.append((chunk, line, "؛ ".join([heading, *relevant]) + "."))
    if not matched_course:
        return None
    terms = {period for values in period_values.values()
             if len(values) > 1 and len({frozenset(group) for group in values.values()}) > 1
             for period in values}
    clarify = set()
    if not sections and len(course_codes) == 1 and not ALL_SECTIONS.search(query):
        for by_section in section_values.values():
            if len(by_section) > 1 and len({frozenset(values) for values in by_section.values()}) > 1:
                clarify.update(by_section)
    return ScheduleMatch(tuple(results), missing or bool(sections - observed_sections) or bool(PRIVATE.search(query)),
                         clarify_groups=tuple(sorted(clarify, key=int)),
                         conflict=any(len(values) > 1 for values in offering_values.values()),
                         clarify_terms=tuple(period_labels[period] for period in sorted(terms)))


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
            if title and title_matches(title[1] or title[2], query):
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
