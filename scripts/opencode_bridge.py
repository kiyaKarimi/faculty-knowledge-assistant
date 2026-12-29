"""Local OpenAI-compatible bridge that sends one request to opencode.

The bridge listens only on 127.0.0.1, starts a new opencode session in an empty
temporary directory outside the repository, and denies every tool through the
agent configuration copied there. It never reads model credentials.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
AGENT_TEMPLATE = ROOT / "configs" / "opencode-rag-agent.md"
DEFAULT_LOG = ROOT / "reports" / "runs" / "opencode-bridge.jsonl"
AGENT_NAME = "rag-generator"
HOST = "127.0.0.1"
DEFAULT_PORT = 11437
DEFAULT_TIMEOUT = 90.0
MAX_BODY = 2_000_000
LOG_LOCK = threading.Lock()


class BridgeError(Exception):
    """An ordinary bridge failure returned to the client."""


class BridgeTimeout(BridgeError):
    """opencode did not finish before the bridge timeout."""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def resolve_opencode() -> str | None:
    configured = os.environ.get("OPENCODE_BIN")
    if configured:
        return configured
    found = shutil.which("opencode")
    if not found:
        return None
    path = Path(found)
    if path.suffix.lower() in {".cmd", ".bat"}:
        executable = path.parent / "node_modules" / "opencode-ai" / "bin" / "opencode.exe"
        if executable.exists():
            return str(executable)
    return found


def format_message(system_parts: list[str], user_parts: list[str]) -> str:
    return (
        "SYSTEM BLOCK:\n<<<SYSTEM\n"
        + "\n\n".join(system_parts)
        + "\nSYSTEM>>>\n\nUSER BLOCK:\n<<<USER\n"
        + "\n\n".join(user_parts)
        + "\nUSER>>>"
    )


def append_log(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False)
    with LOG_LOCK:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")


def parse_events(stdout: str) -> dict:
    texts: list[str] = []
    events: list[dict] = []
    session_id = None
    tools_used = False
    prompt_tokens = completion_tokens = total_tokens = 0
    reasoning_tokens = cache_read_tokens = cache_write_tokens = 0
    cost_reported = 0.0
    cost_seen = False

    for number, line in enumerate(stdout.splitlines(), 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise BridgeError(f"opencode emitted non-JSON output on line {number}.") from exc
        if not isinstance(event, dict):
            raise BridgeError(f"opencode emitted a non-object event on line {number}.")
        events.append(event)
        session_id = event.get("sessionID") or session_id
        part = event.get("part") if isinstance(event.get("part"), dict) else {}
        event_type = str(event.get("type", "")).lower()
        part_type = str(part.get("type", "")).lower()
        if "tool" in event_type or "tool" in part_type:
            tools_used = True
        if part_type == "text" and isinstance(part.get("text"), str):
            texts.append(part["text"])
        if event_type == "step_finish":
            tokens = part.get("tokens") if isinstance(part.get("tokens"), dict) else {}
            prompt_tokens += int(tokens.get("input") or 0)
            output = int(tokens.get("output") or 0)
            reasoning = int(tokens.get("reasoning") or 0)
            completion_tokens += output + reasoning
            reasoning_tokens += reasoning
            total_tokens += int(tokens.get("total") or 0)
            cache = tokens.get("cache") if isinstance(tokens.get("cache"), dict) else {}
            cache_read_tokens += int(cache.get("read") or 0)
            cache_write_tokens += int(cache.get("write") or 0)
            if part.get("cost") is not None:
                cost_reported += float(part["cost"])
                cost_seen = True

    return {
        "content": "".join(texts),
        "events": events,
        "session_id": session_id,
        "tools_used": tools_used,
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "total_tokens": total_tokens,
            "reasoning_tokens": reasoning_tokens,
            "cache_read_tokens": cache_read_tokens,
            "cache_write_tokens": cache_write_tokens,
        },
        "cost_reported": cost_reported if cost_seen else None,
    }


def call_opencode(
    system_text: str,
    user_text: str,
    model: str,
    *,
    binary: str,
    template: Path = AGENT_TEMPLATE,
    log_path: Path = DEFAULT_LOG,
    timeout: float = DEFAULT_TIMEOUT,
) -> dict:
    started = time.perf_counter()
    timestamp = utc_now()
    message = format_message([system_text], [user_text])
    template_text = template.read_text(encoding="utf-8")
    command = [
        binary, "run", "--pure", "--agent", AGENT_NAME, "--model", model,
        "--format", "json", message,
    ]
    record: dict = {
        "timestamp": timestamp,
        "request": {"model": model, "system": system_text, "user": user_text},
        "ok": False,
    }
    stdout = stderr = ""
    returncode = None
    try:
        with tempfile.TemporaryDirectory(prefix="opencode-rag-") as directory:
            agent_file = Path(directory) / ".opencode" / "agents" / f"{AGENT_NAME}.md"
            agent_file.parent.mkdir(parents=True, exist_ok=True)
            agent_file.write_text(template_text, encoding="utf-8")
            try:
                completed = subprocess.run(
                    command, cwd=directory, capture_output=True, text=True,
                    encoding="utf-8", errors="replace", timeout=timeout, shell=False,
                )
            except subprocess.TimeoutExpired as exc:
                stdout = _as_text(exc.stdout)
                stderr = _as_text(exc.stderr)
                raise BridgeTimeout(f"opencode exceeded the {timeout:g} second timeout.") from exc
        stdout, stderr, returncode = completed.stdout, completed.stderr, completed.returncode
        parsed = parse_events(stdout)
        record.update({
            "returncode": returncode,
            "session_id": parsed["session_id"],
            "raw_stdout": stdout,
            "stderr": stderr,
        })
        if returncode != 0:
            raise BridgeError(f"opencode exited with status {returncode}: {stderr.strip()[:500]}")
        if parsed["tools_used"]:
            raise BridgeError("opencode attempted to use a tool; the bridge refused the reply.")
        if not parsed["content"].strip():
            raise BridgeError("opencode returned no assistant text.")
        record.update({
            "ok": True,
            "content": parsed["content"],
            "usage": parsed["usage"],
            "cost_reported": parsed["cost_reported"],
            "events": parsed["events"],
        })
        return parsed
    except BridgeError as exc:
        record["error"] = str(exc)
        if stdout and "raw_stdout" not in record:
            record["raw_stdout"] = stdout
        if stderr:
            record["stderr"] = stderr
        raise
    except OSError as exc:
        record["error"] = f"Could not start opencode: {exc}"
        raise BridgeError(record["error"]) from exc
    finally:
        record["duration_ms"] = round((time.perf_counter() - started) * 1000, 1)
        record["returncode"] = returncode
        append_log(log_path, record)


def _as_text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return str(value)


def completion_payload(model: str, content: str, usage: dict, cost_reported, session_id) -> dict:
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": content},
            "finish_reason": "stop",
        }],
        "usage": {
            "prompt_tokens": usage["prompt_tokens"],
            "completion_tokens": usage["completion_tokens"],
            "total_tokens": usage["total_tokens"],
        },
        "cost_usd": cost_reported,
        "opencode_session_id": session_id,
    }


def make_handler(binary: str, template: Path, log_path: Path, timeout: float):
    class Handler(BaseHTTPRequestHandler):
        server_version = "FacultyOpenCodeBridge/1.0"

        def log_message(self, format, *args):
            return

        def send_json(self, status: int, payload: dict) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if urlsplit(self.path).path == "/health":
                self.send_json(200, {"status": "ok"})
            else:
                self.send_json(404, {"error": {"message": "Not found", "type": "invalid_request_error"}})

        def do_POST(self):
            if urlsplit(self.path).path != "/v1/chat/completions":
                self.send_json(404, {"error": {"message": "Not found", "type": "invalid_request_error"}})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                length = 0
            if length <= 0 or length > MAX_BODY:
                self.send_json(400, {"error": {"message": "Invalid request body", "type": "invalid_request_error"}})
                return
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self.send_json(400, {"error": {"message": "Malformed JSON", "type": "invalid_request_error"}})
                return
            if not isinstance(payload, dict) or not isinstance(payload.get("messages"), list):
                self.send_json(400, {"error": {"message": "messages is required", "type": "invalid_request_error"}})
                return
            model = payload.get("model")
            if not isinstance(model, str) or not model.strip():
                self.send_json(400, {"error": {"message": "model is required", "type": "invalid_request_error"}})
                return
            system_parts, user_parts = [], []
            for message in payload["messages"]:
                if not isinstance(message, dict) or not isinstance(message.get("content"), str):
                    self.send_json(400, {"error": {"message": "Each message needs text content",
                                                   "type": "invalid_request_error"}})
                    return
                if message.get("role") == "system":
                    system_parts.append(message["content"])
                elif message.get("role") == "user":
                    user_parts.append(message["content"])
            if not user_parts:
                self.send_json(400, {"error": {"message": "A user message is required",
                                               "type": "invalid_request_error"}})
                return
            try:
                result = call_opencode(
                    "\n\n".join(system_parts), "\n\n".join(user_parts), model,
                    binary=binary, template=template, log_path=log_path, timeout=timeout,
                )
            except BridgeTimeout as exc:
                self.send_json(504, {"error": {"message": str(exc), "type": "timeout_error"}})
                return
            except BridgeError as exc:
                self.send_json(502, {"error": {"message": str(exc), "type": "upstream_error"}})
                return
            self.send_json(200, completion_payload(
                model, result["content"], result["usage"], result["cost_reported"],
                result["session_id"],
            ))

    return Handler


def serve(port: int, binary: str, template: Path, log_path: Path, timeout: float):
    server = ThreadingHTTPServer((HOST, port), make_handler(binary, template, log_path, timeout))
    server.daemon_threads = True
    print(f"opencode bridge listening on http://{HOST}:{port}/v1", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=int(os.environ.get("OPENCODE_BRIDGE_PORT", DEFAULT_PORT)))
    parser.add_argument("--timeout", type=float,
                        default=float(os.environ.get("OPENCODE_BRIDGE_TIMEOUT", DEFAULT_TIMEOUT)))
    parser.add_argument("--log", type=Path, default=Path(os.environ.get("OPENCODE_BRIDGE_LOG", DEFAULT_LOG)))
    parser.add_argument("--template", type=Path,
                        default=Path(os.environ.get("OPENCODE_AGENT_TEMPLATE", AGENT_TEMPLATE)))
    args = parser.parse_args()
    binary = resolve_opencode()
    if not binary:
        parser.exit(2, "opencode was not found. Install it or set OPENCODE_BIN.\n")
    if not args.template.is_file():
        parser.exit(2, f"Agent template not found: {args.template}\n")
    serve(args.port, binary, args.template, args.log, args.timeout)


if __name__ == "__main__":
    main()
