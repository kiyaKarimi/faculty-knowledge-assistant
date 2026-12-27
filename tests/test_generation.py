import json

import pytest

from faculty_assistant.answering import answer
from faculty_assistant.storage import KnowledgeBase


@pytest.mark.parametrize(("claim", "identifier", "expected"), [
    ("ظرفیت کارگاه داده ۲۵ نفر است.", 1, "answer"),
    ("ظرفیت کارگاه داده ۲۵ نفر است.", 9, "error"),
    ("ظرفیت کارگاه داده ۴۰ نفر است.", 1, "error"),
    ("ظرفیت کارگاه دانشکدهٔ شریف ۲۵ نفر است.", 1, "error"),
])
def test_generation_displays_only_supported_claims(tmp_path, claim, identifier, expected):
    kb = KnowledgeBase(tmp_path / "test.sqlite3")
    kb.put("کارگاه", "workshop.txt", "در کارگاه داده، ظرفیت پذیرش ۲۵ نفر است.".encode())

    def generator(prompt):
        assert json.loads(prompt)["sources"][0]["id"] == 1
        return json.dumps({"claims": [{"text": claim, "id": identifier}]})

    result = answer(kb, "ظرفیت کارگاه داده چقدر است؟", generate=generator, synthesize=True)
    assert result.action == expected
    if expected == "answer":
        assert result.mode == "generation" and result.text == f"{claim} [1]"
        assert result.citations[0].chunk.source == "کارگاه"
    else:
        assert not result.citations and "۴۰ نفر" not in result.text


def test_generation_handles_empty_evidence_and_endpoint_failure(tmp_path):
    kb = KnowledgeBase(tmp_path / "test.sqlite3")

    def fail(_):
        raise RuntimeError("offline")

    question = "ظرفیت کارگاه داده چقدر است؟"
    assert answer(kb, question, generate=fail, synthesize=True).action == "abstain"
    kb.put("کارگاه", "workshop.txt", "در کارگاه داده، ظرفیت پذیرش ۲۵ نفر است.".encode())
    assert answer(kb, question, generate=lambda _: '{"claims":[]}', synthesize=True).action == "abstain"
    fallback = answer(kb, question, generate=fail, synthesize=True, fallback_on_model_error=True)
    assert fallback.mode == "extractive_fallback" and "۲۵ نفر" in fallback.text
