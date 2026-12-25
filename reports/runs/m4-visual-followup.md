# Tehran timetable visual audit follow-up

The supplied AI visual review of 88 flagged cells found 87 matches and one parenthesis error. It also identified the page 4 note-column heading as «توضیحات». The 180 prior nonempty OCR matches were outside that item-by-item visual pass. Independent human sign-off is still pending.

| Location | Fix in the extractor | Regenerated output |
|---|---|---|
| Page 1, 8101646/01, title | A bracket and number on a separate visual line inherit RTL when they close an open parenthesis in a Persian cell. | The title ends with `الکترونیک 1)`. |
| Page 4, 8101501/01, note | Read the physical header above the body column on each page. | The row uses `توضیحات`. The page 5 counterpart keeps its prerequisite/co-requisite label. |

Both fields were checked against fresh renders of the pinned PDF. Regeneration changed only the two identified rows and did not add or delete row keys. The unresolved Tuesday time on page 8 remains excluded. See the [blind-test exclusions](../../docs/TEHRAN_BLIND_EXCLUSIONS.md) for all development-visible facts requested in the follow-up.

## Verification

```text
$ python --version
Python 3.11.18
$ python -X utf8 scripts/stage_tehran_schedule.py <pinned-schedule.pdf> --out data/tehran-expanded
Pages: 10
Staged rows, including repeated track rows: 139
Distinct code–section pairs: 99
$ python -m pytest -q
..........................................................               [100%]
58 passed in 2.75s
$ python -X utf8 eval/pilot.py --compare-chunking
bm25 19 / 20 same answers and lifecycle
char3 19 / 20 same answers and lifecycle
Changed rows only: [(1, '8101646', '01'), (4, '8101501', '01')]
$ python -m faculty_assistant.pilot --db <fresh-db> --manifest data/tehran-expanded/manifest.csv --manifest data/tehran-expanded/manifest-supplement.csv
riscv-m-reference-fa: riscv-m-reference-fa.md
rv32i-reference-fa: rv32i-reference-fa.md
ut-4051-stage-p01: ut-4051-stage-p01.md
ut-4051-stage-p02: ut-4051-stage-p02.md
ut-4051-stage-p03: ut-4051-stage-p03.md
ut-4051-stage-p04: ut-4051-stage-p04.md
ut-4051-stage-p05: ut-4051-stage-p05.md
ut-4051-stage-p06: ut-4051-stage-p06.md
ut-4051-stage-p07: ut-4051-stage-p07.md
ut-4051-stage-p08: ut-4051-stage-p08.md
ut-4051-stage-p09: ut-4051-stage-p09.md
ut-4051-stage-p10: ut-4051-stage-p10.md
ut-ca-curriculum-p03: ut-ca-curriculum-p03.md
ut-ca-curriculum-p11: ut-ca-curriculum-p11.md
ut-ca-curriculum-p12: ut-ca-curriculum-p12.md
Staged documents by type: {'learning': 2, 'schedule': 10, 'curriculum': 3}
Chunks: 151
```
