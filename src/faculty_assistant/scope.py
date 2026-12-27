"""Constrain institutional claims to the university and period named in the question."""
import re
import unicodedata

from .retrieval import tokens
from .storage import Chunk
from .text import VARIANTS

INSTITUTION_NAMES = {
    "دانشگاه تهران": ("دانشگاه تهران",),
    "دانشگاه صنعتی شریف": ("شریف",),
    "دانشگاه صنعتی امیرکبیر": ("امیرکبیر", "پلی تکنیک تهران"),
    "دانشگاه علم و صنعت ایران": ("علم و صنعت",),
}
YEAR = re.compile(r"(?<!\d)14\d{2}(?!\d)")
SEMESTER = re.compile(r"(?:نیم\s*سال|ترم)\s+(اول|دوم|[12](?!\d))")
SEMESTER_CODE = re.compile(r"(?:نیم\s*سال|ترم)\s+(4\d{2})([12])(?!\d)")
SEMESTER_NUMBER = {"اول": "1", "دوم": "2"}
PERIOD_KEYWORD = re.compile(r"نیم\s*سال|ترم|سال تحصیلی")
ENTRY_COHORT = re.compile(r"\b(?:ورودی(?: ?های)?|سال ورود)\s+14\d{2}(?!\d)(?:\s*(?:،|,|\bو\b)\s*14\d{2}(?!\d))*")
EXPLICIT_UNIVERSITY = re.compile(r"(?<!\w)دانشگاه\s+(\w+)")
ACADEMIC_CONNECTORS = {"در", "و", "از", "را", "رو", "برای", "که", "با", "به", "کی", "چه", "چیست", "کدام", "است", "کیست"}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(VARIANTS)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return " ".join(text.replace("\u200c", " ").replace("ـ", "").casefold().split())


def contains(phrase: str, text: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text))


def institution_matches(question, institutional):
    known = {normalize(name): {normalize(alias) for alias in aliases}
             for name, aliases in INSTITUTION_NAMES.items()}
    for chunk in institutional:
        name = normalize(chunk.metadata.institution)
        known.setdefault(name, set()).add(name)
    matched = {name: {alias for alias in aliases if contains(alias, question)} for name, aliases in known.items()}
    requested = {name: aliases for name, aliases in matched.items() if aliases}
    explicit = EXPLICIT_UNIVERSITY.search(question)
    return requested, bool(explicit and not requested and explicit[1] not in ACADEMIC_CONNECTORS)


def academic_scope(question: str, chunks: list[Chunk], *,
                   institution_context: str = "") -> tuple[list[Chunk], bool, set[str]]:
    """Return eligible chunks, the missing-scope flag, and terms covered by verified metadata."""
    question = normalize(question)
    entry_years = {year for cohort in ENTRY_COHORT.finditer(question) for year in YEAR.findall(cohort[0])}
    period_question = ENTRY_COHORT.sub(" ", question)
    institutional = [chunk for chunk in chunks if chunk.metadata.institution]
    requested, unknown = institution_matches(question, institutional)
    if not requested and not unknown and institution_context:
        requested, unknown = institution_matches(normalize(institution_context), institutional)
    if unknown:
        return [], True, set()
    years = set(YEAR.findall(period_question)) if PERIOD_KEYWORD.search(period_question) else set()
    term = SEMESTER.search(period_question)
    semester = SEMESTER_NUMBER.get(term[1], term[1]) if term else None
    code = SEMESTER_CODE.search(period_question)
    if code:
        years.add("1" + code[1])
        if semester is not None and semester != code[2]:
            return [], True, set()
        semester = code[2]
    if not requested and not years and not semester and not entry_years:
        return chunks, False, set()
    eligible = []
    for chunk in institutional:
        metadata = chunk.metadata
        if metadata.source_status == "unverified_replacement":
            continue
        if requested and normalize(metadata.institution) not in requested:
            continue
        if entry_years and not entry_years <= set(YEAR.findall(normalize(metadata.entry_years))):
            continue
        period = normalize(metadata.term)
        period_years = YEAR.findall(period)
        if semester and len(years) == 1:
            period_years = period_years[:1]
        if years and not years <= set(period_years):
            continue
        offered = SEMESTER.search(normalize(metadata.term))
        if semester and (not offered or semester != SEMESTER_NUMBER.get(offered[1], offered[1])):
            continue
        eligible.append(chunk)
    uncovered = requested.keys() - {normalize(chunk.metadata.institution) for chunk in eligible}
    if not eligible or uncovered:
        return [], True, set()
    eligible_ids = {chunk.id for chunk in eligible}
    verified_terms = {word for aliases in requested.values() for alias in aliases for word in tokens(alias)}
    if years:
        verified_terms.update(years)
        verified_terms.update(word for marker in PERIOD_KEYWORD.findall(period_question) for word in tokens(marker))
    for cohort in ENTRY_COHORT.finditer(question):
        verified_terms.update(tokens(cohort[0]))
    if term:
        verified_terms.update(tokens(term[0]))
    if code:
        verified_terms.update(tokens(code[0]))
    scoped = [chunk for chunk in chunks if chunk.id in eligible_ids or chunk.metadata.source_kind == "learning"]
    return scoped, False, verified_terms
