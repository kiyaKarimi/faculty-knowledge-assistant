import json
import runpy
import sys
from types import SimpleNamespace

import pytest

from faculty_assistant.storage import KnowledgeBase


def load_script(monkeypatch):
    monkeypatch.syspath_prepend("eval")
    return runpy.run_path("eval/model_comparison.py")


def test_missing_model_does_not_fabricate_result(tmp_path, monkeypatch):
    scope = load_script(monkeypatch)
    main = scope["main"]
    monkeypatch.setitem(main.__globals__, "load_model_settings", lambda: None)
    monkeypatch.setattr(sys, "argv", ["model_comparison.py", "--output", str(tmp_path / "out.json")])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == 2
    assert not (tmp_path / "out.json").exists()


def test_model_call_and_provenance_recorded_without_secret(tmp_path, monkeypatch):
    scope = load_script(monkeypatch)
    main = scope["main"]
    monkeypatch.setitem(main.__globals__, "load_model_settings", lambda: SimpleNamespace(model="test-model", base_url="http://localhost:1234/v1"))
    monkeypatch.setitem(main.__globals__, "llm_from_env", lambda **kw: lambda prompt: json.dumps({"claims": [{"text": "ظرفیت کارگاه داده ۲۵ نفر است.", "id": 1}]}))
    monkeypatch.setitem(main.__globals__, "MANIFESTS", ("test",))
    def seed(kb, _):
        kb.put("کارگاه", "workshop.txt", "در کارگاه داده، ظرفیت پذیرش ۲۵ نفر است.".encode())
    monkeypatch.setitem(main.__globals__, "seed_pilot", seed)
    case = {"id": "x", "category": "fact", "question": "ظرفیت کارگاه داده چقدر است؟", "answerable": True,
            "gold_evidence": [{"doc_key": "کارگاه", "page": None, "version": 1, "quote": "ظرفیت پذیرش ۲۵ نفر است"}],
            "checks": ["۲۵"], "alternatives": [[]]}
    inp, out = tmp_path / "cases.jsonl", tmp_path / "report.json"
    inp.write_text(json.dumps(case, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["model_comparison.py", "--questions", str(inp), "--output", str(out)])
    main()
    result = json.loads(out.read_text(encoding="utf-8"))
    model = result["systems"]["model_synthesis"]
    assert model["model_calls"] == 1 and model["cases"][0]["mode"] == "generation"
    assert "previously" in result["warning"].lower()
    assert "api_key" not in out.read_text(encoding="utf-8").lower()
