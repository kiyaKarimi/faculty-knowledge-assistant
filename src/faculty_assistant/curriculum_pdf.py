"""Read the development pages of the university curriculum directly from PDF."""
from collections import defaultdict
import re
import unicodedata

import pymupdf

from .text import VARIANTS

DEVELOPMENT_PAGES = (3, 11, 12)
# Relative left-to-right edges of the prerequisite, units, title and row-number
# columns in the required-course and elective tables of this PDF edition.
REQUIRED_COLUMN_EDGES = (0, 0.126, 0.215, 0.676, 0.754, 0.923, 1)
ELECTIVE_COLUMN_EDGES = (0, 0.051, 0.112, 0.772, 0.833, 0.935, 1)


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


def extract_curriculum_page(page):
    """Keep actual row text with the heading and notes on their original page."""
    tables = sorted(page.find_tables().tables, key=lambda table: table.bbox[1])
    borders = [item[1] for drawing in page.get_drawings() for item in drawing["items"]
               if item[0] == "re" and item[1].height <= 2 and item[1].width >= 3]
    paragraphs = []
    top = page.rect.y0
    for table in tables:
        x0, y0, x1, y1 = table.bbox
        if y0 > top:
            paragraphs.append(text_in(page, pymupdf.Rect(page.rect.x0, top, page.rect.x1, y0)))
        bounds = row_boundaries(table.bbox, borders)
        for start, end in zip(bounds, bounds[1:]):
            text = text_in(page, pymupdf.Rect(x0 - 1, start - 0.5, x1 + 1, end + 0.5))
            # The printed title/units/prerequisite cells are identifiable in this edition.
            # Add explicit labels only when the row and its distinct cells can be read.
            if page.number + 1 in (11, 12) and re.match(r"^\d+\s*\.", text):
                fractions = ELECTIVE_COLUMN_EDGES if page.number + 1 == 12 and y0 > 200 else REQUIRED_COLUMN_EDGES
                cuts = [x0 + (x1 - x0) * fraction for fraction in fractions]
                def cell(left, right):
                    return text_in(page, pymupdf.Rect(cuts[left] - 0.5, start - 0.5, cuts[right] + 0.5, end + 0.5))
                title, units, prerequisite, corequisite = cell(4, 5), cell(3, 4), cell(1, 2), cell(0, 1)
                if title and units.isdigit():
                    fields = [f"درس {title}", f"تعداد واحد {units}"]
                    fields.extend(f"{label} {value}" for label, value in (
                        ("پیش‌نیاز", prerequisite), ("هم‌نیاز", corequisite)
                    ) if value)
                    text = "؛ ".join(fields) + ". " + text
            paragraphs.append(text)
        top = y1
    paragraphs.append(text_in(page, pymupdf.Rect(page.rect.x0, top, page.rect.x1, page.rect.y1)))
    return "\n\n".join(filter(None, paragraphs))
