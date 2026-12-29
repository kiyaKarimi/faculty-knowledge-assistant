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
    assert result["run_date"] and model["errors"] == 0 and model["validator_rejections"] == 0
    assert model["usage"] == "not recorded" and model["cost_usd"] == "not recorded"
    assert result["systems"]["extractive"]["usage"] == "not recorded"


def test_usage_cost_errors_and_validator_rejections_are_recorded(tmp_path, monkeypatch):
    scope = load_script(monkeypatch)
    main = scope["main"]
    monkeypatch.setitem(main.__globals__, "load_model_settings", lambda: SimpleNamespace(
        model="free-test", base_url="http://localhost:1234/v1"))
    monkeypatch.setitem(main.__globals__, "local_environment", lambda: {})
    usage, calls = [], [0]

    def fake(prompt):
        calls[0] += 1
        usage.append({"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15,
                      "cost_reported": 0.0})
        if calls[0] == 1:
            return json.dumps({"claims": [{"text": "ظرفیت پذیرش ۲۵ نفر است.", "id": 1}]})
        if calls[0] == 2:
            return "not json"
        raise RuntimeError("model down")

    fake.usage = usage
    monkeypatch.setitem(main.__globals__, "llm_from_env", lambda **kw: fake)
    monkeypatch.setitem(main.__globals__, "MANIFESTS", ("test",))

    def seed(kb, _):
        kb.put("کارگاه", "workshop.txt", "در کارگاه داده، ظرفیت پذیرش ۲۵ نفر است.".encode())

    monkeypatch.setitem(main.__globals__, "seed_pilot", seed)
    case = {"id": "x", "category": "fact", "question": "ظرفیت کارگاه داده چقدر است؟", "answerable": True,
            "gold_evidence": [{"doc_key": "کارگاه", "page": None, "version": 1,
                               "quote": "ظرفیت پذیرش ۲۵ نفر است"}],
            "checks": ["۲۵"], "alternatives": [[]]}
    inp, out = tmp_path / "cases.jsonl", tmp_path / "report.json"
    inp.write_text("\n".join(json.dumps({**case, "id": f"x{i}"}, ensure_ascii=False) for i in (1, 2, 3)),
                   encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["model_comparison.py", "--questions", str(inp), "--output", str(out)])
    main()
    report = json.loads(out.read_text(encoding="utf-8"))
    model = report["systems"]["model_synthesis"]
    assert report["price_usd_per_million_tokens"] == {"prompt": 0.0, "completion": 0.0,
                                                       "source": "free or local model"}
    assert model["model_calls"] == 3 and model["errors"] == 1 and model["validator_rejections"] == 1
    assert model["usage"] == {"prompt_tokens": 30, "completion_tokens": 15, "total_tokens": 45,
                              "calls_with_usage": 3, "cost_reported_usd": 0.0}
    assert model["cost_usd"] == 0.0
    assert model["summary"]["p50_ms"] is not None and model["summary"]["p95_ms"] is not None
