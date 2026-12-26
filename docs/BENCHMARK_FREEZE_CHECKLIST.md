# Tehran benchmark freeze checklist

**Blind-test custodian · Not yet named. Must be a person outside development. No blind questions or labels are to be created until this person is confirmed.**

**Second reviewer · Not yet named.** The protocol author and the audit author are not assigned either role by their feedback.

## Before corpus freeze

1. Name a custodian and a second reviewer. The custodian holds the blind questions and gold labels. The reviewer independently checks the labels and source mappings.
2. Obtain human timetable sign-off. Review the corrected fields, the AI visual follow-up, and a sample of the 180 nonempty OCR matches that were not viewed individually in that follow-up. If the sample reveals an error, inspect all 180. Record the sample, findings, and disposition in the [human review packet](TEHRAN_HUMAN_REVIEW_PACKET.md). The previous visual review was AI-assisted and is not human sign-off. Complete the [structured-field sample](TEHRAN_STRUCTURED_FIELDS_AUDIT.md) independently. One confirmed structured-field error expands that check to every scheduled row.
3. Replace the six Computer Architecture pages previously reserved for the blind benchmark. During PDF upload development, the full 104-page parent PDF briefly entered a disposable retrieval index and was present for one smoke query. No reserved excerpt was returned in the answer and no separate fact inspection was performed. Keep pages 18, 26, 28, 30, 36 and 40 out of blind eligibility unless the custodian confirms a narrower fact-level disposition. The PDF upload path now extracts the actual text of only development pages 3, 11 and 12 of that snapshot. These pages were used to validate import behavior. Keep replacement pages out of regression checks, retrieval inspections, prompt trials, and development question authoring.
4. Confirm the curriculum approval status and applicable entry years. They could not be established from the available mirror copy. Until they are verified, restrict academic claims to what the cited document states. The mirror filename is insufficient evidence of approval or applicability.
5. Inventory eligible independent fact families after all exclusions and human review. Before question writing, count multi-source families that have sufficient evidence in the frozen sources. If there are fewer than 16, reduce that slice and report its actual size. The two short RISC-V notes limit academic-plus-technical coverage. Continue to separate repeated offerings, known development facts, and unsourced curriculum links from eligible facts.

## Current decision

The timetable can move to human review. The corpus is unfrozen and the benchmark is not ready for test creation. There are no blind questions, gold labels, or blind results. The counts from previous development or smoke runs are historical.

The custodian can use `eval/custodian_run.py` after the freeze to capture the actual scoped ranking, structured and model candidates, answers, and provenance using a read-only backup of the supplied corpus. The unscoped ranking is a separate diagnostic and excluded from the recorded answer latency. The input file contains only IDs and questions. Store the resulting trace, gold labels and run-bound human judgments with the custodian. Use `eval/custodian_score.py` to score them offline and export only aggregate and slice metrics. [Execution and scoring instructions](TEHRAN_CUSTODIAN_SCORING.md)

A national graduate curriculum mirror is a candidate for the reviewer. The PDF has 476 pages and SHA-256 `e890eedc2e85eef33c4a9352a0e01d2cc8340e14df4d87b923cf835c2d0c75bd`. It was also obtained during initial source research. The reviewer must verify the official original, Tehran's cohort applicability, and eligible page ranges before staging passages. The candidate was kept outside the development index. [National curriculum mirror](https://syllab.ir/_media/programs/grad-cse.pdf)
