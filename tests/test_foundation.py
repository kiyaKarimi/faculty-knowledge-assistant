from dataclasses import replace
import sqlite3

import pytest
import yaml

from faculty_assistant import config
from faculty_assistant.answering import answer
from faculty_assistant.storage import KnowledgeBase, SourceMetadata


def test_yaml_controls_the_default_retriever_and_question_limit(tmp_path, monkeypatch):
    settings_file = tmp_path / "custom.yaml"
    defaults = yaml.safe_load((config.ROOT / "configs/default.yaml").read_text())
    settings_file.write_text(yaml.safe_dump({
        **defaults, "retrieval_method": "char3", "retrieval_limit": 1, "max_question_chars": 16
    }))
    monkeypatch.setenv("FACULTY_CONFIG", str(settings_file))
    kb = KnowledgeBase(tmp_path / "kb.sqlite3")
    kb.put("آموزش", "rules.txt", "مهلت اعتراض نمره تا ۳۰ تیر است.".encode())
    assert kb.settings.retrieval_method == "char3"
    assert answer(kb, "مهلت اعتراض").citations
    with pytest.raises(ValueError, match="16"):
        answer(kb, "مهلت اعتراض نمره چه زمانی است؟")

    settings_file.write_text(yaml.safe_dump({**defaults, "chunk_overlap_words": defaults["chunk_words"]}))
    with pytest.raises(ValueError, match="overlap"):
        config.load_settings()


def test_model_settings_from_local_env_and_legacy_overrides(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    for name in ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY",
                 "FACULTY_LLM_URL", "FACULTY_LLM_MODEL", "FACULTY_LLM_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    assert config.load_model_settings() is None
    (tmp_path / ".env").write_text("LLM_BASE_URL=http://localhost:11435/v1\nLLM_MODEL=local\n")
    assert config.load_model_settings().model == "local"
    monkeypatch.setenv("LLM_MODEL", "override")
    assert config.load_model_settings().model == "override"

    (tmp_path / ".env").unlink()
    monkeypatch.delenv("LLM_MODEL")
    monkeypatch.setenv("FACULTY_LLM_URL", "http://localhost:11435/v1")
    monkeypatch.setenv("FACULTY_LLM_MODEL", "legacy")
    assert config.load_model_settings().model == "legacy"


def test_legacy_database_migration_preserves_existing_chunks(tmp_path):
    path = tmp_path / "legacy.sqlite3"
    with sqlite3.connect(path) as conn:
        conn.executescript("""
            CREATE TABLE documents (
                source TEXT PRIMARY KEY, filename TEXT NOT NULL, version INTEGER NOT NULL,
                active INTEGER NOT NULL
            );
            CREATE TABLE chunks (
                id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL REFERENCES documents(source),
                page INTEGER, text TEXT NOT NULL
            );
            INSERT INTO documents VALUES ('legacy', 'source.pdf', 2, 1);
            INSERT INTO chunks VALUES (42, 'legacy', 3, 'مهلت حذف اضطراری تا پایان هفته دوازدهم است.');
        """)

    kb = KnowledgeBase(path)
    revision, (chunk,) = kb.snapshot()
    assert (revision, chunk.id, chunk.version, chunk.page) == (0, 42, 2, 3)
    assert chunk.metadata == SourceMetadata()
    assert answer(kb, "مهلت حذف اضطراری چه زمانی است؟").citations[0].chunk == chunk
    assert KnowledgeBase(path).chunks() == [chunk]


def test_document_changes_keep_metadata_and_revision_atomic(tmp_path):
    kb = KnowledgeBase(tmp_path / "kb.sqlite3")
    metadata = SourceMetadata(institution="دانشگاه تهران", term="۱۴۰۵-۱", source_kind="schedule")
    original = kb.put("تقویم", "old.txt", "مهلت اعتراض نمره تا ۲۵ خرداد است.".encode(), metadata=metadata)
    assert kb.index_revision() == 1
    assert kb.chunks()[0].metadata == original.metadata == metadata

    with kb.connect() as conn:
        conn.execute("""
            CREATE TRIGGER reject_update BEFORE INSERT ON chunks
            BEGIN SELECT RAISE(ABORT, 'test rejection'); END
        """)
    with pytest.raises(sqlite3.IntegrityError, match="test rejection"):
        kb.put(original.source, "new.md", "مهلت اعتراض نمره تا ۳۰ تیر است.".encode(),
               replace_version=1)
    assert kb.index_revision() == 1
    assert kb.documents() == [original]
    assert "۲۵ خرداد" in kb.chunks()[0].text

    with kb.connect() as conn:
        conn.execute("DROP TRIGGER reject_update")
    updated = kb.put(original.source, "new.md", "مهلت اعتراض نمره تا ۳۰ تیر است.".encode(),
                     replace_version=1)
    assert updated.metadata == metadata and kb.index_revision() == 2
    kb.delete(updated.source, updated.version)
    assert kb.snapshot() == (3, [])
    restored = kb.put(updated.source, "third.md", "مهلت اعتراض نمره تا ۱ تیر است.".encode())
    assert restored.version == 3 and restored.metadata == SourceMetadata()


def test_pipeline_resolves_custom_retriever_hits_from_active_store(tmp_path):
    kb = KnowledgeBase(tmp_path / "kb.sqlite3")
    kb.put("تقویم", "faculty.txt", "مهلت اعتراض نمره تا ۳۰ تیر است.".encode())
    (chunk,) = kb.chunks()

    def retrieve(question, chunks, limit):
        assert chunks == [chunk]
        assert limit == kb.settings.retrieval_limit
        return [(replace(chunk, text="مهلت اعتراض نمره تا ۲۵ خرداد است."), 1.0)]

    result = answer(kb, "مهلت اعتراض نمره", retrieve=retrieve)
    assert result.citations[0].chunk == chunk
    assert "۳۰ تیر" in result.text and "۲۵ خرداد" not in result.text

    kb.delete(chunk.source, chunk.version)
    assert not answer(kb, "مهلت اعتراض نمره", retrieve=lambda *_: [(chunk, 1.0)]).citations
