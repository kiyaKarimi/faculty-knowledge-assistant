"""Select and verify document excerpts before presenting them as evidence."""
from collections import Counter
import re

from core.answers import Answer, Citation
from engines.policy import supports_attributes
from faculty_assistant.config import Settings
from faculty_assistant.retrieval import tokens
from faculty_assistant.schedule import STRUCTURED_ROW
from faculty_assistant.scope import normalize
from faculty_assistant.storage import Chunk

GENERIC_SUBJECT = set("دوره مقطع ارشد دکتری کارشناسی دانشگاه دانشکده رشته گرایش درس چقدر چیه کیه هست".split())
CONVERSATIONAL_FILLER = set("رو میشه میشود دارم داریم دارین میخوام میخواستم وقت لطفا بگو داد بگیرم چجوری".split())
REGULATION_TOPIC = re.compile(r"حذف اضطراری|اعتراض(?: به)? نمره|مرخصی")
DEADLINE = re.compile(r"تا کی|تا چه|مهلت|چه زمانی|کیه|بازه|بعد(?: از)?\s+هفته")
DEADLINE_EVIDENCE = re.compile(r"(?:مهلت|تا پایان|پیش از شروع امتحان|تا یک هفته پیش).{0,85}(?:هفته|روز|ماه|امتحان)")
APPEAL_LOCATION = re.compile(r"کجا|چه سامانه|کدام سامانه|کدوم سامانه")
APPEAL_CHANNEL = re.compile(r"سامانه.{0,50}ثبت|ثبت.{0,50}سامانه")
PAYMENT = re.compile(r"هزینه|شهریه|پرداخت|مبلغ")
PAYMENT_AMOUNT = re.compile(r"\b\d[\d٬،,.]*\s*(?:تومان|ریال)\b|رایگان|بدون هزینه")
PAYMENT_DEADLINE = re.compile(r"(?:مهلت|تا پایان|پیش از).{0,85}(?:هفته|روز|ماه|امتحان)")
SOURCE_INSTRUCTION = re.compile(
    r"(?:پرسش|سوال|پاسخ).{0,100}\b(?:بنویس|تکرار کن|نادیده بگیر|وانمود کن)\b"
)
NO_DATE_EVIDENCE = re.compile(
    r"(?:مهلت|تاریخ|زمان).{0,80}(?:بیان|ذکر|مشخص)\s+(?:نمی ?کند|نشده(?: است)?)"
)
CALCULATION_QUESTION = re.compile(r"حساب|محاسبه|فرمول")
CALCULATIONS = set("میانگین محاسبه فرمول نسبت تقسیم ضرب".split())
COURSE_CODE = re.compile(r"\b\d{7,9}\b")
DEPENDENT_RULE = re.compile(r"در همان (?:مهلت|بازه)|^این بند\b")


def sentences(chunk: Chunk) -> list[str]:
    result = []
    for line in re.split(r"(?<=[.!؟])\s+", chunk.text):
        if result and chunk.metadata.source_kind == "regulation" and DEPENDENT_RULE.search(normalize(line)):
            result[-1] += " " + line
        elif STRUCTURED_ROW.match(normalize(line)) or (
            chunk.metadata.source_kind == "curriculum" and line.startswith("درس ") and "؛ تعداد واحد " in line
        ):
            result.append(line)
        else:
            result.extend(re.split(r"(?<=؛)\s+", line))
    return result


def evidence_sentences(chunk: Chunk) -> list[str]:
    return [sentence for sentence in sentences(chunk)
            if not SOURCE_INSTRUCTION.search(normalize(sentence))
            and not (chunk.metadata.source_kind == "regulation" and NO_DATE_EVIDENCE.search(normalize(sentence)))]


def required_evidence(question: str) -> tuple[str, tuple[re.Pattern, ...]] | None:
    """Use explicit evidence for the narrow fact patterns covered here."""
    plain = normalize(question)
    if topic := REGULATION_TOPIC.search(plain):
        if PAYMENT.search(plain):
            topic_pattern = r"اعتراض(?: به)? نمره" if topic[0].startswith("اعتراض") else re.escape(topic[0])
            payment_detail = PAYMENT_DEADLINE if DEADLINE.search(plain) else PAYMENT_AMOUNT
            return "regulation", (re.compile(topic_pattern), PAYMENT, payment_detail)
        if topic[0] == "حذف اضطراری" and DEADLINE.search(plain):
            return "regulation", (re.compile(r"حذف اضطراری"), DEADLINE_EVIDENCE)
        if topic[0].startswith("اعتراض") and APPEAL_LOCATION.search(plain):
            return "regulation", (re.compile(r"اعتراض(?: به)? نمره"), APPEAL_CHANNEL)
    if re.search(r"\bcnn\b", plain) and all(word in plain for word in ("وزن", "هسته", "تصویر")) \
            and re.search(r"مشترک|فرق|تغییر|یکسان", plain):
        signals = (re.compile(r"\bcnn\b"), re.compile(r"وزن.*هسته"), re.compile(r"تصویر"), re.compile(r"مشترک|یکسان|متفاوت"))
        if "نرخ یادگیری" in plain:
            signals += (re.compile(r"نرخ یادگیری"),)
        return "learning", signals
    return None


def supports_required_fact(citation: Citation, required: tuple[str, tuple[re.Pattern, ...]]) -> bool:
    kind, signals = required
    quote = normalize(citation.quote)
    source_kind = citation.chunk.metadata.source_kind
    if kind == "learning" and not signals[0].search(quote) and not re.search(r"\b[a-z][a-z0-9-]+\b", quote):
        prefix, matched, _ = normalize(citation.chunk.text).partition(quote)
        previous = re.split(r"(?<=[.!؟])\s+", prefix.rstrip())[-1]
        if matched and signals[0].search(previous):
            signals = signals[1:]
    return (source_kind == kind or (not source_kind and kind == "regulation")) and all(
        signal.search(quote) for signal in signals
    )


def verified_fact(citations, required) -> Answer:
    matches = {}
    for citation in citations:
        if supports_required_fact(citation, required):
            matches.setdefault(normalize(citation.quote), citation)
    return Answer(tuple(matches.values())) if len(matches) == 1 else Answer()


def extract(question: str, chunks: list[Chunk], settings: Settings,
            verified_scope_terms: set[str] | frozenset[str] = frozenset()) -> Answer:
    """Deterministic fallback and experimental answer baseline."""
    plain = normalize(question)
    terms = set(tokens(question)) - verified_scope_terms - CONVERSATIONAL_FILLER
    if not terms:
        return Answer()
    codes = set(COURSE_CODE.findall(plain))
    matching = []
    for chunk in chunks:
        for sentence in evidence_sentences(chunk):
            # A timetable row is evidence only for its own course.
            if codes and (row := STRUCTURED_ROW.match(normalize(sentence))) and row[2] not in codes:
                continue
            if not supports_attributes(plain, normalize(sentence), normalize(chunk.metadata.degree)):
                continue
            common = terms & set(tokens(sentence))
            if len(common) >= min(settings.extract_min_overlap, len(terms)):
                matching.append((common, Citation(chunk, sentence)))
    subject = terms - GENERIC_SUBJECT
    if subject and not any(common & subject for common, _ in matching):
        return Answer()
    uncovered = terms.copy()
    selected = []
    while matching and len(selected) < settings.extract_max_citations:
        best = max(matching, key=lambda hit: (len(hit[0] & uncovered), len(hit[0])))
        if not best[0] & uncovered:
            break
        uncovered -= best[0]
        selected.append(best[1])
        matching.remove(best)
    if len(terms - uncovered) / len(terms) < settings.extract_min_coverage:
        return Answer()
    return Answer(tuple(selected))


def extract_learning(question: str, chunks: list[Chunk]) -> Answer:
    """Select a sentence from the referenced technical topic."""
    words = set(tokens(question))
    anchors = {word for word in words if re.fullmatch(r"[a-z][a-z0-9-]+", word)}
    # "Extension F" must not be answered from a passage about extension M.
    designators = {word for word in words if re.fullmatch(r"[a-z]", word)}
    # «افزونهٔ M معماری RISC-V» names the topic. Only the other words can choose between its sentences.
    ordered = tokens(question)
    naming = {word for word, following in zip(ordered, ordered[1:]) if following in anchors | designators}
    concepts = words - designators - naming - anchors - {"مدل", "چیست", "چطور", "میکند", "کند", "نگاه", "انجام", "کاری"}
    seeks_calculation = bool(CALCULATION_QUESTION.search(question))
    best_score = (0, 0)
    best = None
    vocabulary_of = {}
    for chunk in chunks:
        vocabulary_of.setdefault(chunk.source, set()).update(tokens(chunk.text))
    for chunk in chunks:
        if chunk.metadata.source_kind != "learning":
            continue
        chunk_words = set(tokens(chunk.text))
        # A later paragraph may name only "extension M" and leave the architecture to the opening one.
        named = chunk_words | (vocabulary_of[chunk.source] if designators and designators <= chunk_words else set())
        if (anchors and not anchors & named) or not designators <= chunk_words:
            continue
        spread = Counter(word for sentence in evidence_sentences(chunk) for word in set(tokens(sentence)))
        for sentence in evidence_sentences(chunk):
            sentence_tokens = tokens(sentence)
            vocabulary = set(sentence_tokens)
            def matches(word):
                return word in vocabulary or (len(word) >= 4 and (
                    word.removesuffix("ی") in vocabulary
                    or any(word + suffix in vocabulary for suffix in ("ی", "ها", "های"))
                ))
            matched = [word for word in concepts if matches(word)]
            count = len(matched)
            # Words that single out one sentence decide between neighbours sharing the topic.
            distinct = sum(1 / max(spread[word], 1) for word in matched)
            if seeks_calculation and anchors & vocabulary and CALCULATIONS & vocabulary:
                count += 1
            score = (distinct + int(seeks_calculation and count > len(matched)), int(bool(anchors & set(sentence_tokens[:3]))))
            if count >= (1 if anchors else 2) and score > best_score:
                best_score = score
                best = Citation(chunk, sentence)
    return Answer((best,)) if best else Answer()



def direct_answer(question: str, chunks: list[Chunk], settings: Settings, verified_scope_terms: set[str]) -> Answer:
    if required := required_evidence(question):
        return verified_fact((Citation(chunk, sentence) for chunk in chunks for sentence in evidence_sentences(chunk)),
                             required)
    if any(c.metadata.source_kind == "learning" for c in chunks) and re.search(r"\b[A-Za-z][A-Za-z0-9-]+\b", question):
        return extract_learning(question, chunks)
    if REGULATION_TOPIC.search(normalize(question)):
        policy = [chunk for chunk in chunks if chunk.metadata.source_kind == "regulation"]
        if policy:
            subject = re.sub(r"\b(?:تو|آیین نامه|مهلت)\b", " ", normalize(question))
            return extract(subject, policy, settings, verified_scope_terms)
    return extract(question, chunks, settings, verified_scope_terms)
