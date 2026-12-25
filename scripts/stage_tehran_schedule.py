"""Stage evidence from the pinned UT timetable, with cell-level validation."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import re
import unicodedata

import pymupdf

from faculty_assistant.retrieval import VARIANTS

PINNED = "ecda4f8bdf230c9f03a36fb47b7572cbd975fd34017a68736b20a1bf7b8df51f"
DAYS = ("چهارشنبه", "سه‌شنبه", "دوشنبه", "یکشنبه", "شنبه")
URL = "https://github.com/Mohammad-Khoshroo/UT-PLAN/blob/main/official-semester-course-schedules/master%201405-06-1.pdf"
CLOCK = re.compile(r"(?:[01]?\d|2[0-3]):[0-5]\d")


def normalize(value):
    text = unicodedata.normalize("NFKC", value).translate(VARIANTS)
    return " ".join("".join(c for c in text if unicodedata.category(c) != "Cf").split())


def row_sentence(cells):
    note, exam, track, room = cells[:4]
    instructor, units, section, code, title = cells[-5:]
    # Preserve parenthetical text alongside the course label.
    title, separator, extra = title.partition("(")
    title = title.strip()
    flags = []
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
    fields = [f"درس {title} با کد درس {code} و گروه {section or 'در سند مشخص نشده'}"]
    for label, value in (("گرایش", track), ("واحد", units), ("مدرس", instructor), ("کلاس", room),
                         ("زمان", "، ".join(meetings)), ("امتحان طبق جدول", exam),
                         ("یادداشت پیش‌نیاز یا هم‌نیاز طبق جدول", note)):
        if value:
            fields.append(f"{label} {value}")
    if separator:
        fields.append(f"ادامه عنوان یا یادداشت منبع ({extra}")
    return "؛ ".join(fields) + ".", flags


def clock_from_positions(characters, rect):
    ordered = []
    x0, y0, x1, y1 = rect
    for char in characters:
        x, y = char["origin"]
        if x0 <= x < x1 and y0 <= y < y1:
            ordered.append((x, y, char["c"]))
    if not ordered or max(y for _, y, _ in ordered) - min(y for _, y, _ in ordered) > 2:
        return None
    candidate = normalize("".join(c for _, _, c in sorted(ordered))).replace(" ", "")
    return candidate if CLOCK.fullmatch(candidate) else None


def rows_for_page(page):
    table, = page.find_tables().tables
    if table.col_count != 19:
        raise ValueError(f"Unexpected timetable layout on page {page.number + 1}")
    textpage = page.get_textpage()
    characters = [c for block in textpage.extractRAWDICT()["blocks"]
                  for line in block.get("lines", []) for span in line["spans"] for c in span["chars"]]
    for number, row in enumerate(table.rows[3:], start=4):
        cells = [normalize(page.get_textbox(rect, textpage=textpage)) if rect else "" for rect in row.cells]
        corrected = []
        for column in range(4, 14):
            if cells[column] and not CLOCK.fullmatch(cells[column]):
                recovered = clock_from_positions(characters, row.cells[column])
                if recovered:
                    corrected.append(f"column {column + 1}: {cells[column]!r} -> {recovered!r}")
                    cells[column] = recovered
        if any(cells):
            yield number, cells, corrected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schedule", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if sha256(args.schedule.read_bytes()).hexdigest() != PINNED:
        parser.error("The PDF does not match the reviewed timetable snapshot.")
    root = args.out / "pilot"
    root.mkdir(exist_ok=True, parents=True)
    fieldnames = (
        "doc_key title source_url retrieved_at publisher doc_type degree_level entry_years effective_from "
        "version sha256 permission_note is_synthetic filename term source_page source_version_date source_status"
    ).split()
    manifest = []
    details = []
    identifiers = set()
    retained = 0
    with pymupdf.open(args.schedule) as document:
        for index, page in enumerate(document, start=1):
            lines = []
            exceptions = []
            corrections = []
            for number, cells, corrected in rows_for_page(page):
                code, section = cells[17], cells[16]
                if not re.fullmatch(r"[0-9]{7,9}", code) or not cells[18]:
                    exceptions.append(f"row {number}: missing or malformed identifier/title")
                    continue
                sentence, flags = row_sentence(cells)
                lines.append(sentence)
                corrections.extend(f"row {number}, {code}/{section}: {item}" for item in corrected)
                identifiers.add((code, section))
                exceptions.extend(f"row {number}, {code}/{section}: {flag}" for flag in flags)
            key = f"ut-4051-stage-p{index:02}"
            name = f"{key}.md"
            body = ("\n\n".join(lines) + "\n").encode("utf-8")
            (root / name).write_bytes(body)
            retained += len(lines)
            manifest.append(dict(
                doc_key=key, title=f"پیش‌نویس برنامهٔ تحصیلات تکمیلی، صفحهٔ {index}",
                source_url=URL, publisher="دانشکدهٔ مهندسی برق و کامپیوتر، آینهٔ UT-PLAN",
                doc_type="schedule", degree_level="تحصیلات تکمیلی", version=1,
                sha256=sha256(body).hexdigest(),
                permission_note="Derived academic facts from a public mirror; full PDF not redistributed.",
                is_synthetic="false", filename=name, term="۱۴۰۵–۱۴۰۶، نیمسال اول",
                source_page=index, source_version_date="۱۴۰۵/۰۶/۰۴", source_status="staged_mirror",
            ))
            details.append((index, len(lines), corrections, exceptions))
    with (args.out / "manifest.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(manifest)
    print(f"Pages: {len(details)}")
    print(f"Staged rows, including repeated track rows: {retained}")
    print(f"Distinct code–section pairs: {len(identifiers)}")
    for number, count, corrections, exceptions in details:
        print(f"Page {number}: {count} staged rows, {len(corrections)} reading-order corrections, "
              f"{len(exceptions)} unresolved fields or omitted rows")
        for correction in corrections:
            print(f"  {correction}")
        for exception in exceptions:
            print(f"  {exception}")


if __name__ == "__main__":
    main()
