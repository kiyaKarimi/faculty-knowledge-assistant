"""Read course rows from supported Persian curriculum table layouts."""
from collections import defaultdict
import re
import unicodedata

import pymupdf

from .text import VARIANTS

# Relative left-to-right edges of the prerequisite, units, title and row-number
# columns in the required-course and elective tables of this PDF edition.
REQUIRED_COLUMN_EDGES = (0, 0.126, 0.215, 0.676, 0.754, 0.923, 1)
ELECTIVE_COLUMN_EDGES = (0, 0.051, 0.112, 0.772, 0.833, 0.935, 1)
LAYOUTS = (REQUIRED_COLUMN_EDGES, ELECTIVE_COLUMN_EDGES)
ROW_NUMBER = re.compile(r"\d+\s*\.")


def text_in(page, rect):
    value = unicodedata.normalize("NFKC", page.get_text(clip=rect)).translate(VARIANTS)
    return " ".join(value.split())


def row_boundaries(box, borders):
    x0, y0, x1, y1 = box
    segments = defaultdict(list)
    for rect in borders:
        if y0 - 2 <= rect.y0 <= y1 + 2 and x0 - 2 <= rect.x0 and rect.x1 <= x1 + 2:
            segments[round((rect.y0 + rect.y1) / 2, 1)].append((rect.x0, rect.x1))
    result = [y0]
    for y, intervals in sorted(segments.items()):
        end, width = x0, 0
        for start, stop in sorted(intervals):
            width += max(0, stop - max(start, end))
            end = max(stop, end)
        if width >= 0.95 * (x1 - x0) and result[-1] + 2 < y < y1 - 2:
            result.append(y)
    return [*result, y1]


def column_text(page, cuts, start, end):
    columns = ((4, 5), (3, 4), (1, 2), (0, 1), (5, 6))
    return tuple(text_in(page, pymupdf.Rect(cuts[left] - 0.5, start - 0.5,
                                           cuts[right] + 0.5, end + 0.5)) for left, right in columns)


def validated_rows(page, box, rows):
    x0, y0, x1, _ = box
    expected = ("عنواندرس", "تعدادواحد", "پیشنیاز", "همنیاز", "ردیف")
    for template in LAYOUTS:
        cuts = [x0 + (x1 - x0) * fraction for fraction in template]
        fields = {start: column_text(page, cuts, start, end) for start, end, _ in rows}
        header_end = next((start for start, values in fields.items() if ROW_NUMBER.fullmatch(values[-1])), y0)
        if header_end <= y0:
            continue
        headings = [re.sub(r"[^\w]", "", value) for value in column_text(page, cuts, y0, header_end)]
        if all(value.startswith(label) for value, label in zip(headings, expected)):
            return {start: values for start, values in fields.items() if start >= header_end}
    return {}


CATEGORY = re.compile(r"عنوان و مشخصات کلی دروس (جبرانی|تخصصی الزامی ?\d|تخصصی اختیاری)")
TOPICS = re.compile(r"سرفصل\s*:?\s*ها\s*:?(.*?)(?=ت\s*[()]\s*روش|روش یاددهی|$)")
TOPIC_WORDS = 150


def split_footnote(table, bounds):
    """A table's last data row may share its drawn box with the footnote below it."""
    for top in sorted(row.bbox[1] for row in table.rows):
        below = pymupdf.Rect(table.bbox[0], top, table.bbox[2], bounds[-1])
        # A footnote is a sentence; the second line of a course title is a few words.
        if bounds[-2] + 4 < top < bounds[-1] - 4 and text_in(table.page, below).startswith("-"):
            return sorted({*bounds, top})
    return bounds


def syllabus_paragraphs(page):
    """Return the topic list of a course description page, labelled with its course."""
    tables = page.find_tables().tables
    if not tables:
        return []
    heading = text_in(page, pymupdf.Rect(tables[-1].rows[0].bbox))
    text = text_in(page, page.rect)
    if "عنوان درس به فارسی" not in heading:
        return []
    title = heading.split("فارسی", 1)[1].strip(" :")
    found = TOPICS.search(text)
    if not title or not found:
        return []
    words = found[1].replace(".", "․").split()  # keep one list in one sentence
    return [f"سرفصل درس {title}؛ " + " ".join(words[start:start + TOPIC_WORDS]) + "."
            for start in range(0, len(words), TOPIC_WORDS)]


def extract_curriculum_page(page, category: str = ""):
    """Keep table rows, headings and notes on their original page."""
    tables = sorted(page.find_tables().tables, key=lambda table: table.bbox[1])
    borders = [item[1] for drawing in page.get_drawings() for item in drawing["items"]
               if item[0] == "re" and item[1].height <= 2 and item[1].width >= 3]
    paragraphs = []
    structured = 0
    top = page.rect.y0
    for table in tables:
        x0, y0, x1, y1 = table.bbox
        if y0 > top:
            paragraphs.append(text_in(page, pymupdf.Rect(page.rect.x0, top, page.rect.x1, y0)))
            for heading in CATEGORY.finditer(paragraphs[-1]):
                category = heading[1]
        bounds = split_footnote(table, row_boundaries(table.bbox, borders))
        rows = [(start, end, text_in(page, pymupdf.Rect(x0 - 1, start - 0.5, x1 + 1, end + 0.5)))
                for start, end in zip(bounds, bounds[1:])]
        cells = validated_rows(page, table.bbox, rows)
        for start, end, text in rows:
            if start in cells:
                title, units, prerequisite, corequisite, number = cells[start]
                if title and units.isdecimal() and ROW_NUMBER.fullmatch(number):
                    fields = [f"درس {title}", f"تعداد واحد {units}"]
                    fields.extend(f"{label} {value}" for label, value in (
                        ("پیش‌نیاز", prerequisite), ("هم‌نیاز", corequisite)
                    ) if value)
                    if category:
                        fields.append(f"دسته {category}")
                    text = "؛ ".join(fields) + ". " + text
                    structured += 1
            paragraphs.append(text)
            for heading in CATEGORY.finditer(text):
                category = heading[1]
        top = y1
    paragraphs.append(text_in(page, pymupdf.Rect(page.rect.x0, top, page.rect.x1, page.rect.y1)))
    return "\n\n".join(filter(None, paragraphs)), structured, category
