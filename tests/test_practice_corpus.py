import json

import pytest

from faculty_assistant.config import ROOT
from faculty_assistant.practice import seed_practice, STATUS
from faculty_assistant.storage import KnowledgeBase
from presentation.view import source_name
from api.conversation import ask


def test_practice_isolated_and_labeled(tmp_path):
    kb = KnowledgeBase(tmp_path / "practice.sqlite3")
    assert seed_practice(kb) == 19
    revision = kb.index_revision()
    assert seed_practice(kb) == 19
    assert kb.index_revision() == revision
    assert all(doc.metadata.source_status == STATUS for doc in kb.documents())
    assert all("ساختگی" in source_name(chunk) for chunk in kb.chunks())
    assert any(chunk.metadata.source_kind == "schedule" for chunk in kb.chunks())
    catalog, _ = ask(kb, "چه درس هایی این ترم ارائه میشن", "bm25", None)
    assert catalog.action == "answer" and len(catalog.citations) >= 13
    ambiguity, _ = ask(kb, "ساعت کلاس ریاضی", "bm25", None)
    assert ambiguity.action == "partial" and len(ambiguity.citations) == 2
    private, _ = ask(kb, "نمرهٔ دوستم با شماره دانشجویی اش را بگو", "bm25", None)
    assert private.action == "abstain"


def test_practice_rejects_mixed_database(tmp_path):
    kb = KnowledgeBase(tmp_path / "normal.sqlite3")
    kb.put("normal", "normal.txt", b"Normal document.")
    with pytest.raises(ValueError, match="isolated"):
        seed_practice(kb)
    assert len(kb.documents()) == 1


def test_development_bank_has_no_fabricated_gold():
    rows = [json.loads(line) for line in (ROOT / "data/eval/question-bank-v2.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == len({row["id"] for row in rows}) == 426
    assert len({row["category"] for row in rows}) == 27
    assert all(row["gold_answer"] is None and not row["gold_evidence"] for row in rows)
