import json

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from faculty_assistant import embeddings
from faculty_assistant.answering import answer
from faculty_assistant.config import ModelSettings
from faculty_assistant.demo import seed
from faculty_assistant.retrieval import rank, tokens
from faculty_assistant.storage import Chunk, KnowledgeBase


@pytest.fixture
def kb(tmp_path):
    return KnowledgeBase(tmp_path / "test.sqlite3")


def test_pdf_page_and_version(kb):
    import io

    pdf = PdfWriter()
    pdf.add_blank_page(width=200, height=200)
    page = pdf.add_blank_page(width=200, height=200)
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})
    })
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 14 Tf 10 100 Td (Faculty rules) Tj ET")
    page[NameObject("/Contents")] = pdf._add_object(stream)
    blob = io.BytesIO()
    pdf.write(blob)
    warnings = []
    kb.put("Rules", "rules.pdf", blob.getvalue(), warnings=warnings)
    assert len(warnings) == 1 and "صفحهٔ 1" in warnings[0]
    chunk, = kb.chunks()
    assert (chunk.page, chunk.version, chunk.text) == (2, 1, "Faculty rules")


def test_pdf_limit_accepts_104_pages_with_original_pagination(kb):
    import pymupdf

    with pymupdf.open() as pdf:
        for _ in range(104):
            page = pdf.new_page()
        page.insert_text((40, 50), "Faculty rules on the last page")
        blob = pdf.tobytes()
    kb.put("Long PDF", "rules.pdf", blob)
    chunk, = kb.chunks()
    assert (chunk.page, chunk.text) == (104, "Faculty rules on the last page")


def test_recognized_curriculum_refreshes_all_pages_of_a_previously_partial_import(kb, monkeypatch):
    from hashlib import sha256

    import pymupdf

    with pymupdf.open() as pdf:
        for number in range(1, 105):
            page = pdf.new_page()
            page.insert_text((40, 50), f"Actual document page {number}")
        blob = pdf.tobytes()
    monkeypatch.setattr("faculty_assistant.ingestion.CURRICULUM_SNAPSHOT", sha256(blob).hexdigest())
    warnings = []
    kb.put("curriculum", "curriculum.pdf", blob, warnings=warnings)
    assert [(chunk.page, chunk.text) for chunk in kb.chunks()] == [
        (number, f"Actual document page {number}") for number in range(1, 105)
    ]
    assert any("همهٔ صفحه‌های چارت" in warning for warning in warnings)
    with kb.connect() as conn:
        conn.execute("DELETE FROM chunks WHERE source='curriculum' AND page NOT IN (3, 11, 12)")
    refreshed = kb.put("curriculum", "curriculum.pdf", blob, replace_version=1)
    assert refreshed.version == 2 and {chunk.page for chunk in kb.chunks()} == set(range(1, 105))
    with pytest.raises(ValueError, match="قبلاً"):
        kb.put("curriculum", "curriculum.pdf", blob, replace_version=2)


def test_replace_delete_restore_and_invalid_update(kb):
    original = kb.put("تقویم", "old.txt", "مهلت اعتراض نمره تا ۲۵ خرداد است.".encode())
    with pytest.raises(ValueError):
        kb.put(original.source, "bad.txt", b" ", replace_version=1)
    assert "۲۵ خرداد" in answer(kb, "مهلت اعتراض نمره").text

    current = kb.put(original.source, "new.md", "مهلت اعتراض نمره تا ۳۰ تیر است.".encode(),
                     replace_version=original.version)
    with pytest.raises(ValueError):
        kb.delete(original.source, original.version)
    result = answer(kb, "مهلت اعتراض نمره")
    assert "۳۰ تیر" in result.text and "۲۵ خرداد" not in result.text
    assert result.citations[0].chunk.version == current.version == 2

    kb.delete(current.source, current.version)
    assert not kb.documents()
    assert not answer(kb, "مهلت اعتراض نمره").citations
    restored = kb.put(original.source, "restore.txt", "قوانین تازه دانشکده".encode())
    assert restored.version == 3


@pytest.mark.parametrize("method", ["char3", "bm25"])
def test_retrieval_and_multidocument(kb, method):
    seed(kb)
    assert tokens("يادگيري عميق ١٢") == ["یادگیری", "عمیق", "12"]
    result = answer(kb, "پیش‌نیاز درس بینایی ماشین چیست و کلاس آن در کدام اتاق برگزار می‌شود؟", method)
    assert {"درس‌ها و استادان", "برنامهٔ کلاس‌ها"} == {c.chunk.source for c in result.citations}
    assert "اتاق ۱۰۵" in result.text and "پردازش تصویر" in result.text
    assert not rank("خوابگاه", kb.chunks(), "bm25")
    assert not answer(kb, "شهریه خوابگاه چقدر است؟", method).citations
    assert not answer(kb, "درس یادگیری عمیق چند واحد دارد؟", method).citations
    kb.put("تعداد واحد نمونه", "credits.txt", "درس یادگیری عمیق سه واحد است.".encode())
    assert "سه واحد" in answer(kb, "درس یادگیری عمیق چند واحد دارد؟", method).text


@pytest.mark.parametrize("malformed", [None, "unknown-id", "fabricated-text"])
def test_llm_citations_checked_against_retrieved_context(kb, malformed):
    seed(kb)

    def fake(prompt):
        rows = json.loads(prompt)["sources"]
        first = rows[0]
        if malformed == "fabricated-text":
            return json.dumps({"answer": "گفتهٔ ساختگی برای آزمون"})
        return json.dumps({"ids": [10000 if malformed else first["id"]]})

    result = answer(kb, "مهلت حذف اضطراری چه زمانی است؟", generate=fake)
    assert bool(result.citations) == (malformed is None)


def test_change_during_llm_call_discards_old_result(kb):
    doc = kb.put("تقویم", "old.txt", "مهلت اعتراض نمره تا ۲۵ خرداد است.".encode())

    def fake(prompt):
        row, = json.loads(prompt)["sources"]
        kb.delete(doc.source, doc.version)
        return json.dumps({"ids": [row["id"]]})

    result = answer(kb, "مهلت اعتراض نمره", generate=fake)
    assert not result.citations
    assert "تغییر کردند" in result.text


def test_model_timeout_fallback_preserves_snapshot_and_valid_abstention(kb):
    question = "مهلت اعتراض نمره"
    doc = kb.put("تقویم", "old.txt", "مهلت اعتراض نمره تا ۲۵ خرداد است.".encode())

    def unavailable(prompt):
        raise RuntimeError("model unavailable")

    with pytest.raises(RuntimeError, match="model unavailable"):
        answer(kb, question, generate=unavailable)
    fallback = answer(kb, question, generate=unavailable, fallback_on_model_error=True)
    assert fallback.mode == "extractive_fallback" and fallback.notice
    assert "۲۵ خرداد" in fallback.text

    absent = answer(kb, question, generate=lambda _: '{"ids":[]}', fallback_on_model_error=True)
    assert absent.mode == "model" and not absent.citations and not absent.notice

    def removed(prompt):
        kb.delete(doc.source, doc.version)
        return "invalid output"

    stale = answer(kb, question, generate=removed, fallback_on_model_error=True)
    assert not stale.citations and "تغییر کردند" in stale.text


def test_hybrid_preserves_a_leading_lexical_match_with_short_candidate_lists(kb, monkeypatch):
    chunks = [Chunk(i, f"source-{i}", "test.txt", 1, None, str(i)) for i in range(1, 7)]
    monkeypatch.setattr(embeddings, "load_embedding_settings",
                        lambda: ModelSettings("http://fixture", "fixture", None))
    monkeypatch.setattr(embeddings, "fetch_vectors", lambda *_: ((1.0, 0.0),))
    monkeypatch.setattr(embeddings, "document_vectors",
                        lambda config, texts, timeout: tuple((1.0 / int(text), 0.0) for text in texts))
    monkeypatch.setattr(embeddings, "rank", lambda *args, **kwargs: [(chunks[i], 1) for i in (5, 4, 2)])
    ranked = embeddings.hybrid_retriever(kb.settings)("شناسهٔ آزمایشی", chunks, 2)
    assert [chunk.id for chunk, _ in ranked] == [6, 3]
