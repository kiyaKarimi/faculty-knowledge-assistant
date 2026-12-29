"""Turn answers and sources into text a student can read at a glance."""
from html import escape
import re

from core.answers import Answer, Citation
from faculty_assistant.storage import Chunk

SOURCE_KINDS = {"schedule": "برنامهٔ کلاس‌ها", "curriculum": "چارت درسی", "regulation": "آیین‌نامه", "learning": "منبع آموزشی"}
COURSE_ROW = re.compile(r"درس (?P<title>.+?) با کد درس (?P<code>\S+) و گروه (?P<group>[^؛]+)")
FOLLOW_UPS = {"مدرس": "استادش کیست؟", "کلاس": "کلاسش کجاست؟", "امتحان": "امتحانش کی است؟"}


def persian(value: object) -> str:
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def facts(citation: Citation) -> tuple[list[str], str]:
    """Split a timetable row into the facts asked for and the course they belong to."""
    text = citation.display or citation.quote
    first, *rest = text.strip().rstrip(".").split("؛ ")
    course = COURSE_ROW.fullmatch(first)
    found = [part for part in rest if not part.startswith("گرایش ")]
    if not course or not found:
        return [], ""
    about = [course["title"], f"کد {course['code']}", f"گروه {course['group']}", *(part for part in rest if part not in found)]
    return found, "، ".join(about)


def answer(result: Answer) -> str:
    """The answer in its own words. Verbatim sentences are left to the source block, which shows them marked."""
    if result.synthesized:
        body = "".join(f'<p class="fa-prose">{escape(line)}</p>' for line in result.synthesized)
        return f'<div class="fa-answer" dir="rtl">{body}</div>'
    blocks = []
    for number, citation in enumerate(result.citations, start=1):
        found, about = facts(citation)
        reference = f" [{persian(number)}]" if len(result.citations) > 1 else ""
        if found:
            lines = "".join(f'<p class="fa-fact">{escape(fact)}</p>' for fact in found)
            blocks.append(f'<div>{lines}<p class="fa-about">{escape(about + reference)}</p></div>')
        elif citation.display and citation.display != citation.quote:
            blocks.append(f'<div><p class="fa-prose">{escape(citation.display + reference)}</p></div>')
    return f'<div class="fa-answer" dir="rtl">{"".join(blocks)}</div>' if blocks else ""


def catalog_rows(result: Answer) -> list[dict[str, str]]:
    """Keep the displayed catalog tied to the exact cited schedule rows."""
    rows = []
    for number, citation in enumerate(result.citations, 1):
        heading, *parts = citation.quote.rstrip(".").split("؛ ")
        course = COURSE_ROW.fullmatch(heading)
        if not course:
            continue
        fields = dict(part.split(" ", 1) for part in parts if " " in part)
        rows.append({"درس": course["title"], "کد": course["code"], "گروه": course["group"],
                     "مدرس": fields.get("مدرس", "—"), "کلاس": fields.get("کلاس", "—"),
                     "زمان": fields.get("زمان", "—"), "منبع": str(number)})
    return rows


def follow_ups(result: Answer) -> list[str]:
    """Questions that continue the same course, leaving out what the answer already says."""
    if result.action != "answer" or len(result.citations) != 1:
        return []
    found, _ = facts(result.citations[0])
    if not found:
        return []
    return [question for word, question in FOLLOW_UPS.items() if not any(fact.startswith(word) for fact in found)]


def source_name(chunk: Chunk) -> str:
    kind = SOURCE_KINDS.get(chunk.metadata.source_kind)
    parts = [kind or chunk.source, chunk.metadata.term.replace("،", "") if kind else ""]
    if chunk.metadata.source_status == "synthetic_practice":
        parts.insert(0, "تمرینی (ساختگی)")
    if chunk.page is not None:
        parts.append(f"صفحهٔ {persian(chunk.page)}")
    parts.append(f"نسخهٔ {persian(chunk.version)}")
    return "، ".join(filter(None, parts))


def marked_passage(citation: Citation) -> str:
    """The cited passage; the words that answer the question are marked."""
    quote = citation.quote
    if not quote or quote not in citation.chunk.text:
        return escape(quote)
    spans = sorted((quote.find(fact), len(fact)) for fact in facts(citation)[0] if fact in quote)
    out, at = [], 0
    for begin, length in spans or [(0, len(quote))]:
        if begin >= at:
            out += [escape(quote[at:begin]), "<mark>", escape(quote[begin:begin + length]), "</mark>"]
            at = begin + length
    return "".join([*out, escape(quote[at:])])


def source(citation: Citation, number: int | None) -> str:
    reference = f"[{persian(number)}] " if number else ""
    return (f'<div class="fa-source" dir="rtl"><p class="fa-from">{escape(reference + source_name(citation.chunk))}</p>'
            f'<blockquote dir="auto">{marked_passage(citation)}</blockquote></div>')


def header(title: str, line: str) -> str:
    return f'<header class="fa-top" dir="rtl"><h1>{escape(title)}</h1><p>{escape(line)}</p></header>'


def try_question(text: str) -> str:
    return f'<p class="fa-try" dir="rtl">{escape(text)}</p>'


def plain(text: str) -> str:
    return f'<div class="fa-answer" dir="rtl"><p class="fa-prose">{escape(text)}</p></div>'


def document_list(rows: list[tuple[str, str]]) -> str:
    items = "".join(f"<li><bdi>{escape(title)}</bdi><small>{escape(detail)}</small></li>" for title, detail in rows)
    return f'<ul class="fa-docs" dir="rtl" tabindex="0" aria-label="سندهای فعال">{items}</ul>'
