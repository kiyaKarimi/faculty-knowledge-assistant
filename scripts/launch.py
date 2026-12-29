"""One-command local installation, first-run corpus setup, and Streamlit launch."""

import argparse
import hashlib
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def run(*args):
    subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True)


def environment():
    if not PYTHON.is_file():
        if sys.version_info < (3, 11):
            raise RuntimeError("Python 3.11 or newer is required.")
        print("Creating local Python environment...", flush=True)
        run(sys.executable, "-m", "venv", VENV)
    run(PYTHON, "-c", "import sys; assert sys.version_info >= (3, 11), 'Python 3.11+ required'")
    signature = hashlib.sha256()
    for name in ("requirements.txt", "pyproject.toml"):
        signature.update((ROOT / name).read_bytes())
    stamp = VENV / ".faculty-dependencies"
    expected = signature.hexdigest()
    if not stamp.exists() or stamp.read_text(encoding="utf-8") != expected:
        print("Installing project dependencies (internet required on first setup)...", flush=True)
        run(PYTHON, "-m", "pip", "install", "--disable-pip-version-check", "-r", "requirements.txt", "-e", ".")
        stamp.write_text(expected, encoding="utf-8")
    run(PYTHON, "-c", "import streamlit, pypdf, faculty_assistant, yaml, dotenv, pymupdf, bidi")


def prepare_database():
    from faculty_assistant.config import database_path, load_settings
    from faculty_assistant.pilot import seed_pilot
    from faculty_assistant.storage import KnowledgeBase

    env_file = ROOT / ".env"
    if not env_file.exists():
        with env_file.open("x", encoding="utf-8") as file:
            file.write("# Local configuration; do not commit this file.\n")
            file.write(f"FACULTY_ADMIN_PASSWORD={secrets.token_urlsafe(18)}\n")
        print("Created .env with a private admin password. See .env to sign in.")

    path = database_path(load_settings()).resolve()
    if path.exists():
        print(f"Using existing knowledge base: {path}")
        return

    print("Preparing the staged Tehran University corpus (first run only)...", flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="faculty-seed-", dir=path.parent) as tmp:
        staged = Path(tmp) / "knowledge.sqlite3"
        kb = KnowledgeBase(staged)
        for name in ("manifest.csv", "manifest-supplement.csv", "manifest-policy.csv"):
            seed_pilot(kb, ROOT / "data" / "tehran-expanded" / name)
        count = len(kb.documents())
        if not path.exists():
            staged.rename(path)
            print(f"Knowledge base prepared with {count} documents: {path}")
        else:
            print(f"Using existing knowledge base: {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--setup-only", action="store_true", help="Prepare environment and data without starting the web server.")
    parser.add_argument("--port", type=int)
    parser.add_argument("--practice", action="store_true", help="Use an isolated fictional practice corpus (default port 8502).")
    parser.add_argument("--internal-ready", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    os.chdir(ROOT)
    if not args.internal_ready:
        environment()
        run(PYTHON, __file__, *sys.argv[1:], "--internal-ready")
        return
    if args.practice:
        from faculty_assistant.practice import seed_practice
        from faculty_assistant.storage import KnowledgeBase
        path = ROOT / ".runtime/practice.sqlite3"
        os.environ["FACULTY_DB"] = str(path)
        os.environ["FACULTY_PRACTICE"] = "1"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix="practice-seed-", dir=path.parent) as tmp:
                staged = Path(tmp) / "practice.sqlite3"
                seed_practice(KnowledgeBase(staged))
                if not path.exists():
                    staged.rename(path)
        seed_practice(KnowledgeBase(path))
        print(f"Fictional practice database: {path}")
    else:
        prepare_database()
    if args.setup_only:
        print("Setup complete.")
        return
    port = args.port if args.port is not None else (8502 if args.practice else 8501)
    print(f"Starting Faculty Knowledge Assistant: http://127.0.0.1:{port}", flush=True)
    run(sys.executable, "-m", "streamlit", "run", "ui/streamlit_app.py", "--server.address", "127.0.0.1", "--server.port", port, "--server.headless", "true", "--browser.gatherUsageStats", "false")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Assistant stopped.")
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"Launch failed: {exc}", file=sys.stderr)
        sys.exit(1)
