"""Load the verified trial corpus from its UTF-8 manifest."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path

from .config import ROOT
from .storage import KnowledgeBase, SourceMetadata


def seed_pilot(kb: KnowledgeBase, manifest: Path = ROOT / "data/manifest.csv") -> None:
    with manifest.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    root = manifest.parent / "pilot"
    documents = []
    for row in rows:
        path = root / Path(row["filename"]).name
        body = path.read_bytes()
        if sha256(body).hexdigest() != row["sha256"]:
            raise ValueError(f"Manifest checksum mismatch: {path.name}")
        is_academic = row["doc_type"] in {"schedule", "curriculum", "regulation"}
        metadata = SourceMetadata(
            institution="دانشگاه تهران" if is_academic else "",
            faculty="مهندسی برق و کامپیوتر" if is_academic else "",
            degree=row["degree_level"], entry_years=row["entry_years"], term=row["term"],
            source_url=row["source_url"], source_kind=row["doc_type"],
            source_status=row["source_status"], permission_note=row["permission_note"],
            source_page=int(row["source_page"]) if row["source_page"] else None,
            source_version_date=row["source_version_date"],
        )
        documents.append((row["doc_key"], path.name, body, metadata))

    present = {doc.source for doc in kb.documents()}
    for key, name, body, metadata in documents:
        if key not in present:
            kb.put(key, name, body, metadata=metadata)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", help="Path to the SQLite knowledge base")
    parser.add_argument("--manifest", type=Path, action="append", help="Load a manifest. Repeat to combine staged sources.")
    args = parser.parse_args()
    kb = KnowledgeBase(args.db)
    for manifest in args.manifest or [ROOT / "data/manifest.csv"]:
        seed_pilot(kb, manifest)
    for document in kb.documents():
        print(f"{document.source}: {document.filename}")


if __name__ == "__main__":
    main()
