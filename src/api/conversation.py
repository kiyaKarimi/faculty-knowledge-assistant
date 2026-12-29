"""Keep a verified course reference across adjacent questions in the UI."""
from dataclasses import dataclass
import re

from faculty_assistant.answering import answer, mentioned_courses
from faculty_assistant.conversation import FOLLOWUP, canonicalize_question, strip_politeness
from faculty_assistant.schedule import SECTIONS, STRUCTURED_ROW, structured_rows
from faculty_assistant.scope import PERIOD_KEYWORD, institution_matches, normalize

FIELD_ONLY = re.compile(r"(?:استاد|مدرس|زمان|ساعت|کلاس|اتاق|امتحان)(?: کیه| کیست| کجاست| چند است| چنده)?[؟?.!]*")


@dataclass(frozen=True)
class CourseContext:
    revision: int
    code: str
    section: str = ""
    term: str = ""
    institution: str = ""
    field: str = ""
    pending: str = ""


def follow_up(kb, question, context):
    if context is None:
        return question
    plain = normalize(strip_politeness(canonicalize_question(question)))
    if context.pending:
        degree = re.fullmatch(r"(?:من )?((?:کارشناسی )?ارشد|کارشناسی|دکتری)(?:م| ام| هستم)?[؟?.!]*", plain)
        if degree and kb.index_revision() == context.revision:
            return degree[1] + " " + context.pending
        return question
    correction = re.fullmatch(r"(?:نه[، ]+|منظورم )(?:ببخشید )?(.+?) (?:رو می ?گم|منظورمه|بود)[؟?.!]*", plain)
    if correction and context.field:
        revision, chunks = kb.snapshot()
        if revision != context.revision:
            return question
        rows = [m for c in chunks for m, _ in structured_rows(c)
                if c.metadata.institution == context.institution and c.metadata.term == context.term]
        previous = {m[1].rsplit(" ", 1)[0] for m in rows if m[2] == context.code}
        choices = {m[1] for m in rows if m[1].rsplit(" ", 1)[0] in previous
                   and (" " + m[1]).endswith(" " + correction[1])}
        if len(choices) == 1:
            return " ".join((context.field, "درس", choices.pop(), context.term, context.institution))
    if not (FOLLOWUP.search(plain) or FIELD_ONLY.fullmatch(plain)):
        return question
    revision, chunks = kb.snapshot()
    if revision != context.revision or mentioned_courses(plain, chunks):
        return question
    details = [plain.rstrip("؟?."), "درس", context.code]
    if context.section and not SECTIONS.search(plain):
        details.extend(("گروه", context.section))
    if context.term and not PERIOD_KEYWORD.search(plain):
        details.append(context.term)
    institutional = [chunk for chunk in chunks if chunk.metadata.institution]
    if context.institution and not any(institution_matches(plain, institutional)):
        details.append(context.institution)
    return " ".join(details)


def ask(kb, question, method, generator, *, context=None, section_clarification=None, synthesize=False):
    revision = kb.index_revision()
    query = follow_up(kb, question, context)
    result = answer(kb, query, method, generator, fallback_on_model_error=True, fallback_on_model_abstention=True,
                    section_clarification=section_clarification, synthesize=synthesize)
    if result.mode == "degree_clarification" and kb.index_revision() == revision:
        return result, CourseContext(revision, "", pending=query)
    if not result.course or result.action not in {"answer", "partial", "clarify"} or kb.index_revision() != revision:
        return result, None
    offerings = {
        (match[3], item.chunk.metadata.term, item.chunk.metadata.institution)
        for item in result.citations
        if (match := STRUCTURED_ROW.match(normalize(item.quote))) and match[2] == result.course and match[3].isdigit()
    }
    details = next(iter(offerings)) if len(offerings) == 1 else ("", "", "")
    field = re.search(r"استاد|مدرس|زمان کلاس|ساعت کلاس|امتحان|کلاس|اتاق", normalize(query))
    return result, CourseContext(revision, result.course, *details, field[0] if field else "")
