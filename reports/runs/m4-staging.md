# Staged corpus verification

This is an audit candidate and development verification. No blind dataset was generated.

## Timetable extraction

```text
$ python -X utf8 scripts/stage_tehran_schedule.py /workspace/scratch/utpdf0.pdf --out data/tehran-expanded
Consider using the pymupdf_layout package for a greatly improved page layout analysis.
Pages: 10
Staged rows, including repeated track rows: 139
Distinct code–section pairs: 99
Page 1: 19 staged rows, 7 reading-order corrections, 0 unresolved fields or omitted rows
  row 8, 8111031/01: column 7: '1:630' -> '16:30'
  row 8, 8111031/01: column 11: '1:630' -> '16:30'
  row 16, 8111025/01: column 9: '1:630' -> '16:30'
  row 16, 8111025/01: column 13: '1:630' -> '16:30'
  row 19, 8111021/07: column 9: '1:630' -> '16:30'
  row 19, 8111021/07: column 13: '1:630' -> '16:30'
  row 20, 8111021/06: column 7: '1:630' -> '16:30'
Page 2: 16 staged rows, 8 reading-order corrections, 0 unresolved fields or omitted rows
  row 7, 8101084/01: column 8: '1:630' -> '16:30'
  row 7, 8101084/01: column 12: '1:630' -> '16:30'
  row 10, 8101615/01: column 7: '1:630' -> '16:30'
  row 10, 8101615/01: column 11: '1:630' -> '16:30'
  row 11, 8101121/01: column 10: '1:630' -> '16:30'
  row 11, 8101121/01: column 14: '1:630' -> '16:30'
  row 15, 8111012/01: column 9: '1:630' -> '16:30'
  row 15, 8111012/01: column 13: '1:630' -> '16:30'
Page 3: 13 staged rows, 0 reading-order corrections, 0 unresolved fields or omitted rows
Page 4: 14 staged rows, 6 reading-order corrections, 0 unresolved fields or omitted rows
  row 6, 8111042/01: column 9: '1:630' -> '16:30'
  row 6, 8111042/01: column 13: '1:630' -> '16:30'
  row 9, 8111007/01: column 7: '1:630' -> '16:30'
  row 9, 8111007/01: column 11: '1:630' -> '16:30'
  row 14, 8111041/01: column 7: '1:630' -> '16:30'
  row 14, 8111041/01: column 11: '1:630' -> '16:30'
Page 5: 19 staged rows, 14 reading-order corrections, 0 unresolved fields or omitted rows
  row 6, 8101187/01: column 9: '1:630' -> '16:30'
  row 6, 8101187/01: column 13: '1:630' -> '16:30'
  row 7, 8101834/01: column 9: '1:630' -> '16:30'
  row 7, 8101834/01: column 13: '1:630' -> '16:30'
  row 8, 8111042/01: column 9: '1:630' -> '16:30'
  row 8, 8111042/01: column 13: '1:630' -> '16:30'
  row 12, 8111092/01: column 9: '1:630' -> '16:30'
  row 12, 8111092/01: column 13: '1:630' -> '16:30'
  row 16, 8101429/01: column 8: '1:630' -> '16:30'
  row 16, 8101429/01: column 12: '1:630' -> '16:30'
  row 18, 8101344/01: column 7: '1:630' -> '16:30'
  row 18, 8101344/01: column 11: '1:630' -> '16:30'
  row 19, 8101345/01: column 9: '1:630' -> '16:30'
  row 19, 8101345/01: column 13: '1:630' -> '16:30'
Page 6: 13 staged rows, 6 reading-order corrections, 0 unresolved fields or omitted rows
  row 7, 8111423/01: column 7: '1:630' -> '16:30'
  row 7, 8111423/01: column 11: '1:630' -> '16:30'
  row 13, 8111092/01: column 9: '1:630' -> '16:30'
  row 13, 8111092/01: column 13: '1:630' -> '16:30'
  row 14, 8111101/01: column 9: '1:630' -> '16:30'
  row 14, 8111101/01: column 13: '1:630' -> '16:30'
Page 7: 14 staged rows, 6 reading-order corrections, 0 unresolved fields or omitted rows
  row 8, 8111423/01: column 7: '1:630' -> '16:30'
  row 8, 8111423/01: column 11: '1:630' -> '16:30'
  row 9, 8101834/01: column 9: '1:630' -> '16:30'
  row 9, 8101834/01: column 13: '1:630' -> '16:30'
  row 15, 8111021/09: column 8: '1:630' -> '16:30'
  row 15, 8111021/09: column 12: '1:630' -> '16:30'
Page 8: 11 staged rows, 3 reading-order corrections, 1 unresolved fields or omitted rows
  row 9, 8111021/02: column 7: '1:630' -> '16:30'
  row 10, 8101964/01: column 9: '1:630' -> '16:30'
  row 10, 8101964/01: column 13: '1:630' -> '16:30'
  row 9, 8111021/02: سه‌شنبه: time pair '15:..', '16:30'
Page 9: 7 staged rows, 1 reading-order corrections, 0 unresolved fields or omitted rows
  row 8, 8111021/13: column 11: '1:630' -> '16:30'
Page 10: 13 staged rows, 4 reading-order corrections, 0 unresolved fields or omitted rows
  row 9, 8111423/01: column 7: '1:630' -> '16:30'
  row 9, 8111423/01: column 11: '1:630' -> '16:30'
  row 10, 8101931/01: column 10: '1:630' -> '16:30'
  row 10, 8101931/01: column 14: '1:630' -> '16:30'
```

## Ingestion and regression verification

```text
$ python --version
Python 3.11.18
$ python -m pytest -q
...........................                                              [100%]
27 passed in 3.44s
$ python -X utf8 eval/pilot.py --compare-chunking
bm25 19 / 20 same answers and lifecycle
char3 19 / 20 same answers and lifecycle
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
Staged documents by type: {'learning': 2, 'schedule': 10, 'curriculum': 2}
Chunks: 147
Source retrieval inspection: درس پردازش زبان طبیعی کد 8101573 | candidate ut-4051-stage-p05 | rank 1
Source retrieval inspection: دروس تخصصی الزامی معماری سیستم‌های کامپیوتری | candidate ut-ca-curriculum-p11 | rank 1
Source retrieval inspection: ثبات x0 در RV32I | candidate rv32i-reference-fa | rank 1
```
