from pathlib import Path

from faculty_assistant.pilot import seed_pilot
from faculty_assistant.retrieval import rank
from faculty_assistant.storage import KnowledgeBase

ROOT = Path(__file__).resolve().parents[1]
CANDIDATE = ROOT / "data/tehran-expanded"


def test_staged_schedule_and_curriculum_are_loaded_with_original_pages(tmp_path):
    kb = KnowledgeBase(tmp_path / "staged.sqlite3")
    for suffix in ("manifest.csv", "manifest-supplement.csv"):
        seed_pilot(kb, CANDIDATE / suffix)
    schedule = [doc for doc in kb.documents() if doc.metadata.source_kind == "schedule"]
    assert {doc.metadata.source_page for doc in schedule} == set(range(1, 11))
    assert all(doc.metadata.source_status == "staged_mirror" for doc in schedule)
    chunks = kb.chunks()
    assert any(chunk.source == "ut-4051-stage-p05" and "8101573" in chunk.text
               and "کلاس 219" in chunk.text and "شنبه از 09:00 تا 10:30" in chunk.text
               for chunk in chunks)
    assert not any("1:630" in chunk.text or "15:.." in chunk.text for chunk in chunks)

    query = "دروس تخصصی الزامی معماری سیستم‌های کامپیوتری"
    hits = rank(query, chunks, "bm25")
    assert any(ch.source == "ut-ca-curriculum-p11" and ch.page == 11 for ch, _ in hits)
    curriculum = [doc for doc in kb.documents() if doc.metadata.source_kind == "curriculum"]
    assert {doc.metadata.source_page for doc in curriculum} == {3, 11, 12}
    assert all(doc.metadata.entry_years == "" and doc.metadata.term == "" for doc in curriculum)
