# Persian Faculty Knowledge Assistant

Course project for a Persian, citation-grounded assistant for an editable faculty knowledge base. The target domain is the University of Tehran, with openly licensed technical reading as supplementary material. The application includes a small University of Tehran development pilot in addition to the fictional smoke fixture.

## Architecture

```text
PDF / TXT / Markdown
        -> parser -> SQLite documents, source metadata, chunks and index revision
        -> active snapshot -> lexical retriever -> grounded excerpts -> Streamlit
                                                -> optional LLM evidence selector
```

The SQLite revision changes in the transaction that changes the document. An answer assembled from an obsolete snapshot is discarded. Source records can carry institution, faculty, degree, entry years, term, URL, source type, verification status and permission notes. The trial loader retains original page references, and institution and period constraints are applied before retrieval.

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

For the tested 3B model path, download `qwen2.5-3b-instruct-q4_k_m.gguf` from the [Qwen model repository](https://huggingface.co/Qwen/Qwen2.5-3B-Instruct-GGUF) and use [llama.cpp b13718](https://github.com/ggml-org/llama.cpp/releases/tag/b13718).

```text
llama-server -m qwen2.5-3b-instruct-q4_k_m.gguf --alias faculty-qwen3b --host 127.0.0.1 --port 11435 --ctx-size 3072 --parallel 1 --threads 2
```

Set `LLM_BASE_URL=http://127.0.0.1:11435/v1` and `LLM_MODEL=faculty-qwen3b`. CPU response time varies with the question and machine. The default configuration uses direct evidence extraction.

With a model configured, questions answerable from matching timetable rows still use the original source excerpts. The model selects evidence for other eligible questions from a bounded prompt. If the endpoint fails or produces invalid citations, Streamlit displays a warning and checks the same document snapshot directly. After a valid model abstention, Streamlit can display a single explicitly matching excerpt for the supported deadline, appeal-channel, payment, and CNN weight-sharing patterns. The interface labels this as an extractive response. The evaluation commands can measure the model path without this optional recovery.

When the requested fields differ across groups of one course, an unspecified group prompts a clarification. In the same Streamlit session, reply with the group number, for example `گروه ۲`. The app uses the original course, institution, and term. If the knowledge base changes before you reply, it asks for the full question again. You can also explicitly ask about several groups in one question. If records with the same institution, term, course, group and track disagree on a requested field, the interface displays the conflicting excerpts with their source references.

For optional hybrid retrieval, configure an OpenAI-compatible embeddings endpoint serving multilingual E5 and set `EMBEDDING_BASE_URL` and `EMBEDDING_MODEL`. The app sends E5's `query:` and `passage:` inputs to that endpoint. Choose the hybrid option in Streamlit once the endpoint is configured. A local example using a [quantized multilingual E5 small model](https://huggingface.co/keisuke-miyako/multilingual-e5-small-gguf-q8_0) with llama.cpp follows.

```text
llama-server -m multilingual-e5-small-Q8_0.gguf --alias faculty-e5 --host 127.0.0.1 --port 11436 --embedding --pooling mean --ctx-size 4096 --parallel 1
```

In `.env`, set `EMBEDDING_BASE_URL=http://127.0.0.1:11436/v1` and `EMBEDDING_MODEL=faculty-e5`. Hybrid retrieval fuses the ranks with reciprocal rank fusion at offset 5 for the app's short candidate lists. BM25 is the default based on the development comparison.

The documents in `data/demo/` and questions in `eval/questions.json` were written for this project and may be reused to reproduce the demo. Consult the [source plan](docs/SOURCE_INTEGRATION_FA.md) for the university documents, supplementary sources and their licenses. PDF parsing uses PyMuPDF (AGPL or a commercial license from Artifex). Review the [upstream licensing terms](https://pymupdf.readthedocs.io/en/latest/about.html) before distributing a packaged application. Page warnings flag unreadable or table-formatted extraction. Scanned PDFs require OCR. The local demo's administration tab has no authentication.

## University of Tehran pilot

From the repository root, set `FACULTY_DB` to a separate SQLite path in the shell or in `.env`. Then run:

```text
python -m faculty_assistant.pilot
python -m streamlit run ui/streamlit_app.py
python -X utf8 eval/pilot.py --compare-chunking
python -X utf8 eval/pilot.py --id p18
```

The question page exposes source URLs and the original PDF page on citations. Open a citation to see its supporting quote highlighted in the indexed passage when it matches exactly. Otherwise the quote and passage are displayed with separate labels. The Evaluation tab reads saved pilot results. For presentation, try «زمان کلاس یادگیری ماشین در جدول چیست و F1 از دقت و بازیابی چطور ساخته می‌شود؟». The corpus and annotations do not assert official current prerequisites or regulations. [Source manifest](data/manifest.csv) · [PDF audit](docs/EXTRACTION_AUDIT.md) · [Error analysis](docs/ERROR_ANALYSIS.md)

### Expanded corpus for review

Use a fresh SQLite database to inspect the staged extracts. This keeps the expanded timetable separate from the existing development pilot.

```text
python -m faculty_assistant.pilot --db .runtime/tehran-expanded.sqlite3 --manifest data/tehran-expanded/manifest.csv --manifest data/tehran-expanded/manifest-supplement.csv --manifest data/tehran-expanded/manifest-policy.csv
```

This combines the timetable, three Architecture MSc curriculum development excerpts, RISC-V notes, and three summaries from the university's published education procedures. Set `FACULTY_DB=.runtime/tehran-expanded.sqlite3` before starting Streamlit to use the same database. The [freeze checklist](docs/BENCHMARK_FREEZE_CHECKLIST.md) tracks independent sign-off and outstanding scope decisions.

The administration tab imports text PDFs up to 120 pages. Timetable extraction validates the weekday, start/end and field headers before assigning text to cells. It was checked with the 1405 first-semester timetable and both 1404 timetables, plus a compatible page with a different checksum. Incompatible grids and scanned pages require review. The recognized 104-page curriculum PDF is read page by page and its available text retains the original page numbers. For a database that indexed a partial copy, select **Replace**, choose the existing curriculum document and upload the same PDF again to refresh its excerpts.

A curriculum question naming a course can cite its unit count, prerequisite or co-requisite directly from the extracted row. An explicit dash is reported as printed. A blank field yields insufficient evidence. If active sources disagree, the answer presents the conflicting citations. These answers describe the cited document. Confirm applicability to the student's entry year separately.

The assistant can list required, elective and compensatory courses when the chart marks those categories. In a combined list request it identifies categories with missing evidence. Syllabus questions can use a course description in a compatible PDF or a text paragraph starting with `سرفصل درس <نام درس>؛`. A document-level syllabus and the syllabus for a specific offering can have different scopes.

For a combined question, ask the timetable part first and introduce the second part with `و طبق چارت`. The two parts keep separate term and entry-year constraints. If only one part has evidence, the answer identifies the missing part and cites the evidence it has.

For other text PDFs using the supported required-course or elective table layouts, select **چارت درسی** as the document type when uploading. The parser checks column headings and row numbers on each page. Unrecognized table pages carry a warning. A compatible source can be indexed with its own page numbers even if the PDF does not match the known snapshot checksum.

For a question with an explicit entry year, the assistant requires matching entry-year metadata on the source. It checks a requested term separately when both appear. The imported curriculum mirror has no verified entry years, so it can support document-content questions and yields insufficient evidence for cohort-specific claims.

In the administration form, open the optional scope section to register an institution, term, entry years and source type for an upload. Citations identify manually registered scope. When replacing such a file, enter the new version's scope again. Leave the section blank for automatic metadata on recognized PDF snapshots.

A university- or term-specific question requires eligible source metadata. An unverified replacement cannot support that scope. Tehran's compact semester codes are accepted in questions, for example `نیمسال ۴۰۵۱` for the first semester of 1405.

Questions about a course's exam, class time or classroom require evidence for the named course or code. When the course has no matching timetable entry, the assistant asks for the complete name or course code.

For a classroom or meeting-time question with a named weekday, the timetable must also show a meeting on that weekday. If only some of the requested days have entries, the answer states that evidence is incomplete.

If active terms give different values for a requested timetable field, the assistant lists the terms and asks for the complete question with an exact term. Group clarification takes place within the available term.

The downloadable release ZIP includes `faculty-knowledge-assistant.git.bundle` at its root. Extract the ZIP and use `git clone faculty-knowledge-assistant.git.bundle recovered-project` to recreate a working checkout with its history.

## Verification

Run in the project virtual environment:

```text
python -m pytest -q
python eval/run.py
python eval/run.py --llm
python eval/lifecycle.py
python eval/pilot.py --hybrid
python eval/pilot.py --llm --method bm25
```

The model and hybrid commands require their respective local or remote endpoints. The model-enabled evaluation counts actual model calls and matches resolved from structured evidence. It leaves recovery disabled so endpoint and citation errors remain visible. The fictional and pilot evaluations are development fixtures. See the [development verification report](docs/DEVELOPMENT_VERIFICATION_FA.md) and [initial evaluation report](eval/REPORT.md). The independent benchmark awaits a custodian and reviewer.

The pilot also reports evidence recall within the excerpts forwarded to the model. Compare it with ranking and citation recall to locate missing evidence before or after the model receives it.

The lifecycle check creates fresh temporary databases for a fictional timetable and a fictional regulation. It records the active revision, ranking or structured candidates, emitted answer, citations and index-update time after add, replace, delete and restore. Every run also checks that a deletion targeting an older document version leaves the index intact. BM25 and char3 run by default. To include a configured embeddings endpoint, use `python eval/lifecycle.py --method bm25 --method char3 --method hybrid`.

After the freeze, the custodian can capture the real answer path with the following command in their own workspace.

```text
python eval/custodian_run.py --questions QUESTIONS.jsonl --db FROZEN.sqlite3 --out RUN.json --method bm25
```

Each input line contains the two strings `id` and `question`. The output contains ranked passages, scoped candidate IDs, model input when enabled, returned citations, latency, answer action, and hashes of the question file and active corpus. It uses a read-only copy of the supplied SQLite snapshot. Keep the output with the custodian because it contains questions and evidence text. Use `--system-ref` to identify a locked source archive without Git metadata. Add `--llm` only for an endpoint approved to receive those questions. The capture records system output for later independent grading.

For an independent run, record the active corpus hash with `--corpus-sha256-only` before question writing. Use `--expect-corpus-sha256` and `--expect-commit` during evaluation to enforce the recorded hash and clean Git commit. The custodian can then score the saved trace offline with `eval/custodian_score.py`. The scorer verifies the file hashes and human judgments and exports aggregate and slice metrics. [Gold and judgment schemas, commands and metric definitions](docs/TEHRAN_CUSTODIAN_SCORING.md)

An alternate package index can be selected with `PIP_INDEX_URL`. The application can run offline with local model files and endpoints.

## معرفی فارسی

دستیار دانش دانشکده روی اسناد قابل‌ویرایش پرسش فارسی می‌پذیرد و پاسخ را به گزیدهٔ منبع و نسخهٔ سند ارجاع می‌دهد. برای آزمایش بدون سرویس خارجی، نمونهٔ ساختگی را طبق بخش اجرا وارد کنید و بپرسید «پیش‌نیاز درس بینایی ماشین چیست و کلاس آن در کدام اتاق برگزار می‌شود؟». وضعیت مراحل و پوشش دانشگاه تهران در [سند پیشرفت](docs/PROGRESS.md) ثبت می‌شود.

[راهنمای دفاع فارسی](docs/DEFENSE_GUIDE_FA.md) فرمان‌های نصب و بازاجرای خطا و مسیر نمایش مقایسه در Streamlit را فهرست می‌کند.

## Conversation behaviour and document review

Greetings and thanks are removed before search. Messages about distress or self-harm get a fixed reply that points to the university counselling centre and emergency number 115. Private contact details, exam questions and calendar dates that are not in the sources are refused in plain words. A course name alone prompts a question about what is wanted. Follow-ups such as «کلاسش» use the last course. Timetable rows can be listed by teacher, room or weekday, up to 15 at a time. An uploaded row without institution or term that contradicts the timetable is reported as a conflict.

The query normalizer handles common class spelling variants such as «کلاص», academic Finglish such as `kelas NLP kojast`, the course alias «ان ال پی», and conversational grade appeals such as «به نمرم اعتراض دارم». For timetable questions, if the exact match fails, the assistant scores the words in the question against course titles in the requested timetable. Adjacent letter swaps count as one edit, and Persian and Roman spellings share a phonetic comparison. New course titles are available as soon as the timetable is indexed. Weak matches are declined and near ties ask for clarification. The assistant uses the normal timetable lookup to resolve the requested group and cite the source.

Supported English timetable forms include `Where is the NLP class?` and `Who teaches yadgiri mashin?`. The romanization is intended for spelling variation and mixed scripts. General translation of course names, for example from `machine learning` to «یادگیری ماشین», would require bilingual aliases or a multilingual model.

Set `FACULTY_ADMIN_PASSWORD` in the server environment or the project’s local `.env` to enable document management. Reading indexed sources remains available without the password. An administrator must review the source and confirm publication for each added or replaced file. The assistant cites text as it appears in the indexed sources. An administrator is responsible for that content check and for reviewing any documents imported before this gate was added. Keep credentials outside Git.
