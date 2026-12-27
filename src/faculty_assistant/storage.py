"""Atomically update documents and their searchable chunks in SQLite."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from .config import Settings, database_path, load_settings
from .ingestion import CURRICULUM_SNAPSHOT, parse
from .timetable_pdf import SNAPSHOTS


@dataclass(frozen=True)
class SourceMetadata:
    institution: str = ""
    faculty: str = ""
    degree: str = ""
    entry_years: str = ""
    term: str = ""
    source_url: str = ""
    source_kind: str = ""
    source_status: str = ""
    permission_note: str = ""
    source_page: int | None = None
    source_version_date: str = ""


@dataclass(frozen=True)
class Document:
    source: str
    filename: str
    version: int
    metadata: SourceMetadata = SourceMetadata()


@dataclass(frozen=True)
class Chunk:
    id: int
    source: str
    filename: str
    version: int
    page: int | None
    text: str
    metadata: SourceMetadata = SourceMetadata()


class KnowledgeBase:
    def __init__(self, path: str | Path | None = None, *, settings: Settings | None = None):
        self.settings = settings or load_settings()
        self.path = Path(path) if path is not None else database_path(self.settings)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    source TEXT PRIMARY KEY, filename TEXT NOT NULL, version INTEGER NOT NULL,
                    active INTEGER NOT NULL, metadata TEXT NOT NULL DEFAULT '{}'
                )
            """)
            columns = {row[1] for row in conn.execute("PRAGMA table_info(documents)")}
            if "metadata" not in columns:
                conn.execute("ALTER TABLE documents ADD COLUMN metadata TEXT NOT NULL DEFAULT '{}'")
            if "content_sha256" not in columns:
                conn.execute("ALTER TABLE documents ADD COLUMN content_sha256 TEXT")
            conn.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS unique_active_content
                ON documents(content_sha256) WHERE active=1 AND content_sha256 IS NOT NULL
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL REFERENCES documents(source), page INTEGER, text TEXT NOT NULL
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS chunks_source ON chunks(source)")
            # Replaced versions stay readable for explicit version questions, never for ordinary search.
            conn.execute("""
                CREATE TABLE IF NOT EXISTS archived_chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, version INTEGER NOT NULL,
                    filename TEXT NOT NULL, metadata TEXT NOT NULL, page INTEGER, text TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS index_state (
                    id INTEGER PRIMARY KEY CHECK(id=1), revision INTEGER NOT NULL
                )
            """)
            conn.execute("INSERT OR IGNORE INTO index_state VALUES (1, 0)")

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=self.settings.database_timeout)
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            with conn:
                yield conn
        finally:
            conn.close()

    def documents(self) -> list[Document]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT source, filename, version, metadata FROM documents WHERE active=1 ORDER BY source"
            )
            return [Document(*row[:-1], SourceMetadata(**json.loads(row[-1]))) for row in rows]

    def _revision(self, conn: sqlite3.Connection) -> int:
        return conn.execute("SELECT revision FROM index_state WHERE id=1").fetchone()[0]

    def index_revision(self) -> int:
        with self.connect() as conn:
            return self._revision(conn)

    def snapshot(self) -> tuple[int, list[Chunk]]:
        with self.connect() as conn:
            conn.execute("BEGIN")
            revision = self._revision(conn)
            rows = conn.execute("""
                SELECT c.id, d.source, d.filename, d.version, c.page, c.text, d.metadata
                FROM chunks c JOIN documents d USING(source)
                WHERE d.active=1 ORDER BY c.id
            """)
            return revision, [Chunk(*row[:-1], SourceMetadata(**json.loads(row[-1]))) for row in rows]

    def chunks(self) -> list[Chunk]:
        return self.snapshot()[1]

    def version_snapshot(self, number: int | None) -> tuple[int, list[Chunk]]:
        """Chunks of version `number`, or of the version before the active one when it is None."""
        with self.connect() as conn:
            conn.execute("BEGIN")
            revision = self._revision(conn)
            rows = conn.execute("""
                SELECT -a.id, a.source, a.filename, a.version, a.page, a.text, a.metadata
                FROM archived_chunks a JOIN documents d USING(source)
                WHERE d.active=1 AND a.version = COALESCE(
                    ?, (SELECT MAX(version) FROM archived_chunks b WHERE b.source=a.source))
                ORDER BY a.id
            """, (number,)).fetchall()
            archived = [Chunk(*row[:-1], SourceMetadata(**json.loads(row[-1]))) for row in rows]
        if number is None:
            return revision, archived
        active_revision, active = self.snapshot()
        if active_revision != revision:
            return self.version_snapshot(number)
        return revision, archived + [chunk for chunk in active if chunk.version == number]

    def archived_versions(self) -> dict[str, list[int]]:
        with self.connect() as conn:
            versions = {}
            for source, version in conn.execute(
                    "SELECT DISTINCT source, version FROM archived_chunks ORDER BY source, version"):
                versions.setdefault(source, []).append(version)
            return versions

    def put(self, source: str, filename: str, data: bytes,
            *, replace_version: int | None = None, metadata: SourceMetadata | None = None,
            warnings: list[str] | None = None) -> Document:
        source = source.strip()
        filename = Path(filename.replace("\\", "/")).name
        if not source or len(source) > self.settings.max_source_chars:
            raise ValueError(f"طول نام منبع باید بین ۱ تا {self.settings.max_source_chars} نویسه باشد.")
        digest = sha256(data).hexdigest()
        parsed = parse(filename, data, self.settings, warnings=warnings,
                       source_kind=metadata.source_kind if metadata else "")
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT version, active, metadata FROM documents WHERE source=?",
                               (source,)).fetchone()
            active_version = row[0] if row and row[1] else None
            if active_version != replace_version:
                raise ValueError("وضعیت سند تغییر کرده است یا منبع از قبل وجود دارد.")
            duplicate = conn.execute(
                "SELECT source FROM documents WHERE active=1 AND content_sha256=?",
                (digest,),
            ).fetchone()
            if duplicate:
                same_document = duplicate[0] == source
                current = conn.execute(
                    "SELECT page, text FROM chunks WHERE source=? ORDER BY id", (source,),
                ).fetchall() if same_document else []
                source_page = json.loads(row[2]).get("source_page") if same_document else None
                refreshed = [(page if page is not None else source_page, text) for page, text in parsed]
                if not same_document or current == refreshed:
                    raise ValueError(f"این فایل قبلاً با نام «{duplicate[0]}» در پایگاه دانش فعال شده است.")
            version = row[0] + 1 if row else 1
            if active_version:
                conn.execute("""
                    INSERT INTO archived_chunks(source, version, filename, metadata, page, text)
                    SELECT c.source, d.version, d.filename, d.metadata, c.page, c.text
                    FROM chunks c JOIN documents d USING(source) WHERE c.source=? ORDER BY c.id
                """, (source,))
            if metadata is None and digest in SNAPSHOTS and Path(filename).suffix.lower() == ".pdf":
                url, term, version_date = SNAPSHOTS[digest]
                metadata = SourceMetadata(
                    institution="دانشگاه تهران", faculty="مهندسی برق و کامپیوتر",
                    degree="تحصیلات تکمیلی", term=term,
                    source_url=url, source_kind="schedule", source_status="staged_mirror",
                    source_version_date=version_date,
                    permission_note="Derived academic facts from a public mirror.",
                )
            if metadata is None and digest == CURRICULUM_SNAPSHOT and Path(filename).suffix.lower() == ".pdf":
                metadata = SourceMetadata(
                    institution="دانشگاه تهران", faculty="مهندسی برق و کامپیوتر",
                    degree="کارشناسی ارشد", source_kind="curriculum", source_status="staged_mirror",
                    source_url="https://github.com/Mohammad-Khoshroo/UT-PLAN/blob/main/curriculums/CA-MSc-Curriculum-402.pdf",
                    permission_note="Text extracted from a public mirror. Approval and entry years unverified.",
                )
            if metadata is None:
                metadata = SourceMetadata(**json.loads(row[2])) if active_version else SourceMetadata()
                if metadata.source_status == "operator_supplied":
                    metadata = SourceMetadata()
                elif metadata.source_url or metadata.source_page is not None or metadata.source_version_date:
                    metadata = replace(
                        metadata, source_url="", source_page=None, source_version_date="",
                        source_status="unverified_replacement", permission_note="",
                    )
            conn.execute("""
                INSERT INTO documents(source, filename, version, active, metadata, content_sha256)
                VALUES (?, ?, ?, 1, ?, ?)
                ON CONFLICT(source) DO UPDATE SET filename=excluded.filename, version=excluded.version,
                    active=1, metadata=excluded.metadata, content_sha256=excluded.content_sha256
            """, (source, filename, version, json.dumps(asdict(metadata), ensure_ascii=False), digest))
            conn.execute("DELETE FROM chunks WHERE source=?", (source,))
            conn.executemany("INSERT INTO chunks(source, page, text) VALUES (?, ?, ?)",
                             [(source, page if page is not None else metadata.source_page, text)
                              for page, text in parsed])
            conn.execute("UPDATE index_state SET revision=revision+1 WHERE id=1")
        return Document(source, filename, version, metadata)

    def delete(self, source: str, version: int) -> None:
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            updated = conn.execute("""
                UPDATE documents SET active=0, metadata='{}', content_sha256=NULL WHERE source=? AND version=? AND active=1
            """, (source, version))
            if not updated.rowcount:
                raise ValueError("نسخهٔ انتخاب‌شده دیگر فعال نیست.")
            conn.execute("DELETE FROM chunks WHERE source=?", (source,))
            # Deletion removes the document's text entirely, history included.
            conn.execute("DELETE FROM archived_chunks WHERE source=?", (source,))
            conn.execute("UPDATE index_state SET revision=revision+1 WHERE id=1")
