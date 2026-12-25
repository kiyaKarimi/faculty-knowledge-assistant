# Persian Faculty Knowledge Assistant

Course project for a Persian, citation-grounded assistant for an editable faculty knowledge base. The target domain is the University of Tehran, with openly licensed technical reading as supplementary material. The application includes a small University of Tehran development pilot in addition to the fictional smoke fixture.

## Architecture

```text
PDF / TXT / Markdown
        -> parser -> SQLite documents, source metadata, chunks and index revision
        -> active snapshot -> lexical retriever -> grounded excerpts -> Streamlit
                                                -> optional LLM evidence selector
```

The SQLite revision changes in the transaction that changes the document. An answer assembled from an obsolete snapshot is discarded. Existing SQLite databases gain the source metadata column on first open. Source records can carry institution, faculty, degree, entry years, term, URL, source type, verification status and permission notes. The trial loader records page-level provenance for manually checked rows. Institution-aware query filtering is still under development.

## Run locally

Use Python 3.11. Install from the repository root in editable mode so the configuration and demo documents stay together.

Linux and macOS:

```sh
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -e .
.venv/bin/python -m faculty_assistant.demo
.venv/bin/python -m streamlit run ui/streamlit_app.py
```

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -e .
.venv\Scripts\python.exe -m faculty_assistant.demo
.venv\Scripts\python.exe -m streamlit run ui/streamlit_app.py
```

Use a new SQLite path for a blank knowledge base. The defaults are in [configs/default.yaml](configs/default.yaml). To override them, copy the file and set `FACULTY_CONFIG` to the copy's path in your shell. For local options, copy [.env.example](.env.example) to `.env`. Use `FACULTY_DB` for the database path and `FACULTY_DEMO_DATA=1` for the fictional-data banner when using the demo. Keep private credentials in the ignored `.env` file. No model download is needed for extractive mode or tests.

## Model and sources

Extractive mode and the lexical baselines run on CPU. For optional model-backed evidence selection, configure a Chat Completions endpoint with JSON mode and set `LLM_BASE_URL` and `LLM_MODEL` in `.env`. Add `LLM_API_KEY` only if the endpoint requires it. Older `FACULTY_LLM_*` environment variable names are also accepted. A remote endpoint receives the question and retrieved excerpts. The prototype was evaluated with the quantized [Qwen Instruct model](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) under Apache-2.0 and [llama.cpp](https://github.com/ggml-org/llama.cpp/releases/tag/b7747). A local endpoint requires no API payment.

The documents in `data/demo/` and questions in `eval/questions.json` were written for this project and may be reused to reproduce the demo. Consult the [source plan](docs/SOURCE_INTEGRATION_FA.md) for the university documents, supplementary sources and their licenses. PDF parsing uses PyMuPDF (AGPL or a commercial license from Artifex). Review the [upstream licensing terms](https://pymupdf.readthedocs.io/en/latest/about.html) before distributing a packaged application. Page warnings flag unreadable or table-formatted extraction. Scanned PDFs require OCR. The local demo's administration tab has no authentication.

## University of Tehran pilot

From the repository root, set `FACULTY_DB` to a separate SQLite path in the shell or in `.env`. Then run:

```text
python -m faculty_assistant.pilot
python -m streamlit run ui/streamlit_app.py
python -X utf8 eval/pilot.py --compare-chunking
python -X utf8 eval/pilot.py --id p18
```

The question page exposes source URLs and the original PDF page on citations. The Evaluation tab reads saved pilot results. For presentation, try «زمان کلاس یادگیری ماشین در جدول چیست و F1 از دقت و بازیابی چطور ساخته می‌شود؟». The corpus and annotations do not assert official current prerequisites or regulations. [Source manifest](data/manifest.csv) · [PDF audit](docs/EXTRACTION_AUDIT.md) · [Error analysis](docs/ERROR_ANALYSIS.md)

### Expanded corpus for review

Use a fresh SQLite database to inspect the staged extracts. This keeps the expanded timetable separate from the existing development pilot.

```text
python -m faculty_assistant.pilot --db .runtime/tehran-expanded.sqlite3 --manifest data/tehran-expanded/manifest.csv --manifest data/tehran-expanded/manifest-supplement.csv
```

This combines the timetable, two Architecture MSc curriculum excerpts and RISC-V notes. The [staging log](reports/runs/m4-staging.md) lists the unresolved fields. Curriculum applicability, individual timetable rows and the mirror provenance require custodian review before a corpus freeze.


Run in the project virtual environment:

```text
python -m pytest -q
python eval/run.py
python eval/run.py --llm
```

The last command requires a configured model endpoint. The old fictional evaluation is a regression fixture. See the [initial evaluation report](eval/REPORT.md) and [saved milestone run](reports/runs/m1-verification.txt). Results on the university corpus and a frozen independent test set will be reported when available.

An alternate package index can be selected with `PIP_INDEX_URL`. Future embedding work can use a locally populated `HF_HOME` cache. The current implementation does not need a model hub connection at runtime.

## معرفی فارسی

دستیار دانش دانشکده روی اسناد قابل‌ویرایش پرسش فارسی می‌پذیرد و پاسخ را به گزیدهٔ منبع و نسخهٔ سند ارجاع می‌دهد. برای آزمایش بدون سرویس خارجی، نمونهٔ ساختگی را طبق بخش اجرا وارد کنید و بپرسید «پیش‌نیاز درس بینایی ماشین چیست و کلاس آن در کدام اتاق برگزار می‌شود؟». وضعیت مراحل و پوشش دانشگاه تهران در [سند پیشرفت](docs/PROGRESS.md) ثبت می‌شود.
