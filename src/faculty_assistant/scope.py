"""Constrain institutional claims to the university and period named in the question."""
import re
import unicodedata

from .retrieval import VARIANTS
from .storage import Chunk

INSTITUTION_NAMES = {
    "دانشگاه تهران": ("دانشگاه تهران",),
    "دانشگاه صنعتی شریف": ("شریف",),
    "دانشگاه صنعتی امیرکبیر": ("امیرکبیر", "پلی تکنیک تهران"),
    "دانشگاه علم و صنعت ایران": ("علم و صنعت",),
}
YEAR = re.compile(r"(?<!\d)14\d{2}(?!\d)")
SEMESTER = re.compile(r"(?:نیم\s*سال|ترم)\s+(اول|دوم|[12](?!\d))")
SEMESTER_NUMBER = {"اول": "1", "دوم": "2"}
PERIOD_KEYWORD = re.compile(r"نیم\s*سال|ترم|سال تحصیلی|ورودی")
EXPLICIT_UNIVERSITY = re.compile(r"(?<!\w)دانشگاه\s+(\w+)")
ACADEMIC_CONNECTORS = {"در", "و", "از", "را", "رو", "برای", "که", "با", "به", "کی", "چه", "چیست", "کدام", "است", "کیست"}


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(VARIANTS)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return " ".join(text.replace("\u200c", " ").replace("ـ", "").casefold().split())


def contains(phrase: str, text: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(phrase)}(?!\w)", text))


def academic_scope(question: str, chunks: list[Chunk]) -> tuple[list[Chunk], bool]:
    """Return eligible chunks and indicate a requested scope with no academic evidence."""
    question = normalize(question)
    institutional = [chunk for chunk in chunks if chunk.metadata.institution]
    if not institutional:
        return chunks, False
    known = {normalize(name): {normalize(alias) for alias in aliases}
             for name, aliases in INSTITUTION_NAMES.items()}
    for chunk in institutional:
        name = normalize(chunk.metadata.institution)
        known.setdefault(name, set()).add(name)
    requested = {name for name, aliases in known.items() if any(contains(a, question) for a in aliases)}
    explicit = EXPLICIT_UNIVERSITY.search(question)
    if explicit and not requested and explicit[1] not in ACADEMIC_CONNECTORS:
        return [], True
    entry_filter = "ورودی" in question
    years = set(YEAR.findall(question)) if PERIOD_KEYWORD.search(question) else set()
    term = SEMESTER.search(question)
    semester = SEMESTER_NUMBER.get(term[1], term[1]) if term else None
    if not requested and not years and not semester:
        return chunks, False
    eligible = []
    for chunk in institutional:
        metadata = chunk.metadata
        if requested and normalize(metadata.institution) not in requested:
            continue
        period = normalize(metadata.entry_years if entry_filter else metadata.term)
        if years and not years <= set(YEAR.findall(period)):
            continue
        offered = SEMESTER.search(normalize(metadata.term))
        if semester and (not offered or semester != SEMESTER_NUMBER.get(offered[1], offered[1])):
            continue
        eligible.append(chunk)
    uncovered = requested - {normalize(chunk.metadata.institution) for chunk in eligible}
    if not eligible or uncovered:
        return [], True
    eligible_ids = {chunk.id for chunk in eligible}
    return [chunk for chunk in chunks if chunk.id in eligible_ids or chunk.metadata.source_kind == "learning"], False
