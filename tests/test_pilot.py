import json
from pathlib import Path
import runpy

from streamlit.testing.v1 import AppTest

from faculty_assistant.answering import answer
from faculty_assistant.ingestion import page_flags
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.storage import KnowledgeBase


def test_pilot_ingestion_retains_mirror_and_original_page(tmp_path):
    kb = KnowledgeBase(tmp_path / "pilot.sqlite3")
    seed_pilot(kb)
    revision = kb.index_revision()
    seed_pilot(kb)
    assert kb.index_revision() == revision
    academic = next(doc for doc in kb.documents() if doc.source == "ut-4051-p5")
    assert academic.metadata.institution == "دانشگاه تهران"
    assert academic.metadata.source_status == "mirror_snapshot"
    assert academic.metadata.source_version_date == "۱۴۰۵/۰۶/۰۴"
    assert all(c.page == 5 for c in kb.chunks() if c.source == academic.source)


def test_pilot_question_combines_university_and_learning_sources(tmp_path):
    kb = KnowledgeBase(tmp_path / "pilot.sqlite3")
    seed_pilot(kb)
    response = answer(kb, "زمان کلاس یادگیری ماشین در جدول چیست و F1 از دقت و بازیابی چطور ساخته می‌شود؟")
    assert "۱۰:۳۰ تا ۱۲:۰۰" in response.text and "میانگین هارمونیک" in response.text
    assert {c.chunk.source for c in response.citations} == {"ut-4051-p5", "sklearn-f1"}
    def unnecessary_model(prompt):
        raise AssertionError("A timetable and a directly supported technical fact need no model call.")

    bert = answer(kb, "استاد پردازش زبان طبیعی کیست و BERT به چه بافتی نگاه می‌کند؟",
                  generate=unnecessary_model)
    assert bert.mode == "structured"
    assert "دکتر فیلی" in bert.text and "بافت چپ و راست" in bert.text
    assert {c.chunk.source for c in bert.citations} == {"ut-4051-p5", "d2l-bert"}
    learning = next(chunk for chunk in kb.chunks() if chunk.source == "d2l-bert")
    reference = answer(kb, "رفرنس رسمی امتحان پردازش زبان طبیعی نزد دکتر فیلی کدام کتاب است؟",
                       generate=unnecessary_model, retrieve=lambda *_: [(learning, 1.0)])
    assert not reference.citations and not reference.invalid


def test_schedule_pdf_quality_flags():
    assert page_flags("  ") == ("empty",)
    assert "unmapped" in page_flags("متن (cid:12) دانشگاه")
    grid = ("شروع پایان\n" * 4) + "09:00 10:30 09:00 10:30\n15:00 16:30 15:00 16:30"
    assert "schedule_grid" in page_flags(grid)


def test_streamlit_pilot_shows_page_provenance_and_saved_report(tmp_path, monkeypatch):
    path = tmp_path / "pilot.sqlite3"
    seed_pilot(KnowledgeBase(path))
    monkeypatch.setenv("FACULTY_DB", str(path))
    for name in ("LLM_BASE_URL", "LLM_MODEL", "FACULTY_LLM_URL", "FACULTY_LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "ui/streamlit_app.py"), default_timeout=15).run()
    app.text_input[0].set_value("بینایی ماشین چه ساعتی و در کدام کلاس برگزار می‌شود؟")
    app.button[0].click().run()
    assert not app.exception
    assert any("صفحهٔ ۵" in item.proto.body for item in app.get("html"))
    assert any("نسخهٔ آینه‌شده" in caption.value for caption in app.caption)
    app.radio(key="fa_route").set_value("ارزیابی").run()
    assert not app.exception and any(box.label == "کدام آزمون؟" for box in app.selectbox)


def test_replacing_a_mirror_excerpt_does_not_inherit_public_pdf_provenance(tmp_path):
    kb = KnowledgeBase(tmp_path / "pilot.sqlite3")
    seed_pilot(kb)
    kb.put("ut-4051-p5", "replacement.txt", "برنامهٔ داخلی آزمایشی".encode(), replace_version=1)
    (chunk,) = [chunk for chunk in kb.chunks() if chunk.source == "ut-4051-p5"]
    assert chunk.version == 2 and chunk.page is None
    assert chunk.metadata.source_status == "unverified_replacement"
    assert not chunk.metadata.source_url and not chunk.metadata.source_version_date


def test_pilot_reports_evidence_forwarded_to_model_before_abstention(tmp_path):
    root = Path(__file__).resolve().parents[1]
    measure = runpy.run_path(str(root / "eval/pilot.py"))["measure"]
    cases = {case["id"]: case for case in map(json.loads, (root / "data/eval/pilot.jsonl").read_text(
        encoding="utf-8"
    ).splitlines())}
    kb = KnowledgeBase(tmp_path / "pilot.sqlite3")
    seed_pilot(kb)
    declined = measure(kb, "bm25", cases["p09"], lambda prompt: '{"ids":[]}')
    assert declined["recall_at_5"] == declined["model_candidate_recall"] == 1
    assert declined["citation_proxy_recall"] == 0
    assert declined["action"] == "abstain" and not declined["practical_pass"]
    direct = measure(kb, "bm25", cases["p09"])
    assert direct["practical_pass"] and direct["model_candidate_recall"] is None
