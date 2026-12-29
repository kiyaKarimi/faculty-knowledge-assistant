"""Fixtures for a fictional institution; never seed the normal knowledge base."""
import json
from hashlib import sha256

from .config import ROOT
from .storage import KnowledgeBase, SourceMetadata

STATUS = "synthetic_practice"
CORPUS = ROOT / "data/practice"


def seed_practice(kb: KnowledgeBase) -> int:
    if kb.path.resolve() == (ROOT / ".runtime/knowledge.sqlite3").resolve():
        raise ValueError("Practice fixtures must not be added to the normal database.")
    if any(doc.metadata.source_status != STATUS for doc in kb.documents()):
        raise ValueError("Practice fixtures require an isolated database.")
    versions = {doc.source: doc.version for doc in kb.documents()}
    with kb.connect() as conn:
        hashes = dict(conn.execute("SELECT source, content_sha256 FROM documents WHERE active=1"))
    manifest = json.loads((CORPUS / "manifest.json").read_text(encoding="utf-8"))
    for row in manifest:
        if row.get("synthetic") is not True:
            raise ValueError("Practice source must be marked synthetic.")
        path = CORPUS / row["filename"]
        source = "practice-" + row["id"]
        data = path.read_bytes()
        if hashes.get(source) == sha256(data).hexdigest():
            continue
        metadata = SourceMetadata(
            institution="دانشگاه نمونه", faculty="دانشکده فرضی آموزش‌یار",
            source_kind=row["kind"], source_status=STATUS,
            degree="تحصیلات تکمیلی" if row["kind"] == "schedule" else "",
            term="۱۴۰۵–۱۴۰۶، نیمسال اول" if row["kind"] == "schedule" else "",
            permission_note="سند ساختگی صرفاً برای تمرین؛ فاقد اعتبار دانشگاهی.",
        )
        kb.put(source, path.name, data, metadata=metadata, replace_version=versions.get(source))
    return len(kb.documents())
