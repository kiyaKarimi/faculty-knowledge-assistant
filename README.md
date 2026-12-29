# Persian Faculty Knowledge Assistant

A Persian assistant for faculty courses, schedules, instructors, prerequisites and regulations. It ingests PDF, TXT and Markdown into a versioned SQLite knowledge base and cites the active document, page and version. Streamlit provides question answering, document management and evaluation.

## Install and run

### One-command launcher

On Windows, double-click `run.cmd` or run `./run.cmd` from PowerShell. On Git Bash, macOS or Linux, run `bash run.sh`. The launcher creates `.venv` with Python 3.11+, installs dependencies on first use, initializes the staged Tehran University sources only when the configured database does not exist, and starts the app at `http://localhost:8501`. Existing databases and `.env` files are preserved. A new `.env` receives a random local administrator password; open that file to find it. The initial dependency installation requires internet access. To prepare without starting Streamlit, use `bash run.sh --setup-only` or `./run.cmd --setup-only`.

### Isolated practice mode (fictional sources)

Run `./run.cmd --practice` on Windows or `bash run.sh --practice` in Bash. Visit `http://127.0.0.1:8502`. This uses 19 fictional documents in `.runtime/practice.sqlite3`, without modifying the normal knowledge base on port 8501. The searchable development bank has 426 questions in 27 categories; it is available in the question tab and in `data/eval/question-bank-v2.jsonl`. It has no verified gold answers. To reproduce the coverage audit, run `python eval/question_bank_v2.py --audit` in the virtual environment. Never import these fictional documents into the staged Tehran corpus.

See [practice corpus details](data/practice/README.md) and [coverage audit and limitations](docs/QUESTION_BANK_V2_COVERAGE_FA.md).

### Manual setup

Use Python 3.11 or later. From the repository root:

```sh
python -m venv .venv
. .venv/bin/activate                  # PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -e .
python -m faculty_assistant.demo
python -m streamlit run ui/streamlit_app.py
```

The example corpus is fictional. Copy [.env.example](.env.example) to `.env` and set `FACULTY_ADMIN_PASSWORD` to enable document management. An authenticated administrator must confirm the source and contents of each new version. Set `FACULTY_DB` for a separate database. Configuration defaults are in [configs/default.yaml](configs/default.yaml).

Run Streamlit from the repository root so it loads `.streamlit/config.toml` and the bundled Vazirmatn font. The interface follows the browser's light or dark setting and works offline. [Design system](docs/DESIGN_SYSTEM_FA.md)

## Optional model and sources

For the current connection status, ChatGPT account limitations and a reproducible extractive-versus-model evaluation, see [model setup and evaluation](docs/MODEL_AND_EVALUATION_FA.md). The default setup does not require a language model. A live verification used DeepSeek through a local opencode bridge at `http://127.0.0.1:11437/v1`; the bridge and its agent template are in `scripts/opencode_bridge.py` and `configs/opencode-rag-agent.md`. It requires a local opencode installation, binds to localhost, denies tools and stores no API key.

For a manual exchange with the current ChatGPT conversation, open «بررسی دستی در همین گفت‌وگو» on the question page and download the question and retrieved evidence as Markdown. To export the 50-case development set, run `python scripts/chat_session_export.py --output reports/runs/chat-session-questions.md`. The manually authored answers and automatic lexical check are in `reports/runs/chat-session-answers.md` and `reports/runs/chat-session-score.md`. These do not connect Streamlit to ChatGPT, and the development set was previously seen. Never present these results as a blind benchmark or evidence of automated LLM integration.

For Qwen2.5 3B Instruct, DeepSeek through the local opencode bridge, or another Chat Completions endpoint, set `LLM_BASE_URL` and `LLM_MODEL`, and `LLM_API_KEY` when required. Enable the synthesis checkbox in Streamlit to generate short Persian claims, each with a verified evidence identifier. Invalid generated claims are withheld or replaced by extractive evidence in the UI. Local endpoints incur no API charges. Remote services receive the question and excerpts and can charge according to their terms. [Local Qwen and E5 setup](docs/CONFIGURATION_AND_BEHAVIOUR.md)

The Tehran corpus contains staged table facts and rewritten excerpts, with source URLs and provenance in the manifests. Full PDF redistribution rights have not been verified. Technical reference excerpts have their respective licenses recorded in the manifest. PyMuPDF is available under AGPL or a commercial license. [Source provenance and permissions](docs/SOURCE_INTEGRATION_FA.md) · [Manifests](data/manifest.csv) · [PyMuPDF licensing](https://pymupdf.readthedocs.io/en/latest/about.html)

## Held-out results

Two question sets were written by a separate AI agent that saw the corpus but neither the code nor the development questions. Each was run once against a committed version. A pass needs every fact, a correct citation for each, and no irrelevant citation.

| Set, first run | Retrieval | Recall@3 | Recall@5 | MRR@10 | Plain RAG passed | Full system passed | Correct abstentions, full |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | bm25 | 0.837 | 0.935 | 0.801 | 23/60 | 48/60 | 13/14 |
| 1 | char3 | 0.793 | 0.902 | 0.790 | 25/60 | 49/60 | 13/14 |
| 1 | fusion | 0.880 | 0.957 | 0.798 | 26/60 | 49/60 | 13/14 |
| 2 | bm25 | 0.842 | 0.895 | 0.799 | 15/50 | 39/50 | 12/12 |
| 2 | char3 | 0.855 | 0.934 | 0.809 | 15/50 | 39/50 | 12/12 |
| 2 | fusion | 0.882 | 0.934 | 0.837 | 16/50 | 39/50 | 12/12 |

In the historical first runs the 95th percentile answer time was below 50 ms on CPU, with no API cost. Later BM25 reruns on the corrected engine recorded 90.4 and 107.6 ms. Fixes made after these runs raise the same sets to 59/60 and 43/50, but those sets are no longer blind. No human has reviewed the labels. [Protocol, error analysis and limitations](docs/HELDOUT_EVALUATION_FA.md)

A live DeepSeek run through the local opencode bridge (`opencode/deepseek-v4.1-flash-free`, BM25, `eval/model_comparison.py`) kept 59/60 and 43/50 on the extractive path and reached 58/60 and 43/50 on the model-synthesis path. The model was actually called only 2 and 6 times; there were 0 connection errors and 1 validator rejection per set (`h46`, `k19`). Reported token totals were 15,880 and 48,314 and reported cost was $0.0; hardware and energy cost were not measured. These sets were already seen and labels are unreviewed. Raw results: `reports/runs/opencode-heldout.json`, `opencode-heldout2.json`, and the UI transcript `reports/runs/opencode-ui-transcript.md`. [Model setup, results and limitations](docs/MODEL_AND_EVALUATION_FA.md)

```sh
python eval/heldout.py
python eval/heldout.py --questions data/eval/heldout2.jsonl
```

## Tests and development results

On the 20 known Tehran development questions, BM25 and char3 currently pass 19 of 20 ([report](eval/REPORT.md)).

```sh
python -m pytest -q
python eval/run.py
python eval/run.py --hybrid          # configured E5 endpoint
python eval/run.py --synthesize      # configured Qwen or API
python eval/support_smoke.py
python eval/lifecycle.py
```

| Answer path | Retrieval | Recall@3 | Expected facts | Exact sources | Multi-document | Abstention | Invalid output | Mean time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Extractive | bm25 | 1.00 | 7/7 | 7/7 | 2/2 | 3/3 | 0 | 9.6 ms |
| Extractive | char3 | 1.00 | 7/7 | 7/7 | 2/2 | 3/3 | 0 | 10.0 ms |
| Extractive | hybrid | 1.00 | 7/7 | 7/7 | 2/2 | 3/3 | 0 | 1007.4 ms |
| Qwen 3B evidence selection | bm25 | 1.00 | 6/7 | 6/7 | 2/2 | 3/3 | 0 | 278.7 ms |
| Qwen 3B evidence selection | char3 | 1.00 | 6/7 | 6/7 | 2/2 | 3/3 | 0 | 288.8 ms |
| Qwen 3B grounded synthesis | bm25 | 1.00 | 6/7 | 6/7 | 2/2 | 3/3 | 1 | 5041.2 ms |
| Qwen 3B grounded synthesis | char3 | 1.00 | 6/7 | 6/7 | 2/2 | 3/3 | 1 | 2107.2 ms |

These are development results on ten fictional questions. A human-graded benchmark still needs a custodian and a second reviewer. [Raw runs and failure analysis](eval/REPORT.md) · [Freeze checklist](docs/BENCHMARK_FREEZE_CHECKLIST.md) · [Six bonus extensions](docs/BONUS_VERIFICATION_FA.md)

### Three open failures

Load the Tehran corpus first:

```sh
python -m faculty_assistant.pilot --manifest data/tehran-expanded/manifest.csv --manifest data/tehran-expanded/manifest-supplement.csv --manifest data/tehran-expanded/manifest-policy.csv
```

1. **Neighbouring sentence, unsigned division (`k11`).** Ask «در افزونهٔ M معماری RISC-V برای تقسیم بدون علامت از چه دستوری استفاده می‌شود؟». The answer cites the MULHU sentence instead of DIVU.
2. **Neighbouring sentence, CNN weights (`p11`).** `python eval/pilot.py` passes 19 of 20. The answer about kernel weights cites the sentence on weight sharing, not the sentence that states the weights are shared.
3. **Over-refusal on free-text rules.** `python eval/nearmiss.py` correctly refuses 23 of 24 unanswerable questions but cites the expected passage for only 6 of 16 answerable questions and prints the failing ones. Paraphrased regulation and technical questions often return "not enough evidence".

To demonstrate expected behaviour: `python eval/run.py` (`q07`, two citations), `python eval/support_smoke.py` (abstention on a different attribute). Replacing a document and asking about «نسخهٔ قبلی» cites the archived version with a warning. The [configuration guide](docs/CONFIGURATION_AND_BEHAVIOUR.md) covers noisy PDFs, term scoping and conversation limits.

## Submission

The final source snapshot is published at [kiyaKarimi/faculty-knowledge-assistant](https://github.com/kiyaKarimi/faculty-knowledge-assistant). It contains source code, fixtures, reports, and launchers but no local databases, credentials or model weights. Read `REPORT_FA.md` or the generated `Faculty_Knowledge_Assistant_Report.pdf` for current results and remaining requirements. [فارسی · راهنمای دفاع](docs/DEFENSE_GUIDE_FA.md)
