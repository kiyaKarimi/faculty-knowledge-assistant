"""Extract compatible timetables by PDF cell coordinates and verified headers."""
import re
import unicodedata

import pymupdf
from bidi.algorithm import get_display

from .text import VARIANTS

PINNED = "ecda4f8bdf230c9f03a36fb47b7572cbd975fd34017a68736b20a1bf7b8df51f"
DAYS = ("چهارشنبه", "سه‌شنبه", "دوشنبه", "یکشنبه", "شنبه")
URL = "https://github.com/Mohammad-Khoshroo/UT-PLAN/blob/main/official-semester-course-schedules/master%201405-06-1.pdf"
SNAPSHOTS = {
    PINNED: (URL, "۱۴۰۵–۱۴۰۶، نیمسال اول", "۱۴۰۵/۰۶/۰۴"),
    "559f16fe3a3e961f02356a0bdca2e46a1c49c2bb617cf9a4e20c15883f7b83a5": (
        URL.replace("1405-06-1", "1404-05-1"), "۱۴۰۴–۱۴۰۵، نیمسال اول", "۱۴۰۴/۰۷/۱۴",
    ),
    "63e5ff2b0dd1fd1236277a15c8728751335d80f053598fda799251f4c04b8f3d": (
        URL.replace("1405-06-1", "1404-05-2"), "۱۴۰۴–۱۴۰۵، نیمسال دوم", "۱۴۰۴/۱۱/۲۴",
    ),
}
CLOCK = re.compile(r"(?:[01]?\d|2[0-3]):[0-5]\d")


def normalize(value):
    text = unicodedata.normalize("NFKC", value).translate(VARIANTS)
    return " ".join("".join(c for c in text if unicodedata.category(c) != "Cf").split())


def row_sentence(cells, note_label):
    note, exam, track, room = cells[:4]
    instructor, units, section, code, title = cells[-5:]
    flags = []
    if not title:
        flags.append("missing title")
    meetings = []
    for day, end, start in zip(DAYS, cells[4:14:2], cells[5:14:2]):
        if not (start or end):
            continue
        if not (CLOCK.fullmatch(start) and CLOCK.fullmatch(end)):
            flags.append(f"{day}: time pair {start!r}, {end!r}")
            continue
        if start.zfill(5) >= end.zfill(5):
            flags.append(f"{day}: end not after start {start!r}, {end!r}")
            continue
        meetings.append(f"{day} از {start.zfill(5)} تا {end.zfill(5)}")
    fields = [f"درس {title or 'عنوان نامشخص'} با کد درس {code} و گروه {section or 'در سند مشخص نشده'}"]
    for label, value in (("گرایش", track), ("واحد", units), ("مدرس", instructor), ("کلاس", room),
                         ("زمان", "، ".join(meetings)), ("امتحان طبق جدول", exam),
                         (note_label, note)):
        if value:
            fields.append(f"{label} {value}")
    return "؛ ".join(fields) + ".", flags


def glyph_center(glyph):
    x0, y0, x1, y1 = glyph["bbox"]
    return (x0 + x1) / 2, (y0 + y1) / 2


def cell_text(glyphs):
    lines = []
    for glyph in sorted(glyphs, key=lambda g: g["origin"][1]):
        baseline = glyph["origin"][1]
        if not lines or baseline - lines[-1][0] > 1.5:
            lines.append((baseline, []))
        lines[-1][1].append(glyph)
    result = []
    for _, line in lines:
        # Keep spaces between their neighbours even when the PDF assigns a space
        # and a Persian letter the same horizontal origin.
        positioned = []
        for i, glyph in enumerate(line):
            x = glyph_center(glyph)[0]
            if glyph["c"].isspace() and 0 < i < len(line) - 1:
                left, right = line[i - 1], line[i + 1]
                adjacent = {unicodedata.bidirectional(c["c"]) for c in (left, right)}
                if adjacent <= {"AL", "R"} or adjacent <= {"EN", "AN", "L"}:
                    x = (glyph_center(left)[0] + glyph_center(right)[0]) / 2
            positioned.append((x, i, glyph))
        visual = []
        previous = None
        for _, _, glyph in sorted(positioned):
            if previous and glyph["bbox"][0] - previous["bbox"][2] > 1.5:
                visual.append(" ")
            visual.append(glyph["c"])
            previous = glyph
        text = "".join(visual).strip()
        # A wrap can leave just the mirrored bracket and a number on the final
        # line. Such a line inherits RTL when it closes the previous phrase.
        continuation = (
            re.fullmatch(r"\(\s*\d+", text)
            and sum(part.count("(") - part.count(")") for part in result) > 0
            and any(unicodedata.bidirectional(c) in {"R", "AL"} for part in result for c in part)
        )
        if continuation or any(unicodedata.bidirectional(c) in {"R", "AL"} for c in text):
            text = get_display(text, base_dir="R")
        result.append(normalize(text))
    return " ".join(result).strip()


def exam_text(value):
    match = re.fullmatch(r"(صبح|عصر)\s*(\d{2}/\d{2}/\d{2})", value)
    if match:
        return f"{match[2]} {match[1]}"
    return value


def page_glyphs(page):
    return [g for block in page.get_text("rawdict")["blocks"]
            for line in block.get("lines", []) for span in line["spans"] for g in span["chars"]]


def header_at_column(table, glyphs, column, *, last_column=None, top=1, bottom=3):
    # The PDF merges some header cells across columns. Use the body column's
    # horizontal bounds to read its own portion of the header.
    rect = next((row.cells[column] for row in table.rows[3:] if row.cells[column]), None)
    if rect is None:
        return ""
    x0, _, x1, _ = rect
    if last_column is not None:
        right = next((row.cells[last_column] for row in table.rows[3:] if row.cells[last_column]), None)
        if right is None:
            return ""
        x1 = right[2]
    y0, y1 = table.rows[top].bbox[1], table.rows[bottom].bbox[1]
    header_glyphs = []
    for glyph in glyphs:
        x, y = glyph_center(glyph)
        if x0 <= x < x1 and y0 <= y < y1:
            header_glyphs.append(glyph)
    return cell_text(header_glyphs)


def note_column_label(table, glyphs):
    heading = header_at_column(table, glyphs, 0)
    if heading == "توضیحات":
        return heading
    if "نیاز" in heading:
        return "یادداشت ستون پیش‌نیاز و هم‌نیاز"
    return "یادداشت جدول"


def rows_for_page(page, *, table=None, glyphs=None):
    if table is None:
        table, = page.find_tables().tables
    if table.col_count != 19:
        raise ValueError(f"Unexpected timetable layout on page {page.number + 1}")
    if glyphs is None:
        glyphs = page_glyphs(page)
    cells = [(number, column, rect) for number, row in enumerate(table.rows[3:], start=4)
             for column, rect in enumerate(row.cells) if rect]
    assigned = {(number, column): [] for number, column, _ in cells}
    spills = {}
    for glyph in glyphs:
        x, y = glyph_center(glyph)
        for number, column, rect in cells:
            x0, y0, x1, y1 = rect
            if x0 <= x < x1 and y0 <= y < y1:
                assigned[number, column].append(glyph)
                gx0, gy0, gx1, gy1 = glyph["bbox"]
                if not glyph["c"].isspace() and (gx0 < x0 or gy0 < y0 or gx1 > x1 or gy1 > y1):
                    by_col = spills.setdefault(number, {})
                    by_col[column] = by_col.get(column, 0) + 1
                break
    for number in range(4, table.row_count + 1):
        values = [cell_text(assigned.get((number, column), [])) for column in range(19)]
        values[1] = exam_text(values[1])
        if any(values):
            overhang = [f"column {column + 1}: {count} glyph bounding boxes cross the cell boundary"
                        for column, count in sorted(spills.get(number, {}).items())]
            yield number, values, overhang



def extract_schedule_page(page):
    """Return row sentences and extraction observations for a compatible layout."""
    tables = [t for t in page.find_tables().tables if t.col_count == 19 and t.row_count >= 4]
    if len(tables) != 1:
        raise ValueError(f"Unexpected timetable layout on page {page.number + 1}")
    table, = tables
    glyphs = page_glyphs(page)
    headings = {1: "تاریخ امتحان", 2: "گرایش", 3: "کلاس", 14: "مدرس",
                15: "واحد", 16: "گروه", 17: "شماره درس", 18: "نام درس"}
    if any(header_at_column(table, glyphs, column) != label for column, label in headings.items()):
        raise ValueError(f"Unexpected timetable column headings on page {page.number + 1}")
    for column, day in zip(range(4, 14, 2), DAYS):
        if (header_at_column(table, glyphs, column, last_column=column + 1, bottom=2) != day.replace("\u200c", " ")
                or header_at_column(table, glyphs, column, top=2) != "پایان"
                or header_at_column(table, glyphs, column + 1, top=2) != "شروع"):
            raise ValueError(f"Unexpected weekday columns on page {page.number + 1}")
    label = note_column_label(table, glyphs)
    issues = ["note column heading not recognized"] if label == "یادداشت جدول" else []
    rows = []
    for number, cells, crossed in rows_for_page(page, table=table, glyphs=glyphs):
        code, section = cells[17], cells[16]
        if not re.fullmatch(r"[0-9]{7,9}", code):
            issues.append(f"row {number}: missing or malformed identifier")
            continue
        sentence, flags = row_sentence(cells, label)
        issues.extend(f"row {number}, {code}/{section}: {flag}" for flag in flags)
        rows.append((number, code, section, sentence, crossed))
    return rows, issues
