# Custodian scoring workflow

## Run the locked system

The independent custodian holds the questions and gold file. A second reviewer checks the labels and source mappings. Use a fresh project copy and the agreed corpus, system revision, prompt and model configuration. See the [freeze checklist](BENCHMARK_FREEZE_CHECKLIST.md).

```text
python eval/custodian_run.py --db FROZEN.sqlite3 --corpus-sha256-only
git rev-parse HEAD
python eval/custodian_run.py --questions QUESTIONS.jsonl --db FROZEN.sqlite3 --out RUN.json --method bm25 --expect-commit FULL_COMMIT --expect-corpus-sha256 CORPUS_HASH
python eval/custodian_score.py --run RUN.json --gold GOLD.json --judgments JUDGMENTS.json --out SCORE.json
```

Record the hash and full commit at the independent freeze. Keep the database, questions and results outside the clean checkout. The first command only reads the corpus snapshot and can run before questions exist. The evaluation stops before answering if the checkout is dirty, the commit differs or the active corpus hash differs. Record the agreed runtime and model settings separately. For a source archive without Git, verify the archive checksum externally and record it with `--system-ref`.

For a paired comparison, add `--baseline-run BASELINE_RUN.json --baseline-judgments BASELINE_JUDGMENTS.json`. Both runs must use the same question bytes, active corpus and gold file. Create separate human judgments for each run. Keep the questions, run traces, gold and judgments in the custodian's workspace. The scorer exports aggregate and slice results plus file checksums. Small slices and small fact-family counts should be reported descriptively.

Add `--require-retrieval-only` for the controlled baseline comparison at defense. The scorer requires different retrieval methods, the same clean Git revision or verified archive reference, and matching recorded settings, answer model name and system prompt. The selected retriever is compared using the explicit method recorded in the run. The report includes both sets of metrics, the paired correctness difference and checksums for the settings and prompt. The custodian still records endpoint and model artifact versions because the scorer compares the model names recorded by the runner.

## Gold and human judgments

`GOLD.json` contains `version` if one is assigned, `question_file_sha256`, `corpus_sha256`, and `items`. For each item, provide:

- `id`, `family`, and `slice` as strings. Give questions that depend on the same underlying fact the same family.
- `action` as `answer`, `partial`, `abstain`, `clarify`, or `conflict`.
- `claims` as a list of objects with `id`, `essential`, and `evidence_groups`. A group requires all its spans. Any one group suffices for that claim. Each span uses `doc`, the integer indexed `version`, source `page` or null, and exact `span`. For a table atom, also provide `row` or `column` and independently judged `approved_chunk_ids`. These IDs identify passages that preserve the row and attribute association.
- Optional `passage_relevance` as a list of objects with `chunk_id` and a fixed grade of 0, 1, or 2. Pool the methods' leading passages and grade them without showing which method retrieved them. Use the same candidate grades for each run. Every actual top-ten passage must have a pooled grade when nDCG is requested.

`JUDGMENTS.json` contains `run_sha256` for the exact saved trace bytes, `gold_sha256` for the exact gold bytes, and `items`. For each item, provide:

- `id` and a human `correctness` grade of 0, 0.5 or 1. Assign zero for a wrong action, a malformed output or an error. For a useful answer with missing essentials, apply the agreed half-credit rubric.
- `claim_support` entries with `claim`, one-based `citation` position in the saved response, and Boolean `supports`. Record every citation against its intended claim. For a citation attached to an unsupported assertion outside the gold claims, use `claim: null` and `supports: false`. Grade what the citation actually supports in the response.
- Optional `citation_errors` using `invalid_id`, `wrong_page_or_version`, `unrelated_claim`, and `external_as_university`.

A plain-text citation is matched using its frozen chunk identity and normalized span. For table evidence, the reviewed row and attribute association is also required. An alternate cited passage that accurately paraphrases the same claim needs its own accepted evidence span in the gold.

## Metric definitions

- Claim Recall@5 counts each essential claim once after checking its alternative groups. All-evidence Recall@5 counts questions whose essential claims are all covered. MRR@10 credits the first retrieved passage containing any required evidence span. For standard nDCG@10, the ideal ranking uses the fixed pooled grades and the gain is `2^grade - 1`.
- Retrieval metrics use the application's actual post-filter ranking. A question resolved directly from structured evidence can bypass ranking and is counted separately. Unreturned ranks receive no gain. The unscoped diagnostic ranking is separate and excluded from these scores and answer latency.
- Citation precision uses human claim–citation judgments. Citation recall checks whether an essential claim has a complete evidence group in the citations that the reviewer marked as supporting it. The tool also detects citation IDs or quotes that do not match the recorded corpus.
- Correctness, action accuracy, abstention, latency, and errors are reported separately. An error contributes zero to correctness and does not count as an abstention. The paired correctness interval uses 2,000 resamples of fact families and reports no interval when only one family is available.
- The report tracks denominators for each dimension and omits rates whose denominators are zero. Lifecycle, operational profiling and the course's 100-point grading rubric use separate review evidence.

## Four development configurations on the frozen benchmark

Once the confirmed custodian supplies their question file, run the two lexical
retrievers in both extractive and synthesis mode from a clean checkout.

```sh
python eval/custodian_run.py --matrix --questions QUESTIONS.jsonl --db FROZEN.sqlite3 --out RUNS --expect-commit COMMIT --expect-corpus-sha256 CORPUS_SHA256
```

The new output directory contains four run files. Use the same gold labels and
separate run-bound judgments to score each file with the scorer above.
The [input schema](../schemas/custodian-question.schema.json) applies to each
JSONL line. No questions or labels are included here.
