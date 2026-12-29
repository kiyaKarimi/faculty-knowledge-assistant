"""Select and verify document excerpts before presenting them as evidence."""
from collections import Counter
from math import log
import re

from core.answers import Answer, Citation
from engines.policy import other_degree, supports_attributes
from faculty_assistant.config import Settings
from faculty_assistant.retrieval import tokens
from faculty_assistant.schedule import STRUCTURED_ROW
from faculty_assistant.scope import normalize
from faculty_assistant.storage import Chunk

GENERIC_SUBJECT = set("دوره مقطع ارشد دکتری کارشناسی دانشگاه دانشکده رشته گرایش درس چقدر چیه کیه هست".split())
CONVERSATIONAL_FILLER = set("رو میشه میشود دارم داریم دارین میخوام میخواستم وقت لطفا بگو داد بگیرم چجوری".split())
# Verbs, particles and split suffixes. They say nothing about whether a passage holds the requested fact.
LIGHT_WORDS = set("""ها های هایی ای ام ات اش ایم اید اند ی کرد کردن کنم کنیم کنید کنند کند کن بکنم میکنم میکنند گرفت گرفتن گرفته
گیرم دارد دارند داشت داشته داره بود باشد باشه شد شدن شده شوند شوم میشه بشه نشد خواهد خواهم خوام خواد توان تواند توانم تونم
تونه بتونم بدم بدهم بده دهد دهند زمانی وقتی چیه کیه کیست چی چیا کجا چرا کدوم کدومه کدومن کدامند چنده چندتا چطور چطوری چجوری چگونه هر همه
یا اگر اگه تا من ما شما او اون اونا توی تو رو واسه واسش برام یه نه هم پس باید طبق مورد درباره درمورد حتما الان لازم
کنه کنن کنی کردم کردند کرده کنیم بکنیم بکنند میکنه میکنن بده بدن بدیم میدم میده میدن بگیره بگیریم میگیره میگیرم میتونم میتونه میتونن
تونن تونیم تونی خوایم خواهیم بشم میشم میشن شدم بودن بوده هستم هستن هستند هستیم نیست نیستم داشتم داشتن دارن داریم داری برم میرم میره بزنم
باشم باشند رو روی کدوما چنتا تا چندمه چقد قدر اصلا فقط دیگه الانم مثلا خود خودم خودمون استفاده انجام عمل بخونم بخوانم بخوانیم خواندن بیاد بیاید ست برمی گرداند گردونه برمیگردونه ساخته بزنیم نتیجه نیمه
نگاه بیند ببیند میبینه میبینن بگیم بگویم بگید نشون نشان بخواهم بخوام خواستم اول فرق تفاوت ممکنه ممکن بهم بهش کیا چیز چیزی چیزها چیزهایی چیزایی چندتاست تعداد جزو همین همون اینکه وجود حالا سلام لطفا ممنون""".split())
# Everyday words and the documents' words for the same thing, reduced to one form.
SAME_MEANING = {word: words.split()[0] for words in (
    "نیمسال ترم", "حداقل کمترین کمینه", "حداکثر بیشترین سقف نهایتا", "کارشناسی لیسانس", "مهلت فرصت ددلاین", "تایید تأیید امضا موافقت", "تعیین مشخص معین", "انتخاب اخذ برداشتن بردارم برداریم بردارن برداره",
    "شامل تشکیل بخش", "اضافه افزوده", "امتحان ازمون", "استاد مدرس", "دانشجو دانشجوی دانشجویان", "درس دروس درسی", "مقدار عدد عددی", "ثبات رجیستر", "بیت بیتی", "حافظه رم", "دستور دستورالعمل",
) for word in words.split()}
TIMETABLE_FIELDS = set("استاد کلاس اتاق ساعت امتحان واحد گروه".split())
TOPIC_NAMES = set("معماری افزونه دستور مدل شبکه الگوریتم روش".split())
LEARNING_COVERAGE = 0.5
EXTRA_CITATION_GAIN = 0.1  # A further sentence must add at least this share of the question.
SUFFIXES = ("هایی", "های", "ها", "اش", "ام", "ان", "ه", "ا", "ی", "ش", "م", "ن")
PREREQUISITE = re.compile(r"پیش ?نیاز|هم ?نیاز")
REGULATION_TOPIC = re.compile(r"حذف اضطراری|اعتراض(?: به)? نمره|نمره\S*(?: \S+)? اعتراض|مرخصی")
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
            topic_pattern = r"اعتراض(?: به)? نمره" if "اعتراض" in topic[0] else re.escape(topic[0])
            payment_detail = PAYMENT_DEADLINE if DEADLINE.search(plain) else PAYMENT_AMOUNT
            return "regulation", (re.compile(topic_pattern), PAYMENT, payment_detail)
        if topic[0] == "حذف اضطراری" and DEADLINE.search(plain):
            return "regulation", (re.compile(r"حذف اضطراری"), DEADLINE_EVIDENCE)
        if "اعتراض" in topic[0] and APPEAL_LOCATION.search(plain):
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


def content_words(text: str, vocabulary: set[str] | None = None) -> set[str]:
    """Words that carry meaning, in one form. Colloquial endings are dropped when the documents know the stem."""
    result = set()
    for word in tokens(text):
        if word in LIGHT_WORDS or word in CONVERSATIONAL_FILLER:
            continue
        if vocabulary is not None and word not in vocabulary and word not in SAME_MEANING:
            known = vocabulary | SAME_MEANING.keys()
            word = next((word.removesuffix(end) for end in SUFFIXES
                         if word.endswith(end) and len(word) - len(end) >= 3 and word.removesuffix(end) in known), word)
        result.add(SAME_MEANING.get(word, word))
    return result


def names_requested_course(question: str, evidence: str) -> bool:
    """For a prerequisite question, the words of the course name must stand together in the evidence."""
    skip = LIGHT_WORDS | CONVERSATIONAL_FILLER | GENERIC_SUBJECT | {"پیش", "هم", "نیاز", "پیشنیاز", "همنیاز", "نیازش", "نیازهای"}
    name = [word for word in tokens(question) if word not in skip]
    words = [word for word in tokens(evidence) if word not in {"ها", "های"}]
    return not name or any(words[i:i + len(name)] == name for i in range(len(words)))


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
        family = {"risc", "v"} if "risc-v" in normalize(question) and {"risc", "v"} <= vocabulary_of[chunk.source] else set()
        if (anchors and not anchors & (named | family)) or not designators <= (chunk_words | family):
            continue
        spread = Counter(word for sentence in evidence_sentences(chunk) for word in set(tokens(sentence)))
        for sentence in evidence_sentences(chunk):
            sentence_tokens = tokens(sentence)
            vocabulary = set(sentence_tokens)
            if any(op in words and op not in vocabulary for op in ("تقسیم", "ضرب")):
                continue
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
    if best is None or not supports_attributes(normalize(question), normalize(best.quote)):
        return Answer()
    # The topic may be named by a neighbouring sentence. What is asked about it must be in this one.
    pool = [content_words(sentence) for chunk in chunks for sentence in evidence_sentences(chunk)]
    asked = content_words(question, set().union(*vocabulary_of.values())) - anchors - designators - naming - TOPIC_NAMES
    weight = {term: log(1 + len(pool) / (sum(term in held for held in pool) + 0.5)) for term in asked}
    held = sum(weight[term] for term in asked & content_words(best.quote))
    return Answer((best,)) if held >= LEARNING_COVERAGE * sum(weight.values()) else Answer()



def grounded_extract(question: str, chunks: list[Chunk], settings: Settings, verified_scope_terms: set[str]) -> Answer:
    """Cite the sentences that hold the distinctive words of the question, or nothing.

    Words are weighted by rarity: «نیمسال» says little, and a word the documents never use says most.
    """
    plain = normalize(question)
    pool = [(Citation(chunk, sentence), content_words(sentence)) for chunk in chunks for sentence in evidence_sentences(chunk)]
    vocabulary = {word for chunk in chunks for word in tokens(chunk.text)}
    terms = content_words(question, vocabulary) - content_words(" ".join(verified_scope_terms))
    if not terms - GENERIC_SUBJECT:
        return Answer()
    weight = {term: log(1 + len(pool) / (sum(term in words for _, words in pool) + 0.5)) for term in terms}
    codes = set(COURSE_CODE.findall(plain))
    numbers = {term for term in terms if term.isdigit()} - codes
    subject = terms - GENERIC_SUBJECT - TIMETABLE_FIELDS
    asks_prerequisite = PREREQUISITE.search(plain)
    matching = []
    for citation, words in pool:
        quote = normalize(citation.quote)
        # A timetable row is evidence only for its own course, named by code or by nothing but words of its title.
        if (row := STRUCTURED_ROW.match(quote)) and row[2] not in codes:
            if codes or not subject or not subject <= content_words(row[1]):
                continue
        if not supports_attributes(plain, quote, normalize(citation.chunk.metadata.degree)):
            continue
        if not numbers <= words:
            continue
        if asks_prerequisite and not names_requested_course(question, citation.quote):
            continue
        if len(terms & words) >= min(settings.extract_min_overlap, len(terms)):
            matching.append((terms & words, citation))
    uncovered, selected = set(terms), []
    while matching and len(selected) < settings.extract_max_citations:
        best = max(matching, key=lambda hit: (sum(weight[term] for term in hit[0] & uncovered), len(hit[0])))
        gain = sum(weight[term] for term in best[0] & uncovered)
        if gain < EXTRA_CITATION_GAIN * sum(weight.values()):
            break
        uncovered -= best[0]
        selected.append(best[1])
        matching.remove(best)
    if sum(weight[term] for term in terms - uncovered) < settings.extract_min_coverage * sum(weight.values()):
        return Answer()
    return Answer(tuple(selected))


def direct_answer(question: str, chunks: list[Chunk], settings: Settings, verified_scope_terms: set[str]) -> Answer:
    if required := required_evidence(question):
        plain = normalize(question)
        return verified_fact((Citation(chunk, sentence) for chunk in chunks for sentence in evidence_sentences(chunk)
                              if not other_degree(plain, normalize(sentence))), required)
    if any(c.metadata.source_kind == "learning" for c in chunks) and re.search(r"\b[A-Za-z][A-Za-z0-9-]+\b", question):
        if (found := extract_learning(question, chunks)).citations:
            return found
        return grounded_extract(question, [c for c in chunks if c.metadata.source_kind == "learning"], settings, verified_scope_terms)
    if REGULATION_TOPIC.search(normalize(question)):
        policy = [chunk for chunk in chunks if chunk.metadata.source_kind == "regulation"]
        if policy:
            subject = re.sub(r"\b(?:تو|آیین نامه|مهلت)\b", " ", normalize(question))
            return grounded_extract(subject, policy, settings, verified_scope_terms)
    return grounded_extract(question, chunks, settings, verified_scope_terms)
