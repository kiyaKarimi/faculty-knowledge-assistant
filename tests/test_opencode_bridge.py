import importlib.util
import json
from pathlib import Path
import subprocess
import threading
from types import SimpleNamespace
from urllib import error, request

import pytest

ROOT = Path(__file__).resolve().parents[1]


def load_bridge():
    spec = importlib.util.spec_from_file_location("opencode_bridge", ROOT / "scripts" / "opencode_bridge.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def event_lines(text="{\"ids\":[1]}", input_tokens=10, output_tokens=5, reasoning=2,
                cost=0.0, session="ses_test"):
    return "\n".join(json.dumps(row) for row in (
        {"type": "step_start", "sessionID": session, "part": {"type": "step-start"}},
        {"type": "text", "sessionID": session, "part": {"type": "text", "text": text}},
        {"type": "step_finish", "sessionID": session,
         "part": {"type": "step-finish", "reason": "stop", "cost": cost,
                  "tokens": {"input": input_tokens, "output": output_tokens,
                             "reasoning": reasoning, "total": input_tokens + output_tokens + reasoning}}},
    ))


def test_parse_events_extracts_text_usage_and_tool_events():
    bridge = load_bridge()
    parsed = bridge.parse_events(event_lines())
    assert parsed["content"] == "{\"ids\":[1]}"
    assert parsed["session_id"] == "ses_test"
    assert parsed["usage"] == {
        "prompt_tokens": 10, "completion_tokens": 7, "total_tokens": 17,
        "reasoning_tokens": 2, "cache_read_tokens": 0, "cache_write_tokens": 0,
    }
    assert parsed["cost_reported"] == 0.0 and not parsed["tools_used"]
    tool = bridge.parse_events('{"type":"tool_use","part":{"type":"tool"}}\n')
    assert tool["tools_used"]
    with pytest.raises(bridge.BridgeError, match="non-JSON"):
        bridge.parse_events("not json\n")


def test_call_opencode_uses_empty_temp_directory_and_logs(tmp_path, monkeypatch):
    bridge = load_bridge()
    template = tmp_path / "agent.md"
    template.write_text("---\npermissions: deny\n---\nText only.\n", encoding="utf-8")
    log = tmp_path / "bridge.jsonl"
    seen = {}

    def fake_run(command, **kwargs):
        seen["command"] = command
        seen["cwd"] = Path(kwargs["cwd"])
        seen["shell"] = kwargs["shell"]
        seen["timeout"] = kwargs["timeout"]
        seen["files"] = sorted(path.relative_to(seen["cwd"]).as_posix() for path in seen["cwd"].rglob("*"))
        seen["agent_text"] = (seen["cwd"] / ".opencode/agents/rag-generator.md").read_text(encoding="utf-8")
        assert seen["cwd"].resolve() != ROOT and ROOT not in seen["cwd"].resolve().parents
        return subprocess.CompletedProcess(command, 0, stdout=event_lines("پاسخ"), stderr="")

    monkeypatch.setattr(bridge.subprocess, "run", fake_run)
    result = bridge.call_opencode(
        "system", "سؤال", "opencode/test", binary="fake-opencode", template=template,
        log_path=log, timeout=12,
    )
    assert result["content"] == "پاسخ"
    assert seen["shell"] is False and seen["timeout"] == 12
    assert seen["files"] == [".opencode", ".opencode/agents", ".opencode/agents/rag-generator.md"]
    assert seen["agent_text"] == template.read_text(encoding="utf-8")
    assert seen["command"][1:7] == ["run", "--pure", "--agent", "rag-generator", "--model", "opencode/test"]
    assert seen["command"][-3:-1] == ["--format", "json"]
    assert "SYSTEM BLOCK:" in seen["command"][-1] and "USER BLOCK:" in seen["command"][-1]
    record = json.loads(log.read_text(encoding="utf-8").splitlines()[0])
    assert record["ok"] and record["content"] == "پاسخ" and record["usage"]["total_tokens"] == 17


def test_call_opencode_refuses_failures_tools_non_json_and_timeout(tmp_path, monkeypatch):
    bridge = load_bridge()
    template = tmp_path / "agent.md"
    template.write_text("agent", encoding="utf-8")
    log = tmp_path / "bridge.jsonl"

    def run_with(stdout="", stderr="", code=0):
        monkeypatch.setattr(bridge.subprocess, "run", lambda command, **kwargs: subprocess.CompletedProcess(
            command, code, stdout=stdout, stderr=stderr))
        return bridge.call_opencode("s", "u", "m", binary="fake", template=template, log_path=log, timeout=5)

    with pytest.raises(bridge.BridgeError, match="status 3"):
        run_with(code=3, stderr="boom")
    with pytest.raises(bridge.BridgeError, match="tool"):
        run_with(stdout='{"type":"tool_use","part":{"type":"tool"}}\n')
    with pytest.raises(bridge.BridgeError, match="non-JSON"):
        run_with(stdout="not json\n")
    with pytest.raises(bridge.BridgeError, match="no assistant text"):
        run_with(stdout='{"type":"step_start","part":{"type":"step-start"}}\n')

    def timeout(command, **kwargs):
        raise subprocess.TimeoutExpired(command, 1, output="partial", stderr="slow")
    monkeypatch.setattr(bridge.subprocess, "run", timeout)
    with pytest.raises(bridge.BridgeTimeout, match="timeout"):
        bridge.call_opencode("s", "u", "m", binary="fake", template=template, log_path=log, timeout=1)
    records = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert len(records) == 5 and not any(record["ok"] for record in records)
    assert any(record.get("error", "").startswith("opencode exceeded") for record in records)


def test_http_endpoint_returns_openai_shape_and_logs(tmp_path, monkeypatch):
    bridge = load_bridge()
    calls = []

    def fake_call(system, user, model, **kwargs):
        calls.append((system, user, model, kwargs))
        return {
            "content": "{\"ids\":[1]}",
            "usage": {"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15,
                      "reasoning_tokens": 0, "cache_read_tokens": 0, "cache_write_tokens": 0},
            "cost_reported": 0.0, "session_id": "ses_1", "events": [],
        }

    monkeypatch.setattr(bridge, "call_opencode", fake_call)
    server = bridge.ThreadingHTTPServer(
        ("127.0.0.1", 0), bridge.make_handler("fake", tmp_path / "agent.md", tmp_path / "log.jsonl", 5))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with request.urlopen(base + "/health", timeout=5) as response:
            assert json.load(response) == {"status": "ok"}
        body = json.dumps({
            "model": "opencode/test", "temperature": 0, "max_tokens": 64,
            "response_format": {"type": "json_schema", "json_schema": {"name": "x"}},
            "messages": [{"role": "system", "content": "sys"}, {"role": "user", "content": "سؤال فارسی"}],
        }, ensure_ascii=False).encode("utf-8")
        req = request.Request(base + "/v1/chat/completions", data=body,
                              headers={"Content-Type": "application/json", "Authorization": "Bearer secret"})
        with request.urlopen(req, timeout=5) as response:
            payload = json.load(response)
        assert payload["object"] == "chat.completion" and payload["model"] == "opencode/test"
        assert payload["choices"][0]["message"] == {"role": "assistant", "content": "{\"ids\":[1]}"}
        assert payload["usage"] == {"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15}
        assert payload["cost_usd"] == 0.0 and payload["opencode_session_id"] == "ses_1"
        assert calls[0][:3] == ("sys", "سؤال فارسی", "opencode/test")
        assert "Authorization" not in json.dumps(payload)
        bad = json.dumps({"model": "m", "messages": [{"role": "system", "content": "only system"}]}).encode()
        with pytest.raises(error.HTTPError) as exc:
            request.urlopen(request.Request(base + "/v1/chat/completions", data=bad,
                                            headers={"Content-Type": "application/json"}), timeout=5)
        assert exc.value.code == 400
        exc.value.close()
        with pytest.raises(error.HTTPError) as exc:
            request.urlopen(base + "/nope", timeout=5)
        assert exc.value.code == 404
        exc.value.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_llm_from_env_records_usage_from_response(monkeypatch):
    from faculty_assistant import answering

    monkeypatch.setattr(answering, "load_model_settings", lambda: SimpleNamespace(
        base_url="http://127.0.0.1:11437/v1", model="opencode/test", api_key=None))

    class Response:
        def __init__(self, payload):
            self.payload = payload

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps(self.payload).encode()

    def fake_urlopen(req, timeout):
        assert req.full_url == "http://127.0.0.1:11437/v1/chat/completions"
        assert json.loads(req.data)["model"] == "opencode/test"
        return Response({
            "choices": [{"message": {"content": "{\"claims\":[]}"}}],
            "usage": {"prompt_tokens": 20, "completion_tokens": 4, "total_tokens": 24},
            "cost_usd": 0.0,
        })

    monkeypatch.setattr(answering.request, "urlopen", fake_urlopen)
    invoke = answering.llm_from_env(synthesize=True)
    assert invoke("prompt") == "{\"claims\":[]}"
    assert invoke.usage == [{"prompt_tokens": 20, "completion_tokens": 4, "total_tokens": 24,
                             "cost_reported": 0.0}]
