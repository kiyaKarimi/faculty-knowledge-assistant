"""Sample PDF pages reproducibly and save rendered pages for manual inspection."""
import argparse
import json
from pathlib import Path
import random

import pymupdf

from faculty_assistant.ingestion import page_flags


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=1405)
    parser.add_argument("--count", type=int, default=10)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    population = []
    for path in sorted(args.pdf):
        with pymupdf.open(path) as doc:
            population.extend((path, index) for index in range(len(doc)))
    selected = sorted(random.Random(args.seed).sample(population, args.count))
    checks = []
    for path, index in selected:
        with pymupdf.open(path) as doc:
            page = doc[index]
            text = page.get_text()
            stem = f"{path.stem}-p{index + 1:02d}"
            page.get_pixmap(dpi=108).save(args.out / f"{stem}.png")
            (args.out / f"{stem}.txt").write_text(text, encoding="utf-8")
            checks.append({"file": path.name, "page": index + 1, "chars": len(text),
                           "flags": page_flags(text)})
    print(json.dumps(checks, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
