"""Load explicitly fictional sample documents for local demonstration."""
import argparse
from pathlib import Path

from .storage import KnowledgeBase

ROOT = Path(__file__).resolve().parents[2]
SOURCES = {"درس‌ها و استادان": "courses.md", "برنامهٔ کلاس‌ها": "schedule.txt",
           "آیین‌نامهٔ آموزشی": "regulations.md"}


def seed(kb: KnowledgeBase, directory: Path = ROOT / "data/demo") -> None:
    present = {doc.source for doc in kb.documents()}
    for source, filename in SOURCES.items():
        if source not in present:
            kb.put(source, filename, (directory / filename).read_bytes())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", help="Path to the demo SQLite database")
    args = parser.parse_args()
    kb = KnowledgeBase(args.db)
    seed(kb)
    for doc in kb.documents():
        print(f"{doc.source}: {doc.filename} (v{doc.version})")


if __name__ == "__main__":
    main()
