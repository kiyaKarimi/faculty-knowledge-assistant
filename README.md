# Persian Faculty Knowledge Assistant

A Persian assistant for faculty courses, schedules, instructors, prerequisites and regulations. It ingests PDF, TXT and Markdown into a versioned SQLite knowledge base and cites the active document, page and version. Streamlit provides question answering, document management and evaluation.

## Install and run

Use Python 3.11 or later. From the repository root:

```sh
python -m venv .venv
. .venv/bin/activate                  # PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -e .
python -m faculty_assistant.demo
python -m streamlit run ui/streamlit_app.py
```

The example corpus is fictional. Copy [.env.example](.env.example) to `.env` and set `FACULTY_ADMIN_PASSWORD` to enable document management. An authenticated administrator must confirm the source and contents of each new version. Set `FACULTY_DB` for a separate database. Configuration defaults are in [configs/default.yaml](configs/default.yaml).

## Optional model and sources

For Qwen2.5 3B Instruct or an API, set `LLM_BASE_URL` and `LLM_MODEL`, and `LLM_API_KEY` when required. Enable the synthesis checkbox in Streamlit to generate short Persian claims, each with a verified evidence identifier. Invalid generated claims are withheld or replaced by extractive evidence in the UI. Local endpoints incur no API charges. Remote services receive the question and excerpts and can charge according to their terms. [Local Qwen and E5 setup](docs/CONFIGURATION_AND_BEHAVIOUR.md)

The Tehran corpus contains staged table facts and rewritten excerpts, with source URLs and provenance in the manifests. Full PDF redistribution rights have not been verified. Technical reference excerpts have their respective licenses recorded in the manifest. PyMuPDF is available under AGPL or a commercial license. [Source provenance and permissions](docs/SOURCE_INTEGRATION_FA.md) · [Manifests](data/manifest.csv) · [PyMuPDF licensing](https://pymupdf.readthedocs.io/en/latest/about.html)

## Tests and development results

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

These are development results on ten fictional questions. The independently graded benchmark awaits a custodian, a second reviewer and a frozen corpus. [Raw runs and failure analysis](eval/REPORT.md) · [Freeze checklist](docs/BENCHMARK_FREEZE_CHECKLIST.md) · [Six bonus extensions](docs/BONUS_VERIFICATION_FA.md)

### Reproduce failures and boundaries

- Run `python eval/run.py` and inspect `q07` to verify the two citations for instructor and time.
- Run `python eval/support_smoke.py` to see the assistant abstain when an on-topic document gives a different attribute.
- Run `python eval/run.py --synthesize` and inspect the saved synthesis comparison. A model can abstain or fail validation even when the passage was retrieved.
- The [configuration guide](docs/CONFIGURATION_AND_BEHAVIOUR.md) covers noisy PDFs, entry-year verification, term scoping, and conversation limitations.

## Submission

The submission ZIP includes `faculty-knowledge-assistant.git.bundle` at its root. Extract it and run `git clone faculty-knowledge-assistant.git.bundle recovered-project` to restore the checkout. The GitHub URL is pending the repository owner's authorization. [فارسی · راهنمای دفاع](docs/DEFENSE_GUIDE_FA.md)
