"""Conservative title matching against names present in the scoped timetable."""
from dataclasses import dataclass
from functools import lru_cache
import re

from .schedule import AFTER_TITLE, BEFORE_TITLE, QUESTION_WORDS, title_matches

WORD = re.compile(r"[^\W\d_]+|\d+")
LATIN = re.compile(r"[a-z]+")
ROMAN_DIGRAPHS = {"sh": "š", "ch": "č", "zh": "ž", "kh": "x", "gh": "q", "ph": "f"}
PERSIAN_SOUNDS = str.maketrans({
    "ا": "a", "آ": "a", "أ": "a", "إ": "a", "ب": "b", "پ": "p",
    "ت": "t", "ث": "s", "ج": "j", "چ": "č", "ح": "h", "خ": "x",
    "د": "d", "ذ": "z", "ر": "r", "ز": "z", "ژ": "ž", "س": "s",
    "ش": "š", "ص": "s", "ض": "z", "ط": "t", "ظ": "z", "ع": None,
    "غ": "q", "ف": "f", "ق": "q", "ک": "k", "گ": "g", "ل": "l",
    "م": "m", "ن": "n", "و": "u", "ه": "h", "ی": "i", "ئ": "i",
})
ROMAN_SOUND = str.maketrans({"w": "v", "c": "k", "y": "i"})
VOWELS = str.maketrans("", "", "aeiou")
MIN_TITLE_SCORE = 0.73
MIN_SINGLE_WORD_SCORE = 0.80
MIN_LEAD = 0.10


@dataclass(frozen=True)
class CourseSuggestion:
    title: str
    question: str
    score: float


@lru_cache(maxsize=4096)
def sound_key(word: str) -> str:
    """Use a shared consonant representation for Persian script and Finglish."""
    if LATIN.fullmatch(word):
        word = re.sub("|".join(ROMAN_DIGRAPHS), lambda match: ROMAN_DIGRAPHS[match[0]], word)
        word = word.translate(ROMAN_SOUND)
    else:
        if len(word) > 3 and not word.endswith(("اه", "آه")):
            word = word.removesuffix("ه")
        word = word.translate(PERSIAN_SOUNDS)
    word = word.translate(VOWELS)
    return re.sub(r"(.)\1+", r"\1", word)


@lru_cache(maxsize=8192)
def word_score(left: str, right: str) -> float:
    if left == right:
        return 1.0
    if left.isdecimal() or right.isdecimal():
        return 0.0
    cross_script = bool(LATIN.fullmatch(left)) != bool(LATIN.fullmatch(right))
    if cross_script:
        left, right = sound_key(left), sound_key(right)
        if min(len(left), len(right)) < 2:
            return 0.0
    elif min(len(left), len(right)) < 3:
        return 0.0

    # Optimal string alignment distance with adjacent transpositions.
    prior = list(range(len(right) + 1))
    earlier = prior
    for i, first in enumerate(left, 1):
        row = [i]
        for j, second in enumerate(right, 1):
            cost = min(row[-1] + 1, prior[j] + 1, prior[j - 1] + (first != second))
            if i > 1 and j > 1 and first == right[j - 2] and left[i - 2] == second:
                cost = min(cost, earlier[j - 2] + 1)
            row.append(cost)
        earlier, prior = prior, row
    distance = prior[-1]
    length = max(len(left), len(right))
    if distance > max(1, length // 4) or (cross_script and distance and length <= 3):
        return 0.0
    return 1 - distance / length


def rank_course_titles(question: str, titles: set[str]) -> list[CourseSuggestion]:
    """Score contiguous title spans, then recheck the normal course-name boundaries."""
    words = list(WORD.finditer(question))
    suggestions = []
    for title in sorted(titles):
        title_words = WORD.findall(title)
        if not title_words or (len(title_words) == 1 and len(title_words[0]) < 4):
            continue
        required_score = MIN_SINGLE_WORD_SCORE if len(title_words) == 1 else MIN_TITLE_SCORE
        best = None
        for start in range(len(words) - len(title_words) + 1):
            window = words[start:start + len(title_words)]
            begin, end = window[0].start(), window[-1].end()
            # Preserve codes, groups, punctuation and other clauses outside a single title.
            if any(not gap.isspace() for gap in (question[a.end():b.start()] for a, b in zip(window, window[1:]))):
                continue
            scores = [word_score(term[0], expected) for term, expected in zip(window, title_words)]
            if not all(scores):
                continue
            score = sum(scores) / len(scores)
            if score < required_score or (best and score <= best.score):
                continue
            rewritten = question[:begin] + title + question[end:]
            if rewritten != question and title_matches(title, rewritten):
                best = CourseSuggestion(title, rewritten, score)
        if best:
            suggestions.append(best)
    return sorted(suggestions, key=lambda match: (-match.score, match.title))


def partial_title_options(question: str, titles: set[str]) -> list[CourseSuggestion]:
    """Find titles containing an abbreviated subject without selecting one as truth."""
    generic = BEFORE_TITLE | AFTER_TITLE | QUESTION_WORDS | {"ساعتی", "چنده", "چند", "زمانی", "روزی", "داریم", "دقیقا"}
    words = [match for match in WORD.finditer(question) if match[0] not in generic]
    if not 1 <= len(words) <= 3 or any(word[0].isdigit() for word in words):
        return []
    start, end = words[0].start(), words[-1].end()
    if len(WORD.findall(question[start:end])) != len(words) or min(len(word[0]) for word in words) < 3:
        return []
    options = []
    for title in sorted(titles):
        name = WORD.findall(title)
        if len(name) <= len(words):
            continue
        def matches(short, full):
            return short == full or (len(short) >= 4 and full == short + "ات")
        if any(all(matches(word[0], full) for word, full in zip(words, name[i:i+len(words)]))
               for i in range(len(name) - len(words) + 1)):
            rewritten = question[:start] + title + question[end:]
            if title_matches(title, rewritten):
                options.append(CourseSuggestion(title, rewritten, 1.0))
    return options
