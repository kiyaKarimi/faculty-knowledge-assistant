"""Stage evidence from the pinned UT timetable, with cell-level validation."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path

import pymupdf

from faculty_assistant.timetable_pdf import PINNED, URL, extract_schedule_page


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
            rows, exceptions = extract_schedule_page(page)
            lines = [sentence for _, _, _, sentence, _ in rows]
            overhang = [f"row {number}, {code}/{section}: {item}"
                        for number, code, section, _, crossed in rows for item in crossed]
            identifiers.update((code, section) for _, code, section, _, _ in rows)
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
            details.append((index, len(lines), overhang, exceptions))
    with (args.out / "manifest.csv").open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(manifest)
    print(f"Pages: {len(details)}")
    print(f"Staged rows, including repeated track rows: {retained}")
    print(f"Distinct code–section pairs: {len(identifiers)}")
    for number, count, overhang, exceptions in details:
        print(f"Page {number}: {count} staged rows, {len(overhang)} cell-overhang warnings, "
              f"{len(exceptions)} unresolved fields or omitted rows")
        for warning in overhang:
            print(f"  {warning}")
        for exception in exceptions:
            print(f"  {exception}")


if __name__ == "__main__":
    main()
