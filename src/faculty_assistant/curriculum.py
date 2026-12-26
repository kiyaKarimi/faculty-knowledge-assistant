"""Find exact course fields in row-preserving curriculum excerpts."""
from dataclasses import dataclass
import re

from .schedule import title_spans
from .scope import normalize
from .storage import Chunk

CURRICULUM_ROW = re.compile(r"^درس ([^؛]+)؛ تعداد واحد (\d+)(?:؛|\.$)")
CURRICULUM_FIELDS = (
    (re.compile(r"\bواحد\b"), "تعداد واحد"),
    (re.compile(r"\bپیش ?نیاز"), "پیش نیاز"),
    (re.compile(r"\bهم ?نیاز"), "هم نیاز"),
)
DASHES = {"-", "–", "—", "−"}


@dataclass(frozen=True)
class CurriculumMatch:
    rows: tuple[tuple[Chunk, str, str], ...]
    partial: bool
    conflict: bool


def match_curriculum(question: str, chunks: list[Chunk]) -> CurriculumMatch | None:
    requested = [label for pattern, label in CURRICULUM_FIELDS if pattern.search(question)]
    if not requested:
        return None

    matches = []
    positions = {}
    for chunk in chunks:
        if chunk.metadata.source_kind != "curriculum":
            continue
        for line in re.split(r"(?<=[.!؟])\s+", chunk.text):
            plain = normalize(line)
            if not (match := CURRICULUM_ROW.match(plain)):
                continue
            title = match[1]
            if title not in positions:
                positions[title] = tuple(title_spans(title, question))
            if positions[title]:
                matches.append((title, chunk, line, plain))

    spans = {span for options in positions.values() for span in options}
    titles = {title for title, options in positions.items() if any(
        not any(outer != span and outer[0] <= span[0] and span[1] <= outer[1] for outer in spans)
        for span in options
    )}
    rows = []
    observed = {}
    seen = set()
    for title, chunk, line, plain in matches:
        if title in titles:
            fields = plain.removesuffix(".").split("؛ ")[1:]
            values = {}
            display = []
            for label in requested:
                value = next((part.removeprefix(label + " ") for part in fields
                              if part.startswith(label + " ")), "")
                if not value:
                    continue
                values[label] = value
                options = observed.setdefault((title, label), set())
                options.add("dash" if value in DASHES else value)
                if value in DASHES:
                    display.append(f"در ستون «{label}» خط تیره درج شده است")
                else:
                    display.append(f"{label} {value}")
            key = (title, tuple(values.items()))
            if display and key not in seen:
                seen.add(key)
                rows.append((chunk, line, "؛ ".join([f"در چارت، درس {title}", *display]) + "."))
    if not titles:
        return None
    missing = any((title, label) not in observed for title in titles for label in requested)
    extra = bool(re.search(r"سرفصل|مدرس|استاد|امتحان|ساعت|اتاق|منابع", question))
    return CurriculumMatch(tuple(rows), missing or extra, any(len(values) > 1 for values in observed.values()))
