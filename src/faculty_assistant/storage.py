"""Atomically update documents and their searchable chunks in SQLite."""
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
import os
import sqlite3

from .ingestion import parse


@dataclass(frozen=True)
class Document:
    source: str
    filename: str
    version: int


@dataclass(frozen=True)
class Chunk:
    id: int
    source: str
    filename: str
    version: int
    page: int | None
    text: str


class KnowledgeBase:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path or os.getenv("FACULTY_DB", ".runtime/knowledge.sqlite3"))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS documents (
                    source TEXT PRIMARY KEY, filename TEXT NOT NULL,
                    version INTEGER NOT NULL, active INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS chunks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL REFERENCES documents(source),
                    page INTEGER, text TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS chunks_source ON chunks(source);
            """)

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.path, timeout=10)
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            with conn:
                yield conn
        finally:
            conn.close()

    def documents(self) -> list[Document]:
        with self.connect() as conn:
            return [Document(*row) for row in conn.execute(
                "SELECT source, filename, version FROM documents WHERE active=1 ORDER BY source"
            )]

    def chunks(self) -> list[Chunk]:
        with self.connect() as conn:
            rows = conn.execute("""
                SELECT c.id, d.source, d.filename, d.version, c.page, c.text
                FROM chunks c JOIN documents d USING(source)
                WHERE d.active=1 ORDER BY c.id
            """)
            return [Chunk(*row) for row in rows]

    def put(self, source: str, filename: str, data: bytes,
            *, replace_version: int | None = None) -> Document:
        source = source.strip()
        filename = Path(filename.replace("\\", "/")).name
        if not source or len(source) > 160:
            raise ValueError("نام منبع باید بین ۱ تا ۱۶۰ نویسه باشد.")
        parsed = parse(filename, data)
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT version, active FROM documents WHERE source=?",
                               (source,)).fetchone()
            active_version = row[0] if row and row[1] else None
            if active_version != replace_version:
                raise ValueError("وضعیت سند تغییر کرده است یا منبع از قبل وجود دارد.")
            version = row[0] + 1 if row else 1
            conn.execute("""
                INSERT INTO documents VALUES (?, ?, ?, 1)
                ON CONFLICT(source) DO UPDATE SET
                    filename=excluded.filename, version=excluded.version, active=1
            """, (source, filename, version))
            conn.execute("DELETE FROM chunks WHERE source=?", (source,))
            conn.executemany("INSERT INTO chunks(source, page, text) VALUES (?, ?, ?)",
                             [(source, page, text) for page, text in parsed])
        return Document(source, filename, version)

    def delete(self, source: str, version: int) -> None:
        with self.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            updated = conn.execute("""
                UPDATE documents SET active=0 WHERE source=? AND version=? AND active=1
            """, (source, version))
            if not updated.rowcount:
                raise ValueError("نسخهٔ انتخاب‌شده دیگر فعال نیست.")
            conn.execute("DELETE FROM chunks WHERE source=?", (source,))
