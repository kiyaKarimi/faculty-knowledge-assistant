"""Select verified fields from the indexed, row-preserving schedule excerpts."""
from dataclasses import dataclass
import re

from .scope import SEMESTER, SEMESTER_NUMBER, YEAR, contains, normalize
from .storage import Chunk

INSTRUCTOR = re.compile(r"استاد|مدرس|تدریس|(?:درس|ارائه) ?(?:رو |را )?می ?(?:ده|دهد|دن|دهند|کنه|کند)")
TIME = re.compile(r"ساعت|زمان|برگزار|اتاق|کدوم کلاس|کدام کلاس|چه روز")
EXAM = re.compile(r"\b(?:امتحان(?:ش)?|آزمون|پایان ?ترم|میان ?ترم)\b")
MIDTERM = re.compile(r"\bمیان ?ترم\b")
TIMETABLE_FIELD = re.compile(r"\b(?:کلاس(?:ش|م|ی)?(?!\s*(?:ها|بندی)\b)|اتاق(?:ش|م)?|ساعت|برگزار(?:ی)?)\b")
WEEKDAYS = ("شنبه", "یکشنبه", "دوشنبه", "سه شنبه", "چهارشنبه", "پنجشنبه", "جمعه")
WEEKDAY = re.compile(r"\b(?:یک ?شنبه|دو ?شنبه|سه ?شنبه|چهار ?شنبه|پنج ?شنبه|شنبه|جمعه)\b")
CLASS_LINE = re.compile(rf"^کلاس درس (.+?)\s+{WEEKDAY.pattern}\s+ساعت\s+\d")
INSTRUCTOR_LINE = re.compile(r"^مدرس درس (.+?)[،,]\s*دکتر\s+\S")
ROOM_EVIDENCE = re.compile(r"\b(?:اتاق\s+\S+|کلاس\s+\d+)")
CODE_REQUEST = re.compile(r"\bکد(?:ش|شو| درس)?\b|(?:کدام|کدوم|چه) درس")
PRIVATE = re.compile(r"ایمیل|پست الکترونیکی|شماره تماس|شماره (?:موبایل|تلفن)|موبایل شخصی|نشانی خصوصی")
PREREQUISITE = re.compile(r"پیش ?نیاز|هم ?نیاز")
UNSUPPORTED = re.compile(r"آیین نامه|منبع رسمی|رفرنس|تکلیف|سرفصل")
TECHNICAL_PART = re.compile(r"\s+و\s+(?=(?:مدل\s+)?(?:[a-z][a-z0-9-]*|در\s+[a-z]|وزن|فرمول|برای یادگیری)\b)")
ROW_TITLE = re.compile(r"مدرس (.+?) دکتر|جدول درس ([^،,]+)")
STRUCTURED_ROW = re.compile(r"^درس (.+?) با کد درس (\d{7,9}) و گروه (\d+|در سند مشخص نشده)(?:؛|\.$)")
SENTENCES = re.compile(r"(?<=[.!؟])\s+")
GROUP_NUMBERS = {word: number for number, word in enumerate(
    ("یک", "دو", "سه", "چهار", "پنج", "شش", "هفت", "هشت", "نه"), 1
)}
GROUP_VALUE = r"\d{1,2}|" + "|".join(GROUP_NUMBERS)
SECTIONS = re.compile(rf"\bگروه(?:ه| های?)?\s+((?:{GROUP_VALUE})\b(?:\s*(?:،|,|و|یا)\s*(?:گروه\s+)?(?:{GROUP_VALUE})\b)*)")
ALL_SECTIONS = re.compile(r"\b(?:(?:همه(?: ی)?|تمام(?:ی)?) گروه ها|هر (?:دو|سه|چهار|چند) گروه)\b")
TITLE_LETTERS = str.maketrans("آأإٱئ", "اااای")
# Words that may sit next to a course title without turning it into another course.
BEFORE_TITLE = set("""درس درسه دروس استاد استادی مدرس کلاس امتحان ازمون ساعت زمان تاریخ اتاق واحد واحدهای نیاز پیشنیاز همنیاز
سرفصل سرفصلهای ها های مباحث محتوای منابع گروه برای از در و یا که ی مال روز ارایه ارائه تدریس ظرفیت برنامه درباره مورد
درسی مرجع رفرنس کتاب جزوه حل تمرین تکلیف تکالیف دستیار آموزشی آنلاین لینک قبولی نمره نمرات میانگین ثبت نامی دانشجویان
یعنی همان همین این آن اون سلام ببخشید لطفاً بگو لطفا بفرمایید بدونم چارت کد است هست ایا تعداد مشخصات استادش کی چه کسی کیه کیست""".split())
BEFORE_TITLE.update(GROUP_NUMBERS)
AFTER_TITLE = set("""رو را ی که کی کیه کیست کیا کیان چی چیه چیست چیا چه کدام کدوم کجا کجاست کجاس در و یا با از تا است هست هستند
گروه استاد استادش مدرس امتحان کلاس ساعت زمان تاریخ اتاق اتاقش اتاقم واحد چند چنده پیش پیشنیاز هم همنیاز نیمسال ترم طبق می برگزار
درس تدریس ارائه ارایه روز روزهای هفته سرفصل مباحث چارت برنامه ظرفیت داره دارد دارند یا گرایش چطور چگونه مال برای
دانشگاه دانشکده مقطع ارشد دکتری رشته این آن همین همون میخوام میخواهم میخواستم لطفاً قبل بعد همزمان همزمانن همزمانه زودتر زودتره دیرتر دیرتره تداخل دارن کدومه کدامه باهم اول روزایی روزاییه ساعتا ساعتی تاریخش استادیه امسال فعلی جدید الان ازمون امتحانش کلاسش کلاسم استادمون استادشون چیکار بگو لطفا شامل میده میدهد مهر بهمن گروهه کتبی کتبیه شفاهی حضوری چیاست""".split())
# Closed-class words that never start or end a course title, so either side of a title may hold them.
FUNCTION_WORDS = set("""هر به تو توی داخل توسط ترتیب باید برم بره بریم برن میشه میشود میشن شود شه بود باشد باشه هستن هستش نیز فقط
دقیقا حدودا یعنی مربوط متعلق راجع درمورد دنبال واسه برا بابت خود پس اگر اگه اما ولی ممنون مرسی تشکیل دکتر میخواستم میخوام
هستم هستیم نه غیر رو بردارم برداریم بنویسید بنویس بگید بگین میرم بچه بچه های محل بریم اسم اسمش پایانی جلسه میتونم میتوانم کنم بدانم پیدا بفرمایید چجوری چجوریه""".split())
for adjacent in (BEFORE_TITLE, AFTER_TITLE):
    adjacent.update(FUNCTION_WORDS)
    adjacent.update(" ".join(WEEKDAYS).split())
    adjacent.update({"یک", "دو", "چهار", "پنج", "پایان", "میان", "ترم", "پایانترم", "میانترم"})
QUESTION_WORDS = set("""کسی کسانی کدامند چنده شماره شمارش تاریخه استادی استادان مدرسان درسه درسی دروس دارند میدن میدهند
میدهد میکند میکنند کنند کند تعداد نام معرفی ممنونم عنوان""".split())
FIELDS = (
    (INSTRUCTOR, "مدرس"),
    (re.compile(r"اتاق|کلاس[^؟.!]*\b(?:کجاست|کجاس|چنده|چند است)|(?:کدام|کدوم) کلاس|چه کلاسی"), "کلاس"),
    (EXAM, "امتحان طبق جدول"),
    (re.compile(r"ساعت|زمان|چه روز|تداخل"), "زمان"),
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
    plain = " ".join(re.sub(r"\([^()]*\)?", " ", title).split())
    if plain and plain != " ".join(title.split()):
        yield from exact_title_spans(plain, query)
    yield from exact_title_spans(title, query)


def exact_title_spans(title: str, query: str):
    title = title.translate(TITLE_LETTERS)
    query = query.translate(TITLE_LETTERS)
    words = title.split()
    optional = {"و": r"(?:و\s*)?", "گرایش": r"(?:(?:در\s*)?گرایش\s*)?"}
    # Readers drop the conjunction or the word «گرایش», and join or split words freely.
    pattern = "".join(
        optional[word] if word in optional and 0 < position < len(words) - 1
        else r"\s*".join(map(re.escape, word)) + r"(?:\s*(?:های|ها))?"
        + ("" if position == len(words) - 1 else r"\s*")
        for position, word in enumerate(words)
    )
    if not pattern:
        return
    for match in re.finditer(rf"(?<!\w){pattern}(?:\s?ه(?=[\s؟?.!]*$))?(?!\w)", query):
        before = re.findall(r"[^\W\d_]+", query[:match.start()])
        after = re.match(r"[^\w]*([^\W\d_]+)", query[match.end():])
        if before and before[-1] not in BEFORE_TITLE:
            continue
        if after and after[1] not in AFTER_TITLE:
            continue
        yield match.span()


def title_matches(title: str, query: str) -> bool:
    return next(title_spans(title, query), None) is not None


def unrecognised_subject(query: str, chunks: list[Chunk], cited: str = "") -> bool:
    """Whether a clause joined by «و» still names something after known titles and generic words are removed."""
    # Words the cited passage already contains are recognised, even inside a name joined by «و».
    known = BEFORE_TITLE | AFTER_TITLE | QUESTION_WORDS | set(re.findall(r"[^\W\d_]+", cited))
    rest = without_titles(query, chunks)
    for clause in re.split(r"\s+و\s+", f" {rest} "):
        words = [word for word in re.findall(r"[^\W\d_]+", clause) if len(word) > 2 and word not in known]
        if len(words) >= 2 and " و " in f" {rest} ":
            return True
    return False


def without_titles(query: str, chunks: list[Chunk]) -> str:
    """Remove course names so that a word inside a name is not read as the request."""
    titles = {match[1] for chunk in chunks for match, _ in structured_rows(chunk)}
    text = query
    for title in sorted(titles, key=len, reverse=True):
        for start, end in title_spans(title, text):  # folding letters keeps positions
            text = text[:start] + " " * (end - start) + text[end:]
    return text


def structured_rows(chunk: Chunk):
    for line in SENTENCES.split(chunk.text):
        if match := STRUCTURED_ROW.match(normalize(line)):
            yield match, line


def weekdays(text: str) -> set[str]:
    return {match[0].replace(" ", "") for match in WEEKDAY.finditer(text)}


def matching_meetings(text: str, days: set[str]) -> tuple[str, set[str]]:
    meetings = []
    covered = set()
    for cell in re.split(r"\s*[،,]\s*", text):
        matching = weekdays(normalize(cell)) & days
        if matching:
            meetings.append(cell)
            covered.update(matching)
    return "، ".join(meetings), covered


def evidence_for_structured_schedule(question: str, chunks: list[Chunk],
                                     *, selected_section: int | None = None) -> ScheduleMatch | None:
    """Keep row provenance and require explicit cell values for requested fields."""
    query = normalize(question)
    if UNSUPPORTED.search(query):
        return None
    intent = without_titles(query, chunks)
    requested = {label for pattern, label in FIELDS if pattern.search(intent)}
    if not requested and TIMETABLE_FIELD.search(intent) and not weekdays(intent):
        requested = {"کلاس", "زمان"}
    days = weekdays(intent.split("؟", 1)[0]) if not EXAM.search(intent) else set()
    if days and not requested and TIMETABLE_FIELD.search(intent):
        requested.add("زمان")
    if "زمان" in requested and not re.search(r"اتاق|کجاست|کجاس|(?:شماره|کدام|کدوم|چه) کلاس", intent) \
            and re.search(r"ساعت|زمان|چه روز", intent):
        requested.discard("کلاس")
    if "امتحان طبق جدول" in requested and not re.search(r"زمان کلاس|ساعت کلاس|روز کلاس", intent):
        requested.discard("زمان")
    asks_code = not requested and bool(CODE_REQUEST.search(intent))
    if not requested and not asks_code:
        return None
    sections = {int(group) if group.isdecimal() else GROUP_NUMBERS[group]
                for match in SECTIONS.finditer(query) for group in re.findall(rf"\b(?:{GROUP_VALUE})\b", match[1])}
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
            if asks_code:
                if code not in course_codes:
                    course_codes.add(code)
                    results.append((chunk, line, line.split("؛", 1)[0].rstrip(".") + "."))
                continue
            if sections and (not group.isdigit() or int(group) not in sections):
                continue
            fields = normalize(line).split("؛ ")[1:]
            available = {label: part.removeprefix(label + " ") for label in sorted(requested) for part in fields
                         if part.startswith(label + " ")}
            if MIDTERM.search(query) and not MIDTERM.search(available.get("امتحان طبق جدول", "")):
                available.pop("امتحان طبق جدول", None)
            selected_meetings = ""
            if days and requested & {"کلاس", "زمان"}:
                original_time = next((part.removeprefix("زمان ") for part in line.removesuffix(".").split("؛ ")
                                      if part.startswith("زمان ")), "")
                selected_meetings, covered = matching_meetings(original_time, days)
                missing |= covered != days
                if not covered:
                    available.pop("زمان", None)
                    available.pop("کلاس", None)
                elif "زمان" in available:
                    available["زمان"] = normalize(selected_meetings)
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
                    section_values.setdefault((code, title, label), {}).setdefault(group, set()).add(value)
            key = (context[:4], *available.items())
            if key not in seen:
                seen.add(key)
                heading, *original_fields = line.removesuffix(".").split("؛ ")
                relevant = [part for part in original_fields
                            if any(normalize(part).startswith(label + " ") for label in available.keys() | {"گرایش"})]
                if selected_meetings and "زمان" in available:
                    relevant = [f"زمان {selected_meetings}" if normalize(part).startswith("زمان ") else part
                                for part in relevant]
                results.append((chunk, line, "؛ ".join([heading, *relevant]) + "."))
    if not matched_course:
        return None
    # An upload without institution or term must not silently contradict the dated timetable.
    unscoped_conflict = False
    merged = {}
    for (context, label), values in offering_values.items():
        merged.setdefault((context[2], context[3], label), []).append((all(context[:2]), values))
    for entries in merged.values():
        trusted = set().union(*(values for scoped, values in entries if scoped))
        if trusted and any(not scoped and not values <= trusted for scoped, values in entries):
            unscoped_conflict = True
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
                         conflict=unscoped_conflict or any(len(values) > 1 for values in offering_values.values()),
                         clarify_terms=tuple(period_labels[period] for period in sorted(terms)))


@dataclass(frozen=True)
class LegacyScheduleMatch:
    rows: list[tuple[Chunk, str]]
    technical: str | None
    missing: tuple[str, ...]


def evidence_for_schedule(question: str, chunks: list[Chunk]) -> LegacyScheduleMatch | None:
    query = normalize(question)
    asks_instructor = bool(INSTRUCTOR.search(query))
    asks_time = bool(TIME.search(query) or TIMETABLE_FIELD.search(query))
    asks_room = bool(re.search(r"اتاق|کدام کلاس|کدوم کلاس|کجاست|کجاس", query))
    asks_clock = asks_time and (not asks_room or bool(re.search(r"ساعت|زمان|چه روز", query)))
    days = weekdays(query.split("؟", 1)[0]) if asks_time else set()
    if EXAM.search(query) or not (asks_instructor or asks_time or PRIVATE.search(query)):
        return None

    found = []
    covered = set()
    for chunk in chunks:
        for line in re.split(r"(?<=[.!؟؛])\s+", chunk.text):
            plain = normalize(line)
            if asks_instructor and (teacher := INSTRUCTOR_LINE.match(plain)) and title_matches(teacher[1], query):
                found.append((chunk, line))
                covered.add("مدرس")
                continue
            if days and not weekdays(plain) & days:
                continue
            if asks_time and (class_line := CLASS_LINE.match(plain)) and title_matches(class_line[1], query):
                found.append((chunk, line))
                covered.add("زمان")
                if ROOM_EVIDENCE.search(plain):
                    covered.add("اتاق")
                continue
            if chunk.metadata.source_kind != "schedule":
                continue
            title = ROW_TITLE.search(plain)
            if title and title_matches(title[1] or title[2], query):
                fields = set()
                if asks_instructor and title[1]:
                    fields.add("مدرس")
                if asks_time and re.search(r"\d{1,2}:\d{2}", plain):
                    fields.add("زمان")
                if asks_room and ROOM_EVIDENCE.search(plain):
                    fields.add("اتاق")
                if fields:
                    covered.update(fields)
                    found.append((chunk, line))
            elif asks_time and "بهستان" in query and "بهستان" in plain and found and found[-1][0].id == chunk.id:
                found.append((chunk, line))

    if not found:
        return None
    _, *extra = TECHNICAL_PART.split(query, maxsplit=1)
    requested = [label for sought, label in ((asks_instructor, "مدرس"), (asks_clock, "زمان"), (asks_room, "اتاق"))
                 if sought]
    return LegacyScheduleMatch(found, "" if PRIVATE.search(query) else extra[0] if extra else None,
                               tuple(label for label in requested if label not in covered))
