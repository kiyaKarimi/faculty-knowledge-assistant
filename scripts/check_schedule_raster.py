"""Independently OCR the rendered timetable cells and write a review worksheet."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import csv
import io
from hashlib import sha256
from pathlib import Path
import subprocess
import unicodedata

import pymupdf
from PIL import Image

from faculty_assistant.timetable_pdf import PINNED, normalize, rows_for_page

FIELDS = {18: "title", 14: "instructor", 0: "note"}
DPI = 290
MARGIN = 16


def compact(text):
    return "".join(c for c in normalize(text) if c.isalnum() and unicodedata.category(c) != "Mn")


def compare_page(page_index, *, path, tessdata, output):
    with pymupdf.open(path) as document:
        page = document[page_index]
        cells, = page.find_tables().tables
        extracted = {number: values for number, values, _ in rows_for_page(page)}
        crops = []
        for number, values in extracted.items():
            for column, field in FIELDS.items():
                rect = cells.rows[number - 1].cells[column]
                if not rect:
                    raise ValueError(f"No {field} cell on page {page_index + 1}, row {number}")
                x0, y0, x1, y1 = rect
                clip = pymupdf.Rect(x0 + 1.05, y0 + 1.05, x1 - 1.05, y1 - 1.05)
                raster = page.get_pixmap(dpi=DPI, colorspace=pymupdf.csGRAY, clip=clip)
                image = Image.frombytes("L", (raster.width, raster.height), raster.samples)
                crops.append((image, number, field, values[17], values[16], values[column]))
    width = max(item[0].width for item in crops) + MARGIN * 2
    height = sum(item[0].height + MARGIN * 2 for item in crops)
    strip = Image.new("L", (width, height), 255)
    bounds = []
    top = 0
    for image, *_ in crops:
        strip.paste(image, (width - image.width - MARGIN, top + MARGIN))
        top += image.height + MARGIN * 2
        bounds.append(top)
    image_path = output / f"ocr-page-{page_index + 1:02}.png"
    strip.save(image_path, dpi=(DPI, DPI))
    ocr = subprocess.run(
        ["tesseract", str(image_path), "stdout", "--tessdata-dir", str(tessdata),
         "-l", "fas", "--psm", "6", "-c", "tessedit_create_tsv=1"],
        check=True, capture_output=True, encoding="utf-8",
    ).stdout
    cells_ocr = [[] for _ in crops]
    for word in csv.DictReader(ocr.splitlines(), delimiter="\t"):
        if word["level"] != "5" or not word["text"].strip():
            continue
        center = int(word["top"]) + int(word["height"]) / 2
        for index, end in enumerate(bounds):
            if center < end:
                cells_ocr[index].append(word["text"])
                break
    results = []
    for (image, number, field, code, section, extracted_text), words in zip(crops, cells_ocr, strict=True):
        observed = " ".join(words)
        a, b = compact(extracted_text), compact(observed)
        status = "both_empty" if not a and not b else "agrees" if a == b else "review"
        isolated = ""
        if status == "review":
            canvas = Image.new("L", (image.width + MARGIN * 4, image.height + MARGIN * 4), 255)
            canvas.paste(image, (MARGIN * 2, MARGIN * 2))
            buffer = io.BytesIO()
            canvas.save(buffer, format="PNG", dpi=(DPI, DPI))
            recognized = subprocess.run(
                ["tesseract", "stdin", "stdout", "--tessdata-dir", str(tessdata),
                 "-l", "fas", "--psm", "6"],
                input=buffer.getvalue(), capture_output=True, check=True,
            ).stdout
            isolated = " ".join(recognized.decode("utf-8").split())
            if a and a == compact(isolated):
                status = "agrees_isolated"
        results.append((page_index + 1, number, code, section, field, extracted_text, observed, isolated, status))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schedule", type=Path)
    parser.add_argument("--tessdata", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if sha256(args.schedule.read_bytes()).hexdigest() != PINNED:
        parser.error("The PDF does not match the reviewed timetable snapshot.")
    args.out.mkdir(exist_ok=True, parents=True)
    with pymupdf.open(args.schedule) as doc:
        page_count = len(doc)
    check = partial(compare_page, path=args.schedule, tessdata=args.tessdata, output=args.out)
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(check, range(page_count)))
    with (args.out / "raster-worksheet.tsv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(("page", "row", "code", "section", "field", "candidate", "ocr_strip", "ocr_isolated", "status"))
        writer.writerows(row for page in results for row in page)
    for page in results:
        counts = {key: sum(row[-1] == key for row in page) for key in ("agrees", "agrees_isolated", "both_empty", "review")}
        print(f"Page {page[0][0]}: {counts}")


if __name__ == "__main__":
    main()
