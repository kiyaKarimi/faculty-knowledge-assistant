# Tehran schedule candidate · post-audit evidence and review worksheet

**Status:** Pending independent human review. Keep this candidate out of the frozen benchmark until approval.

## Changes and checks

- All ten pages were regenerated from the same pinned PDF. Every nonblank glyph belongs to at most one body cell, based on the centre of its bounding box. Visual positions and the Unicode bidirectional algorithm reconstruct Persian and mixed numeric text. Parenthetical text stays within its source cell.
- The result contains 139 page–code–group rows and 99 distinct code–group pairs. The log contains 31 cell-overhang warnings. These are geometric warnings. p8 8111021/02 has one incomplete Tuesday time in the source and remains withheld.
- Regression assertions cover all 12 reported instructors, the reported room, exam, capacity and share values, all 9 previously empty titles, and preservation of row keys. The rest of the 38 title findings can be traced in the worksheet below.
- Architecture curriculum page 11 retains the prerequisite/co-requisite dash notation and the first row of Required Table 2. Page 12 includes the remaining rows and the choose-three-to-seven rule. Curriculum scope and entry-cohort applicability still need confirmation.
- Raster comparison covers all 417 title, instructor and note cells. There were 180 normalized nonempty OCR matches, 149 cells with no text in either result, and 88 cells requiring review. An OCR match is supporting evidence, and a mismatch can reflect a recognition failure or an extraction problem.

## Reproduction

```text
python -X utf8 scripts/stage_tehran_schedule.py <pinned-schedule.pdf> --out data/tehran-expanded
python -X utf8 scripts/check_schedule_raster.py <pinned-schedule.pdf> --tessdata <directory-containing-fas.traineddata> --out .runtime/tehran-raster-audit
```

The optional raster comparison uses Tesseract with the Persian model and renders each field from the PDF image. For disagreements it runs a second comparison on the isolated cell. Use a fresh SQLite database for the regenerated manifest so an earlier staging run remains available as a historical snapshot.

## Geometry and review logs

```text
Consider using the pymupdf_layout package for a greatly improved page layout analysis.
Pages: 10
Staged rows, including repeated track rows: 139
Distinct code–section pairs: 99
Page 1: 19 staged rows, 5 cell-overhang warnings, 0 unresolved fields or omitted rows
  row 15, 8101646/01: column 15: 27 glyph bounding boxes cross the cell boundary
  row 15, 8101646/01: column 19: 36 glyph bounding boxes cross the cell boundary
  row 17, 8101647/01: column 19: 53 glyph bounding boxes cross the cell boundary
  row 19, 8111021/07: column 2: 23 glyph bounding boxes cross the cell boundary
  row 20, 8111021/06: column 2: 23 glyph bounding boxes cross the cell boundary
Page 2: 16 staged rows, 5 cell-overhang warnings, 0 unresolved fields or omitted rows
  row 13, 8101863/01: column 4: 14 glyph bounding boxes cross the cell boundary
  row 14, 8101108/01: column 4: 14 glyph bounding boxes cross the cell boundary
  row 16, 8111021/03: column 2: 23 glyph bounding boxes cross the cell boundary
  row 17, 8111021/04: column 2: 23 glyph bounding boxes cross the cell boundary
  row 17, 8111021/04: column 19: 44 glyph bounding boxes cross the cell boundary
Page 3: 13 staged rows, 1 cell-overhang warnings, 0 unresolved fields or omitted rows
  row 14, 8111021/01: column 2: 23 glyph bounding boxes cross the cell boundary
Page 4: 14 staged rows, 2 cell-overhang warnings, 0 unresolved fields or omitted rows
  row 12, 8101640/01: column 15: 29 glyph bounding boxes cross the cell boundary
  row 12, 8101640/01: column 19: 49 glyph bounding boxes cross the cell boundary
Page 5: 19 staged rows, 1 cell-overhang warnings, 0 unresolved fields or omitted rows
  row 19, 8101345/01: column 19: 40 glyph bounding boxes cross the cell boundary
Page 6: 13 staged rows, 5 cell-overhang warnings, 0 unresolved fields or omitted rows
  row 6, 8101920/01: column 19: 40 glyph bounding boxes cross the cell boundary
  row 11, 8101946/01: column 19: 36 glyph bounding boxes cross the cell boundary
  row 12, 8111021/08: column 2: 23 glyph bounding boxes cross the cell boundary
  row 12, 8111021/08: column 15: 19 glyph bounding boxes cross the cell boundary
  row 14, 8111101/01: column 15: 19 glyph bounding boxes cross the cell boundary
Page 7: 14 staged rows, 2 cell-overhang warnings, 0 unresolved fields or omitted rows
  row 4, 8101920/01: column 19: 40 glyph bounding boxes cross the cell boundary
  row 12, 8101951/01: column 15: 29 glyph bounding boxes cross the cell boundary
Page 8: 11 staged rows, 2 cell-overhang warnings, 1 unresolved fields or omitted rows
  row 6, 8101963/01: column 15: 25 glyph bounding boxes cross the cell boundary
  row 12, 8101414/01: column 19: 27 glyph bounding boxes cross the cell boundary
  row 9, 8111021/02: سه‌شنبه: time pair '15:..', '16:30'
Page 9: 7 staged rows, 1 cell-overhang warnings, 0 unresolved fields or omitted rows
  row 5, 8101946/01: column 19: 36 glyph bounding boxes cross the cell boundary
Page 10: 13 staged rows, 7 cell-overhang warnings, 0 unresolved fields or omitted rows
  row 5, 8111071/01: column 3: 16 glyph bounding boxes cross the cell boundary
  row 6, 8111068/01: column 15: 10 glyph bounding boxes cross the cell boundary
  row 7, 8101511/01: column 3: 16 glyph bounding boxes cross the cell boundary
  row 8, 8111098/01: column 3: 16 glyph bounding boxes cross the cell boundary
  row 9, 8111423/01: column 3: 16 glyph bounding boxes cross the cell boundary
  row 13, 8101835/01: column 3: 16 glyph bounding boxes cross the cell boundary
  row 14, 8111112/01: column 3: 16 glyph bounding boxes cross the cell boundary
```

```text
Consider using the pymupdf_layout package for a greatly improved page layout analysis.
Consider using the pymupdf_layout package for a greatly improved page layout analysis.
Consider using the pymupdf_layout package for a greatly improved page layout analysis.
Page 1: {'agrees': 25, 'agrees_isolated': 2, 'both_empty': 20, 'review': 10}
Page 2: {'agrees': 19, 'agrees_isolated': 0, 'both_empty': 18, 'review': 11}
Page 3: {'agrees': 15, 'agrees_isolated': 3, 'both_empty': 15, 'review': 6}
Page 4: {'agrees': 11, 'agrees_isolated': 4, 'both_empty': 15, 'review': 12}
Page 5: {'agrees': 14, 'agrees_isolated': 4, 'both_empty': 19, 'review': 20}
Page 6: {'agrees': 20, 'agrees_isolated': 1, 'both_empty': 13, 'review': 5}
Page 7: {'agrees': 18, 'agrees_isolated': 2, 'both_empty': 15, 'review': 7}
Page 8: {'agrees': 14, 'agrees_isolated': 0, 'both_empty': 12, 'review': 7}
Page 9: {'agrees': 5, 'agrees_isolated': 4, 'both_empty': 9, 'review': 3}
Page 10: {'agrees': 17, 'agrees_isolated': 2, 'both_empty': 13, 'review': 7}
```

## Regression and fresh-ingestion verification

```text
$ python --version
Python 3.11.18
$ python -m pytest -q
........................................................                 [100%]
56 passed in 2.35s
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
ut-ca-curriculum-p12: ut-ca-curriculum-p12.md
Staged documents by type: {'learning': 2, 'schedule': 10, 'curriculum': 3}
Chunks: 151
Source retrieval inspection: درس پردازش زبان طبیعی کد 8101573 | candidate ut-4051-stage-p05 | rank 1
Source retrieval inspection: دروس تخصصی الزامی معماری سیستم‌های کامپیوتری | candidate ut-ca-curriculum-p11 | rank 1
Source retrieval inspection: جدول الزامی ۲ معماری حداقل سه درس و حداکثر هفت درس | candidate ut-ca-curriculum-p12 | rank 1
Source retrieval inspection: ثبات x0 در RV32I | candidate rv32i-reference-fa | rank 1
```

## Cell worksheet

| Page | PDF table row | Code/group | Field | Extracted candidate | OCR strip | OCR isolated | Status |
|---:|---:|---|---|---|---|---|---|
| 1 | 4 | 8111022/01 | title | مکانیک کوانتومی | مکانیک کوانتومی |  | agrees |
| 1 | 4 | 8111022/01 | instructor | دکتر عبدالاحد | دکتر عبدالاحد |  | agrees |
| 1 | 4 | 8111022/01 | note |  |  |  | both_empty |
| 1 | 5 | 8101873/01 | title | مشخصه یابی مواد و افزاره های نیمه رسانا | مشخصه بابی مواد و افزاره های نیمه رسانا | مشخصه بابی مواد و افزاره های نیمه رسانا | review |
| 1 | 5 | 8101873/01 | instructor | دکتر مهاجرزاده | دکتر مهاجرزاده |  | agrees |
| 1 | 5 | 8101873/01 | note |  |  |  | both_empty |
| 1 | 6 | 8101859/01 | title | مدارمجتمع توان پایین | مدارمجتمع توان پایین |  | agrees |
| 1 | 6 | 8101859/01 | instructor | دکتر افضلی کوشا | دکتر افضلی کوشا |  | agrees |
| 1 | 6 | 8101859/01 | note |  |  |  | both_empty |
| 1 | 7 | 8101852/01 | title | مدار مجتمع فرکانس رادیوئی ( RFIC) | مدار مجتمع فرکانس رادیوئی 108 4 | مدار مجتمع فرکانس رادیوئی 108 4 | review |
| 1 | 7 | 8101852/01 | instructor | دکتر شیخائی |  |  | review |
| 1 | 7 | 8101852/01 | note |  |  |  | both_empty |
| 1 | 8 | 8111031/01 | title | مدارها و سیستمهای مجتمع زیستی | مدارها و سیستمهای مجتمع زیستی |  | agrees |
| 1 | 8 | 8111031/01 | instructor | دکتر شعاعی |  |  | review |
| 1 | 8 | 8111031/01 | note |  |  |  | both_empty |
| 1 | 9 | 8101850/01 | title | مدارمجتمع فعال خطی | مدارمجتمع فعال خطی |  | agrees |
| 1 | 9 | 8101850/01 | instructor | دکتر شعاعی |  |  | review |
| 1 | 9 | 8101850/01 | note |  |  |  | both_empty |
| 1 | 10 | 8101857/01 | title | مدار مجتمع فعال خطی پیشرفته |  | مدار مجتمع فعال خطی پیشرفته | agrees_isolated |
| 1 | 10 | 8101857/01 | instructor | دکتر آشتیانی |  | دکتر آشتیانی | agrees_isolated |
| 1 | 10 | 8101857/01 | note |  |  |  | both_empty |
| 1 | 11 | 8101365/01 | title | VLSI پیشرفته |  | اف پیشرفته | review |
| 1 | 11 | 8101365/01 | instructor | دکتر معصومی | دکتر معصومی |  | agrees |
| 1 | 11 | 8101365/01 | note |  |  |  | both_empty |
| 1 | 12 | 8101851/01 | title | تئوری تکنولوژی ساخت ادوات نیمه هادی | تئوری تکنولوژی ساخت ادوات نیمه هادی |  | agrees |
| 1 | 12 | 8101851/01 | instructor | دکتر کلاهدوز | دکتر کلاهدوز |  | agrees |
| 1 | 12 | 8101851/01 | note |  |  |  | both_empty |
| 1 | 13 | 8111027/01 | title | افزاره های ذخیره انرژی 1 | افزاره های ذخیره انرژی ۱ |  | agrees |
| 1 | 13 | 8111027/01 | instructor | دکتر سنائی |  |  | review |
| 1 | 13 | 8111027/01 | note |  |  |  | both_empty |
| 1 | 14 | 8111020/01 | title | محاسبات درون حافظه | محاسبات درون حافظه |  | agrees |
| 1 | 14 | 8111020/01 | instructor | دکتر وحدت | دکتر وحدت |  | agrees |
| 1 | 14 | 8111020/01 | note |  |  |  | both_empty |
| 1 | 15 | 8101646/01 | title | بیوالکتروشیمی(مباحث ویژه در الکترونیک (1 | 0 | 0 | review |
| 1 | 15 | 8101646/01 | instructor | دکتر مهاجرزاده+دکتر سمیه محمدی | دکتر مهاجرزاده+د کتر سمیه محمدی |  | agrees |
| 1 | 15 | 8101646/01 | note |  |  |  | both_empty |
| 1 | 16 | 8111025/01 | title | نانو بیوالکترونیک | نانو بیوالکترونیک |  | agrees |
| 1 | 16 | 8111025/01 | instructor | دکتر مهدوی | دکتر مهدوی |  | agrees |
| 1 | 16 | 8111025/01 | note |  |  |  | both_empty |
| 1 | 17 | 8101647/01 | title | روشهای تجربی در بیوالکترونیک سرطان(مباحث ویژه در الکترونیک 2) | روشهای تجربی در بیوالکترونیک سر طان (مباحث ویژه در الکتر ونیک ۲) |  | agrees |
| 1 | 17 | 8101647/01 | instructor | دکتر عبدالاحد | دکتر عبدالاحد |  | agrees |
| 1 | 17 | 8101647/01 | note | ظرفیت فقط 6 نفر | ظرفیت فقط ۶ نفر |  | agrees |
| 1 | 18 | 8111024/01 | title | حسگرهای نیمه هادی | حسگرهای نیمه هادی |  | agrees |
| 1 | 18 | 8111024/01 | instructor | دکتر شعشعانی |  |  | review |
| 1 | 18 | 8111024/01 | note |  |  |  | both_empty |
| 1 | 19 | 8111021/07 | title | روش تحقیق 2 گرایش مدار | روش تحقیق ۲ گرایش مدار |  | agrees |
| 1 | 19 | 8111021/07 | instructor | دکتر شعاعی |  |  | review |
| 1 | 19 | 8111021/07 | note |  |  |  | both_empty |
| 1 | 20 | 8111021/06 | title | روش تحقیق 2 گرایش افزاره | روش تحقیق ۲ گرایش افزاره |  | agrees |
| 1 | 20 | 8111021/06 | instructor | دکتر عبدالاحد | دکتر عبدالاحد |  | agrees |
| 1 | 20 | 8111021/06 | note |  |  |  | both_empty |
| 1 | 21 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | رساله دکترا ( از ورودی ٩۲‏ به بعد) |  | agrees |
| 1 | 21 | 1111031/01 | instructor |  |  |  | both_empty |
| 1 | 21 | 1111031/01 | note |  |  |  | both_empty |
| 1 | 22 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | پایان نامه مقطع کارشناسی ارشد |  | agrees |
| 1 | 22 | 8120163/01 | instructor |  |  |  | both_empty |
| 1 | 22 | 8120163/01 | note |  |  |  | both_empty |
| 2 | 4 | 8101441/01 | title | سیستمهای کنترل حرکت پیشرفته |  |  | review |
| 2 | 4 | 8101441/01 | instructor | دکتر واعظ زاده | دکتر واعظ زاده |  | agrees |
| 2 | 4 | 8101441/01 | note |  |  |  | both_empty |
| 2 | 5 | 8111045/01 | title | تئوری جامع و تحلیل ماشینهای الکتریکی | تئوری جامع و تحلیل ماشینهای الکتریکی |  | agrees |
| 2 | 5 | 8111045/01 | instructor | دکتر فیض |  |  | review |
| 2 | 5 | 8111045/01 | note |  |  |  | both_empty |
| 2 | 6 | 8101507/01 | title | حفاظت دیجیتال سیستمهای قدرت |  |  | review |
| 2 | 6 | 8101507/01 | instructor | دکتر صنایع پسند |  | کتر صنایع پسند | review |
| 2 | 6 | 8101507/01 | note |  |  |  | both_empty |
| 2 | 7 | 8101084/01 | title | الکترونیک قدرت 2 | الکترونیک قدرت ۲ |  | agrees |
| 2 | 7 | 8101084/01 | instructor | دکتر خلج | دکتر خلج |  | agrees |
| 2 | 7 | 8101084/01 | note |  |  |  | both_empty |
| 2 | 8 | 8101832/01 | title | الکترونیک قدرت 1 | الکترونیک قدرت ۱ |  | agrees |
| 2 | 8 | 8101832/01 | instructor | دکتر حمزه |  |  | review |
| 2 | 8 | 8101832/01 | note |  |  |  | both_empty |
| 2 | 9 | 8101862/01 | title | دینامیک سیستمهای قدرت 1 |  |  | review |
| 2 | 9 | 8101862/01 | instructor | دکتر عابدینی | دکتر عابدینی |  | agrees |
| 2 | 9 | 8101862/01 | note |  |  |  | both_empty |
| 2 | 10 | 8101615/01 | title | فشارقوی پیشرفته |  |  | review |
| 2 | 10 | 8101615/01 | instructor | دکتر میلاد محمدحسین |  |  | review |
| 2 | 10 | 8101615/01 | note |  |  |  | both_empty |
| 2 | 11 | 8101121/01 | title | بهره برداری از سیستمهای قدرت | بهره برداری از سیستمهای قدرت |  | agrees |
| 2 | 11 | 8101121/01 | instructor | دکتر پناهی | دکتر پناهی |  | agrees |
| 2 | 11 | 8101121/01 | note |  |  |  | both_empty |
| 2 | 12 | 8111048/01 | title | خودروهای الکتریکی و ترکیبی | خودروهای الکتریکی و ترکیبی |  | agrees |
| 2 | 12 | 8111048/01 | instructor | دکتر رضازاده | دکتر رضازاده |  | agrees |
| 2 | 12 | 8111048/01 | note |  |  |  | both_empty |
| 2 | 13 | 8101863/01 | title | فناوری عایقها و فشارقوی | فناوری عایقها و فشارقوی |  | agrees |
| 2 | 13 | 8101863/01 | instructor | دکتر صمیمی +دکتر محمدحسین |  |  | review |
| 2 | 13 | 8101863/01 | note |  |  |  | both_empty |
| 2 | 14 | 8101108/01 | title | بررسی حالات گذرا در سیستمهای قدرت | بررسی حالات گذرا در سیستمهای قدرت |  | agrees |
| 2 | 14 | 8101108/01 | instructor | دکتر ترکمانی | دکتر ترکمانی |  | agrees |
| 2 | 14 | 8101108/01 | note |  |  |  | both_empty |
| 2 | 15 | 8111012/01 | title | طراحی ماشینهای الکتریکی بزرگ | طراحی ماشینهای الکتریکی بزرگ |  | agrees |
| 2 | 15 | 8111012/01 | instructor | دکتر مهرج قدس | دکتر مهرج قدس |  | agrees |
| 2 | 15 | 8111012/01 | note |  |  |  | both_empty |
| 2 | 16 | 8111021/03 | title | روش تحقیق 2 گرایش سیستمهای قدرت | روش تحقیق ۲ گرایش سیستمهای قدرت |  | agrees |
| 2 | 16 | 8111021/03 | instructor | دکتر عابدینی | دکتر عابدینی |  | agrees |
| 2 | 16 | 8111021/03 | note |  |  |  | both_empty |
| 2 | 17 | 8111021/04 | title | روش تحقیق 2 گرایش الکترونیک قدرت و ماشینهای الکتریکی | ماشینهای الکتر یک , | ماشینهای الکتر یک , | review |
| 2 | 17 | 8111021/04 | instructor | دکتر فیض |  |  | review |
| 2 | 17 | 8111021/04 | note |  |  |  | both_empty |
| 2 | 18 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | رساله دکترا ( از ورودی ٩۲‏ به بعد ) |  | agrees |
| 2 | 18 | 1111031/01 | instructor |  |  |  | both_empty |
| 2 | 18 | 1111031/01 | note |  |  |  | both_empty |
| 2 | 19 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | پایان نامه مقطع کارشناسی ارشد |  | agrees |
| 2 | 19 | 8120163/01 | instructor |  |  |  | both_empty |
| 2 | 19 | 8120163/01 | note |  |  |  | both_empty |
| 3 | 4 | 8101272/01 | title | فرآیندهای اتفاقی |  |  | review |
| 3 | 4 | 8101272/01 | instructor | دکتر الفت |  |  | review |
| 3 | 4 | 8101272/01 | note |  |  |  | both_empty |
| 3 | 5 | 8111068/01 | title | تئوری اطلاعات و یادگیری | تئوری اطلاعات و یادگیری |  | agrees |
| 3 | 5 | 8111068/01 | instructor | دکتر صباغیان + دکتر شریعت پناهی | دکتر صباغیان + دکتر | دکتر صباغیان + دکتر | review |
| 3 | 5 | 8111068/01 | note |  |  |  | both_empty |
| 3 | 6 | 8111069/01 | title | پردازش آرایه ای | پردازش آرایه ای |  | agrees |
| 3 | 6 | 8111069/01 | instructor | دکتر اخوان | دکتر اخوان |  | agrees |
| 3 | 6 | 8111069/01 | note |  |  |  | both_empty |
| 3 | 7 | 8101172/01 | title | تئوری کدینگ | تئوری کدینگ |  | agrees |
| 3 | 7 | 8101172/01 | instructor | دکتر حقی |  | دکتر حقی | agrees_isolated |
| 3 | 7 | 8101172/01 | note |  |  |  | both_empty |
| 3 | 8 | 8111063/01 | title | سیستمهای رادار | سیستمهای رادار |  | agrees |
| 3 | 8 | 8111063/01 | instructor | دکتر محمدپور اقدم |  | دکتر محمدپور اقدم | agrees_isolated |
| 3 | 8 | 8111063/01 | note |  |  |  | both_empty |
| 3 | 9 | 8101967/01 | title | بیوالکترومغناطیس |  |  | review |
| 3 | 9 | 8101967/01 | instructor | دکتر عامری | دکتر عامری |  | agrees |
| 3 | 9 | 8101967/01 | note |  |  |  | both_empty |
| 3 | 10 | 8101452/01 | title | روشهای عددی در الکترومغناطیس | روشهای عددی در الکترومغناطیس |  | agrees |
| 3 | 10 | 8101452/01 | instructor | دکتر فرجی دانا | دکتر فرجی دانا |  | agrees |
| 3 | 10 | 8101452/01 | note |  |  |  | both_empty |
| 3 | 11 | 8101529/01 | title | ریاضی مهندسی پیشرفته |  |  | review |
| 3 | 11 | 8101529/01 | instructor | دکتر راشد | دکتر راشد |  | agrees |
| 3 | 11 | 8101529/01 | note |  |  |  | both_empty |
| 3 | 12 | 8101073/01 | title | تئوری الکترومغناطیس ( الکترومغناطیس پیشرفته ) | تئوری الکترومغناطیس ( الکترومغناطیس | تئوری الکترومغناطیس ( الکترومغناطیس | review |
| 3 | 12 | 8101073/01 | instructor | دکتر شاه آبادی | دکتر شاه آبادی |  | agrees |
| 3 | 12 | 8101073/01 | note |  |  |  | both_empty |
| 3 | 13 | 8101637/01 | title | فوتونیک مجتمع ( مباحث ویژه در مخابرات) | فوتونیک مجتمع ( مباحث ویژه در مخابرات) |  | agrees |
| 3 | 13 | 8101637/01 | instructor | دکتر عمارلو | دکتر عمارلو |  | agrees |
| 3 | 13 | 8101637/01 | note |  |  |  | both_empty |
| 3 | 14 | 8111021/01 | title | روش تحقیق 2 گرایش مخابرات | روش تحقیق ۲ گرایش مخابرات |  | agrees |
| 3 | 14 | 8111021/01 | instructor | دکتر کمره ای | دکتر کمره ای |  | agrees |
| 3 | 14 | 8111021/01 | note |  |  |  | both_empty |
| 3 | 15 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | رساله دکترا ( از ورودی ٩۳‏ به بعد ) | رساله دکترا ( از ورودی ‎٩۲‏ به بعد ) | agrees_isolated |
| 3 | 15 | 1111031/01 | instructor |  |  |  | both_empty |
| 3 | 15 | 1111031/01 | note |  |  |  | both_empty |
| 3 | 16 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | پایان نامه مقطع کارشناسی ارشد |  | agrees |
| 3 | 16 | 8120163/01 | instructor |  |  |  | both_empty |
| 3 | 16 | 8120163/01 | note |  |  |  | both_empty |
| 4 | 4 | 8101501/01 | title | یادگیری ماشین (در سامانه بهستان بنا به دلایلی روز شنبه ساعت 7:30الی 9 ثبت شده در صورتیکه ساعت 10:30 الی 12 است) | یادگیری ماشین (در سامانه بهستان بنا به دلایلی روز شنبه ساعت ۷:۳۰الی ٩‏ ثبت شده در صورتیکه ساعت ۱۰:۳۰ الی ۱۲ است) |  | agrees |
| 4 | 4 | 8101501/01 | instructor | دکتر ابوالقاسمی + دکتر توسلی پور | دکتر ابوالقاسمی + دکتر توسلی پور |  | agrees |
| 4 | 4 | 8101501/01 | note | دانشجویان کارشناسی مجاز به اخذ این درس نیستند به جای این درس مبانی یادگیری ماشین مقطع کارشناسی را اخذ کنند | دانشجویان کارشناسی مجاز به اخذ این درس نیستند به جای این درس مبانی یادگیری ماشین مقطع کارشناسی را | دانشجویان کارشناسی مجاز به اخذ این درس نیستند به جای این درس مبانی یادگیری ماشین مقطع کارشناسی را | review |
| 4 | 5 | 8101062/01 | title | اصول کنترل مدرن(فقط مختص دانشجویان ارشد گرایش قدرت است)دانشجویان گرایش کنترل این درس را با شماره 8101447 تحت عنوان سیستمهای کنترل پیشرفته(جبرانی) اخذ کنند | اصول کنترل مدرن(فقط مختص دانشجویان ارشد گرایش قدرت است)دانشجویان گرایش کنترل این درس را با شماره ۸۱۰۱۴۴۷ تحت عنوان | اصول کنترل مدرن(فقط مختص دانشجویان ارشد گرایش قدرت است)دانشجویان گرایش کنترل این درس را با شماره ۸۱۰۱۴۴۷ تحت عنوان | review |
| 4 | 5 | 8101062/01 | instructor | دکتر کبریائی | دکتر کبریانی | دکتر کبریائی | agrees_isolated |
| 4 | 5 | 8101062/01 | note |  |  |  | both_empty |
| 4 | 6 | 8111042/01 | title | شبکه عصبی و یادگیری عمیق |  |  | review |
| 4 | 6 | 8111042/01 | instructor | دکتر کلهر |  | دکتر کلهر | agrees_isolated |
| 4 | 6 | 8111042/01 | note |  |  |  | both_empty |
| 4 | 7 | 8111037/01 | title | سیستمهای غیرخطی |  |  | review |
| 4 | 7 | 8111037/01 | instructor | دکتر یزدان پناه |  | دکتر یزدان پناه | agrees_isolated |
| 4 | 7 | 8111037/01 | note |  |  |  | both_empty |
| 4 | 8 | 8101306/01 | title | کنترل بهینه |  |  | review |
| 4 | 8 | 8101306/01 | instructor | دکتر یغمائی |  |  | review |
| 4 | 8 | 8101306/01 | note |  |  |  | both_empty |
| 4 | 9 | 8111007/01 | title | بهینه سازی و یادگیری توزیع شده | بهینه سازی و یادگیری توزیع شده |  | agrees |
| 4 | 9 | 8111007/01 | instructor | دکتر کبریائی | دکتر کبریانی | دکتر کبریائی | agrees_isolated |
| 4 | 9 | 8111007/01 | note |  |  |  | both_empty |
| 4 | 10 | 8101994/01 | title | سیستمهای دینامیک در علوم اعصاب | سیستمهای دینامیک در علوم اعصاب |  | agrees |
| 4 | 10 | 8101994/01 | instructor | دکتر بهرامی | دکتر بهرامی |  | agrees |
| 4 | 10 | 8101994/01 | note |  |  |  | both_empty |
| 4 | 11 | 8101001/01 | title | ابزار دقیق پیشرفته |  |  | review |
| 4 | 11 | 8101001/01 | instructor | دکتر مشیری |  |  | review |
| 4 | 11 | 8101001/01 | note |  |  |  | both_empty |
| 4 | 12 | 8101640/01 | title | هوش مصنوعی پیشرفته در کنترل و رباتیک(مباحث ویژه در کنترل 1) | هوش مصنوعی پیشرفته در کنترل و رباتیک (مباحث ویژه در کنترل 4 | هوش مصنوعی پیشرفته در کنترل و رباتیک(مباحث ویژه در کنتر ل ۵ | review |
| 4 | 12 | 8101640/01 | instructor | دکتر کلهر50% + دکتر طالع ماسوله 50% | دکتر کلهر 1۵۰ + دکتر طالع ماسوله 1۵۰ | دکتر کلهر 1۵۰ + دکتر طالع ماسوله 1۵۰ | review |
| 4 | 12 | 8101640/01 | note |  |  |  | both_empty |
| 4 | 13 | 8101272/02 | title | فرآیندهای اتفاقی |  |  | review |
| 4 | 13 | 8101272/02 | instructor | دکتر سرافراز | دکتر سرافراز |  | agrees |
| 4 | 13 | 8101272/02 | note |  |  |  | both_empty |
| 4 | 14 | 8111041/01 | title | سیستمهای کنترل تحمل پذیر خطا |  |  | review |
| 4 | 14 | 8111041/01 | instructor | دکتر عباسیان | دکتر عباسیان |  | agrees |
| 4 | 14 | 8111041/01 | note |  |  |  | both_empty |
| 4 | 15 | 8111021/05 | title | روش تحقیق 2 گروه کنترل | روش تحقیق ۲ گروه کنترل |  | agrees |
| 4 | 15 | 8111021/05 | instructor | دکتر اعرابی | دکتر اعرابی |  | agrees |
| 4 | 15 | 8111021/05 | note |  |  |  | both_empty |
| 4 | 16 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | رساله دکترا ( از ورودی ٩۲‏ به بعد ) |  | agrees |
| 4 | 16 | 1111031/01 | instructor |  |  |  | both_empty |
| 4 | 16 | 1111031/01 | note |  |  |  | both_empty |
| 4 | 17 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | پایان نامه مقطع کارشناسی ارشد |  | agrees |
| 4 | 17 | 8120163/01 | instructor |  |  |  | both_empty |
| 4 | 17 | 8120163/01 | note |  |  |  | both_empty |
| 5 | 4 | 8111010/01 | title | یادگیری تعاملی | یادگیری تعاملی |  | agrees |
| 5 | 4 | 8111010/01 | instructor | دکتر نیلی |  |  | review |
| 5 | 4 | 8111010/01 | note |  |  |  | both_empty |
| 5 | 5 | 8101501/01 | title | یادگیری ماشین (در سامانه بهستان بنا به دلایلی روز شنبه ساعت 7:30الی 9 ثبت شده در صورتیکه کلاس در ساعت 10:30 الی 12 است) | یادگیری ماشین (در سامانه بهستان بنا به دلایلی روز شنبه ساعت ۷:۳۰الی ٩‏ ثبت شده در صورتیکه کلاس در ساعت ۱۰:۳۰ الی ۱۲ است) |  | agrees |
| 5 | 5 | 8101501/01 | instructor | دکتر ابوالقاسمی + دکتر توسلی پور | دکتر ابوالقاسمی + دکتر توسلی پور |  | agrees |
| 5 | 5 | 8101501/01 | note | دانشجویان کارشناسی مجاز به اخذ این درس نیستند به جای این درس مبانی یادگیری ماشین مقطع کارشناسی را اخذ کنند | دانشجویان کارشناسی مجاز به اخذ این درس نیستند به جای این درس مبانی یادگیری ماشین مقطع کارشناسی را | دانشجویان کارشناسی مجاز به اخذ این درس نیستند به جای این درس مبانی یادگیری ماشین مقطع کارشناسی را | review |
| 5 | 6 | 8101187/01 | title | رباتیک |  |  | review |
| 5 | 6 | 8101187/01 | instructor | دکترطالع ماسوله | دکترطالع ماسوله |  | agrees |
| 5 | 6 | 8101187/01 | note |  |  |  | both_empty |
| 5 | 7 | 8101834/01 | title | شبکه های اجتماعی |  |  | review |
| 5 | 7 | 8101834/01 | instructor | دکتر اسدپور |  | دکتر اسدپور | agrees_isolated |
| 5 | 7 | 8101834/01 | note |  |  |  | both_empty |
| 5 | 8 | 8111042/01 | title | شبکه عصبی و یادگیری عمیق |  |  | review |
| 5 | 8 | 8111042/01 | instructor | دکتر کلهر |  | دکتر کلهر | agrees_isolated |
| 5 | 8 | 8111042/01 | note |  |  |  | both_empty |
| 5 | 9 | 8101947/01 | title | استنباط آماری | استنباط آماری |  | agrees |
| 5 | 9 | 8101947/01 | instructor | دکتر ابوالقاسمی | دکتر ابوالقاسمی |  | agrees |
| 5 | 9 | 8101947/01 | note |  |  |  | both_empty |
| 5 | 10 | 8111021/10 | title | روش تحقیق 2 گرایش رباتیک |  |  | review |
| 5 | 10 | 8111021/10 | instructor | دکتر نیلی |  |  | review |
| 5 | 10 | 8111021/10 | note |  |  |  | both_empty |
| 5 | 11 | 8101573/01 | title | پردازش زبان طبیعی | پردازش زبان طبیعی |  | agrees |
| 5 | 11 | 8101573/01 | instructor | دکتر فیلی |  |  | review |
| 5 | 11 | 8101573/01 | note |  |  |  | both_empty |
| 5 | 12 | 8111092/01 | title | سامانه های یادگیری ماشین توزیع شده | سامانه‌های یادگیری ماشین توزیع‌شده |  | agrees |
| 5 | 12 | 8111092/01 | instructor | دکتر دوستی | دکتر دوستی |  | agrees |
| 5 | 12 | 8111092/01 | note |  |  |  | both_empty |
| 5 | 13 | 8101910/01 | title | بهینه سازی پیشرفته |  |  | review |
| 5 | 13 | 8101910/01 | instructor | دکتر حسینی |  |  | review |
| 5 | 13 | 8101910/01 | note |  |  |  | both_empty |
| 5 | 14 | 8111084/01 | title | مدلهای مولد | مدلهای مولد |  | agrees |
| 5 | 14 | 8111084/01 | instructor | دکتر توسلی پور | دکتر توسلی پور |  | agrees |
| 5 | 14 | 8111084/01 | note |  |  |  | both_empty |
| 5 | 15 | 8101001/01 | title | ابزار دقیق پیشرفته |  |  | review |
| 5 | 15 | 8101001/01 | instructor | دکتر مشیری |  |  | review |
| 5 | 15 | 8101001/01 | note |  |  |  | both_empty |
| 5 | 16 | 8101429/01 | title | بینائی ماشین | بیناتی ماشین | نائی ماشین بینائی | review |
| 5 | 16 | 8101429/01 | instructor | دکتر حسینی |  |  | review |
| 5 | 16 | 8101429/01 | note |  |  |  | both_empty |
| 5 | 17 | 8111003/01 | title | هوش مصنوعی قابل اعتماد | هوش مصنوعی قابل اعتماه | هوش مصنوعی قابل اعتماه | review |
| 5 | 17 | 8111003/01 | instructor | دکتر سپهری |  | دکتر سپهری | agrees_isolated |
| 5 | 17 | 8111003/01 | note | حداکثر 30 نفر |  |  | review |
| 5 | 18 | 8101344/01 | title | علوم اعصاب محیطی (مباحث ویژه 1 ) | علوم اعصاب محیطی (مباحث ویژه ۱) |  | agrees |
| 5 | 18 | 8101344/01 | instructor | دکتر گنج تابش |  |  | review |
| 5 | 18 | 8101344/01 | note |  |  |  | both_empty |
| 5 | 19 | 8101345/01 | title | هوش مصنوعی در تحلیل بازارهای مالی (مباحث ویژه 2) | هوش مصنوعی در تحلیل بازارهای مالی (مباحث ویژه ۲) |  | agrees |
| 5 | 19 | 8101345/01 | instructor | دکتر اخائی | دکتر اخاتی | دکتر اخاتی | review |
| 5 | 19 | 8101345/01 | note |  |  |  | both_empty |
| 5 | 20 | 8101640/01 | title | هوش مصنوعی پیشرفته در کنترل و رباتیک(مباحث ویژه در کنترل 1) | هوش مصنوعی پیشرفته در کنترل و رباتیک(مباحث ویژه در کنترل ٩‏ | هوش مصنوعی پیشرفته در کنترل و رباتیک (مباحث ویژه در کنترل 4 | review |
| 5 | 20 | 8101640/01 | instructor | دکتر کلهر50% + دکتر طالع ماسوله 50% | دکتر کلهر ۵۰/ + دکتر طالع ماسوله 1۵۰ | دکتر کلهر 1۵۰ + دکتر طالع ماسوله ۵۰ | review |
| 5 | 20 | 8101640/01 | note |  |  |  | both_empty |
| 5 | 21 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | رساله دکترا ( از ورودی ٩۳‏ به بعد ) | رساله دکترا ( از ورودی ‎٩۲‏ به بعد ) | agrees_isolated |
| 5 | 21 | 1111031/01 | instructor |  |  |  | both_empty |
| 5 | 21 | 1111031/01 | note |  |  |  | both_empty |
| 5 | 22 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | پایان نامه مقطع کارشناسی ارشد |  | agrees |
| 5 | 22 | 8120163/01 | instructor |  |  |  | both_empty |
| 5 | 22 | 8120163/01 | note |  |  |  | both_empty |
| 6 | 4 | 8101427/01 | title | معماری کامپیوتر پیشرفته | معماری کامپیوتر پیشرفته |  | agrees |
| 6 | 4 | 8101427/01 | instructor | دکتر صفری | دکتر صفری |  | agrees |
| 6 | 4 | 8101427/01 | note |  |  |  | both_empty |
| 6 | 5 | 8101682/01 | title | درستی سنجی عملکردی مدلهای HDL | درستی سنجی عملکردی مدلهای بآ(1] | درستی سنجی عملکردی مدلهای بآ(1] | review |
| 6 | 5 | 8101682/01 | instructor | دکتر محمدی | دکتر محمدی |  | agrees |
| 6 | 5 | 8101682/01 | note |  |  |  | both_empty |
| 6 | 6 | 8101920/01 | title | سامانه های سایبر فیزیکی ( بیدرنگ نهفته ) پیشرفته | سامانه های سایبر فیزیکی ( بیدرنگ نهفته | سامانه های سایبر فیزیکی ( بیدرنگ نهفته | review |
| 6 | 6 | 8101920/01 | instructor | دکتر کارگهی | دکتر کارگهی |  | agrees |
| 6 | 6 | 8101920/01 | note |  |  |  | both_empty |
| 6 | 7 | 8111423/01 | title | ریاضیات کامپیوتری پیشرفته |  |  | review |
| 6 | 7 | 8111423/01 | instructor | دکتر یزدانی | دکتر یزدانی |  | agrees |
| 6 | 7 | 8111423/01 | note |  |  |  | both_empty |
| 6 | 8 | 8101511/01 | title | شبکه های کامپیوتری پیشرفته | شبکه های کامپیوتری پیشرفته |  | agrees |
| 6 | 8 | 8101511/01 | instructor | دکتر یزدانی | دکتر یزدانی |  | agrees |
| 6 | 8 | 8101511/01 | note | ظرفیت 18 نفر | ظرفیت ۱۸ نفر |  | agrees |
| 6 | 9 | 8101324/01 | title | آزمون پذیری | آزمون پذیری |  | agrees |
| 6 | 9 | 8101324/01 | instructor | دکتر نوابی | دکتر نوابی |  | agrees |
| 6 | 9 | 8101324/01 | note |  |  |  | both_empty |
| 6 | 10 | 8111098/01 | title | پردازش اطلاعات کوانتومی | پردازش اطلاعات کوانتومی |  | agrees |
| 6 | 10 | 8111098/01 | instructor | دکتر خونساری | دکتر خونساری |  | agrees |
| 6 | 10 | 8111098/01 | note | ظرفیت 10 نفر | ظرفیت ۱۰ نفر |  | agrees |
| 6 | 11 | 8101946/01 | title | متدولوژی طراحی اتوماتیک سیستمهای دیجیتال | متدولوژی طراحی اتوماتیک سیستمهای دیجیتال |  | agrees |
| 6 | 11 | 8101946/01 | instructor | دکتر علیزاده |  |  | review |
| 6 | 11 | 8101946/01 | note |  |  |  | both_empty |
| 6 | 12 | 8111021/08 | title | روش تحقیق 2 معماری کامپیوتر |  |  | review |
| 6 | 12 | 8111021/08 | instructor | دکتر صالحی +دکتر مدرسی | مدر سپ | دکتر صالحی +دکتر مدر سي ‏ | agrees_isolated |
| 6 | 12 | 8111021/08 | note |  |  |  | both_empty |
| 6 | 13 | 8111092/01 | title | سامانه های یادگیری ماشین توزیع شده | سامانه‌های یادگیری ماشین توزیع‌شده |  | agrees |
| 6 | 13 | 8111092/01 | instructor | دکتر دوستی | دکتر دوستی |  | agrees |
| 6 | 13 | 8111092/01 | note |  |  |  | both_empty |
| 6 | 14 | 8111101/01 | title | هوش مصنوعی در سامانه های نهفته | هوش مصنوعی در سامانه های نهفته |  | agrees |
| 6 | 14 | 8111101/01 | instructor | دکتر مدرسی + دکتر صالحی | دکتر مدرسی + دکتر صالحي |  | agrees |
| 6 | 14 | 8111101/01 | note |  |  |  | both_empty |
| 6 | 15 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | رساله دکترا ( از ورودی ٩۲‏ به بعد ) |  | agrees |
| 6 | 15 | 1111031/01 | instructor |  |  |  | both_empty |
| 6 | 15 | 1111031/01 | note |  |  |  | both_empty |
| 6 | 16 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | پایان نامه مقطع کارشناسی ارشد |  | agrees |
| 6 | 16 | 8120163/01 | instructor |  |  |  | both_empty |
| 6 | 16 | 8120163/01 | note |  |  |  | both_empty |
| 7 | 4 | 8101920/01 | title | سامانه های سایبر فیزیکی ( بیدرنگ نهفته ) پیشرفته | سامانه های سایبر فیزیکی ( بیدرنگ نهفته | سامانه های سایبر فیزیکی ( بیدرنگ نهفته | review |
| 7 | 4 | 8101920/01 | instructor | دکتر کارگهی | دکتر کارگهی |  | agrees |
| 7 | 4 | 8101920/01 | note |  |  |  | both_empty |
| 7 | 5 | 8101500/01 | title | بازیابی هوشمند اطلاعات | بازیابی هوشمند اطلاعات |  | agrees |
| 7 | 5 | 8101500/01 | instructor | دکتر شاکری | دکتر شاکری |  | agrees |
| 7 | 5 | 8101500/01 | note |  |  |  | both_empty |
| 7 | 6 | 8101596/01 | title | پایگاه داده پیشرفته | پایگاه داده پیشرفته |  | agrees |
| 7 | 6 | 8101596/01 | instructor | دکتر رهگذر+ دکتر زاهدی | دکتر رهگذر+ دکتر زاهدی |  | agrees |
| 7 | 6 | 8101596/01 | note |  |  |  | both_empty |
| 7 | 7 | 8101511/01 | title | شبکه های کامپیوتری پیشرفته | شبکه های کامپیوتری پیشرفته |  | agrees |
| 7 | 7 | 8101511/01 | instructor | دکتر یزدانی | دکتر یزدانی |  | agrees |
| 7 | 7 | 8101511/01 | note | ظرفیت 18 نفر | ظرفیت ۱۸ نفر |  | agrees |
| 7 | 8 | 8111423/01 | title | ریاضیات کامپیوتری پیشرفته |  |  | review |
| 7 | 8 | 8111423/01 | instructor | دکتر یزدانی | دکتر یزدانی |  | agrees |
| 7 | 8 | 8111423/01 | note |  |  |  | both_empty |
| 7 | 9 | 8101834/01 | title | شبکه های اجتماعی |  |  | review |
| 7 | 9 | 8101834/01 | instructor | دکتر اسدپور |  | دکتر اسدپور | agrees_isolated |
| 7 | 9 | 8101834/01 | note |  |  |  | both_empty |
| 7 | 10 | 8111043/01 | title | پردازش تصاویر دیجیتال | پردازش تصاویر دیجیتال |  | agrees |
| 7 | 10 | 8111043/01 | instructor | دکتر ظروفی | دکتر ظروفی |  | agrees |
| 7 | 10 | 8111043/01 | note |  |  |  | both_empty |
| 7 | 11 | 8101950/01 | title | سیستمهای چندعاملی پیشرفته |  |  | review |
| 7 | 11 | 8101950/01 | instructor | دکتر تقی یاره |  |  | review |
| 7 | 11 | 8101950/01 | note |  |  |  | both_empty |
| 7 | 12 | 8101951/01 | title | مدلسازی و درستی یابی صوری | مدلسازی و درستی یابی صوری |  | agrees |
| 7 | 12 | 8101951/01 | instructor | دکتر قاسمی اصفهانی+ دکتر خامس پناه | دکتر قاسمی اصفهانی+ دکتر خامس یناه | دکتر قاسمی اصفهانی+ دکتر خامس یناه | review |
| 7 | 12 | 8101951/01 | note |  |  |  | both_empty |
| 7 | 13 | 8101947/01 | title | استنباط آماری | استنباط آماری |  | agrees |
| 7 | 13 | 8101947/01 | instructor | دکتر ابوالقاسمی | دکتر ابوالقاسمی |  | agrees |
| 7 | 13 | 8101947/01 | note |  |  |  | both_empty |
| 7 | 14 | 8111112/01 | title | امنیت حریم خصوصی کاربرمحور |  | امنیت حریم خصوصی کاربرمحور | agrees_isolated |
| 7 | 14 | 8111112/01 | instructor | دکتر سعیدی | دکتر سعیدی |  | agrees |
| 7 | 14 | 8111112/01 | note |  |  |  | both_empty |
| 7 | 15 | 8111021/09 | title | روش تحقیق 2 گرایش نرم افزار | روش تحقیق ۲ گرایش نرم افزار |  | agrees |
| 7 | 15 | 8111021/09 | instructor | دکتر تقی یاره |  |  | review |
| 7 | 15 | 8111021/09 | note |  |  |  | both_empty |
| 7 | 16 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | رساله دکترا ( از ورودی ٩۲‏ به بعد) |  | agrees |
| 7 | 16 | 1111031/01 | instructor |  |  |  | both_empty |
| 7 | 16 | 1111031/01 | note |  |  |  | both_empty |
| 7 | 17 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | پایان نامه مقطع کارشناسی ارشد |  | agrees |
| 7 | 17 | 8120163/01 | instructor |  |  |  | both_empty |
| 7 | 17 | 8120163/01 | note |  |  |  | both_empty |
| 8 | 4 | 8101431/01 | title | پردازش سیگنالهای بیولوژیکی |  |  | review |
| 8 | 4 | 8101431/01 | instructor | دکتر ستاره دان | دکتر ستاره دان |  | agrees |
| 8 | 4 | 8101431/01 | note |  |  |  | both_empty |
| 8 | 5 | 8111058/01 | title | ابزار دقیق پزشکی (بیواینسترومنت) | ابزار دقیق پزشکی (بیواینسترومنت) |  | agrees |
| 8 | 5 | 8111058/01 | instructor | دکتر ستاره دان | دکتر ستاره دان |  | agrees |
| 8 | 5 | 8111058/01 | note |  |  |  | both_empty |
| 8 | 6 | 8101963/01 | title | سیستمهای تصویرگرپزشکی |  |  | review |
| 8 | 6 | 8101963/01 | instructor | دکتر حسین زاده +دکتر حکاک زاده | دکتر حسین زاده +دکتر حکاک زاده |  | agrees |
| 8 | 6 | 8101963/01 | note | فرآیند اتفاقی + DSP | فرآیند اتفاقی + 195۳ | فرآیند اتفاقی + 95۳ | review |
| 8 | 7 | 8111043/01 | title | پردازش تصاویر دیجیتال | پردازش تصاویر دیجیتال |  | agrees |
| 8 | 7 | 8111043/01 | instructor | دکتر ظروفی | دکتر ظروفی |  | agrees |
| 8 | 7 | 8111043/01 | note |  |  |  | both_empty |
| 8 | 8 | 8101994/01 | title | سیستمهای دینامیک در علوم اعصاب | سیستمهای دینامیک در علوم اعصاب |  | agrees |
| 8 | 8 | 8101994/01 | instructor | دکتر بهرامی | دکتر بهرامی |  | agrees |
| 8 | 8 | 8101994/01 | note |  |  |  | both_empty |
| 8 | 9 | 8111021/02 | title | روش تحقیق 2 گرایش مهندسی پزشکی |  |  | review |
| 8 | 9 | 8111021/02 | instructor | دکتر سلطانیان زاده | دکتر سلطانیان زاده |  | agrees |
| 8 | 9 | 8111021/02 | note |  |  |  | both_empty |
| 8 | 10 | 8101964/01 | title | آشوب و کاربردهای آن در مهندسی پزشکی | آشوب و کاربردهای آن در مهندسی پزشکی |  | agrees |
| 8 | 10 | 8101964/01 | instructor | دکتر عطیه بیانی |  |  | review |
| 8 | 10 | 8101964/01 | note |  |  |  | both_empty |
| 8 | 11 | 8111059/01 | title | MRI | ۱۷/۳۱ | ۱۷۳۱ | review |
| 8 | 11 | 8111059/01 | instructor | دکتر حسین زاده | دکتر حسین زاده |  | agrees |
| 8 | 11 | 8111059/01 | note |  |  |  | both_empty |
| 8 | 12 | 8101414/01 | title | پردازش سیگنال دیجیتال پیشرفته - ADSP | 9 | 92 | review |
| 8 | 12 | 8101414/01 | instructor | دکتر سلطانیان زاده | دکتر سلطانیان زاده |  | agrees |
| 8 | 12 | 8101414/01 | note |  |  |  | both_empty |
| 8 | 13 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | رساله دکترا ( از ورودی ٩۲‏ به بعد) |  | agrees |
| 8 | 13 | 1111031/01 | instructor |  |  |  | both_empty |
| 8 | 13 | 1111031/01 | note |  |  |  | both_empty |
| 8 | 14 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | پایان نامه مقطع کارشناسی ارشد |  | agrees |
| 8 | 14 | 8120163/01 | instructor |  |  |  | both_empty |
| 8 | 14 | 8120163/01 | note |  |  |  | both_empty |
| 9 | 4 | 8101324/01 | title | آزمون پذیری | آزمون پذیری |  | agrees |
| 9 | 4 | 8101324/01 | instructor | دکتر نوابی | دکتر نوابی |  | agrees |
| 9 | 4 | 8101324/01 | note |  |  |  | both_empty |
| 9 | 5 | 8101946/01 | title | متدولوژی طراحی اتوماتیک سیستمهای دیجیتال | متدولوژی طراحی اتوماتیک سیستمهای دبجیتال | متدولوژی طراحی اتوما تیک سیستمهای دیجیتال | agrees_isolated |
| 9 | 5 | 8101946/01 | instructor | دکتر علیزاده |  |  | review |
| 9 | 5 | 8101946/01 | note |  |  |  | both_empty |
| 9 | 6 | 8101365/01 | title | VLSI پیشرفته | [۷15 پیشرفته | اف پیشرفته | review |
| 9 | 6 | 8101365/01 | instructor | دکتر معصومی | دکتر معصومی |  | agrees |
| 9 | 6 | 8101365/01 | note |  |  |  | both_empty |
| 9 | 7 | 8101427/01 | title | معماری کامپیوتر پیشرفته |  | معماری کامپیوتر پیشرفته | agrees_isolated |
| 9 | 7 | 8101427/01 | instructor | دکتر صفری | دکتر صفری |  | agrees |
| 9 | 7 | 8101427/01 | note |  |  |  | both_empty |
| 9 | 8 | 8111021/13 | title | روش تحقیق 2 گرایش سیستمهای دیجیتال |  | روش تحقیق ۲ گرایش سیستمهای دیجیتال | agrees_isolated |
| 9 | 8 | 8111021/13 | instructor | دکتر علیزاده |  |  | review |
| 9 | 8 | 8111021/13 | note |  |  |  | both_empty |
| 9 | 9 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | رساله دکترا ( از ورودی ٩۳‏ به بعد ) | رساله دکترا ( از ورودی ‎٩۲‏ به بعد ) | agrees_isolated |
| 9 | 9 | 1111031/01 | instructor |  |  |  | both_empty |
| 9 | 9 | 1111031/01 | note |  |  |  | both_empty |
| 9 | 10 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | پایان نامه مقطع کارشناسی ارشد |  | agrees |
| 9 | 10 | 8120163/01 | instructor |  |  |  | both_empty |
| 9 | 10 | 8120163/01 | note |  |  |  | both_empty |
| 10 | 4 | 8101922/01 | title | شبکه های سلولی | شبکه های سلولی |  | agrees |
| 10 | 4 | 8101922/01 | instructor | دکتر شاه منصوری | دکتر شاه منصوری |  | agrees |
| 10 | 4 | 8101922/01 | note |  |  |  | both_empty |
| 10 | 5 | 8111071/01 | title | شبکه های مخابرات داده | شبکه های مخابرات داده |  | agrees |
| 10 | 5 | 8111071/01 | instructor | دکتر شاه منصوری | دکتر شاه منصوری |  | agrees |
| 10 | 5 | 8111071/01 | note |  |  |  | both_empty |
| 10 | 6 | 8111068/01 | title | تئوری اطلاعات و یادگیری | تئوری اطلاعات و یادگیری |  | agrees |
| 10 | 6 | 8111068/01 | instructor | دکتر صباغیان + دکتر شریعت پناهی | دکتر صباغیان + دکتر | دکتر صباغیان + دکتر | review |
| 10 | 6 | 8111068/01 | note |  |  |  | both_empty |
| 10 | 7 | 8101511/01 | title | شبکه های کامپیوتری پیشرفته | شبکه های کامپیوتری پیشرفته |  | agrees |
| 10 | 7 | 8101511/01 | instructor | دکتر یزدانی | دکتر یزدانی |  | agrees |
| 10 | 7 | 8101511/01 | note | ظرفیت 18 نفر | ظرفیت ۱۸ نفر |  | agrees |
| 10 | 8 | 8111098/01 | title | پردازش اطلاعات کوانتومی | پردازش اطلاعات کوانتومی |  | agrees |
| 10 | 8 | 8111098/01 | instructor | دکتر خونساری | دکتر خونساری |  | agrees |
| 10 | 8 | 8111098/01 | note | ظرفیت 10 نفر |  | ظرفیت ۱۰ نفر | agrees_isolated |
| 10 | 9 | 8111423/01 | title | ریاضیات کامپیوتری پیشرفته |  |  | review |
| 10 | 9 | 8111423/01 | instructor | دکتر یزدانی | دکتر یزدانی |  | agrees |
| 10 | 9 | 8111423/01 | note |  |  |  | both_empty |
| 10 | 10 | 8101931/01 | title | امنیت مخابرات (رمزنگاری ) | امنیت مخابرات (رمزنگاری ) |  | agrees |
| 10 | 10 | 8101931/01 | instructor | دکتر اخائی | دکتر اخاتی | دکتر اخاتی | review |
| 10 | 10 | 8101931/01 | note |  |  |  | both_empty |
| 10 | 11 | 8101920/01 | title | سامانه های سایبر فیزیکی ( بیدرنگ نهفته ) پیشرفته | سامانه های سایبر فیزیکی ( بیدرنگ نهفته | سامانه های سایبر فیزیکی ( بیدرنگ نهفته | review |
| 10 | 11 | 8101920/01 | instructor | دکتر کارگهی | دکتر کارگهی |  | agrees |
| 10 | 11 | 8101920/01 | note |  |  |  | both_empty |
| 10 | 12 | 8111021/12 | title | روش تحقیق 2 گرایش شبکه و سیستمهای امن | امن | تمهای شبکه و 7 تحقیق ۲ گرایش شب قیق ۲ گرا: رو | review |
| 10 | 12 | 8111021/12 | instructor | دکتر شریعت پناهی |  |  | review |
| 10 | 12 | 8111021/12 | note |  |  |  | both_empty |
| 10 | 13 | 8101835/01 | title | سیستمهای چند رسانه ای پیشرفته | سیستمهای چند رسانه ای پیشرفته |  | agrees |
| 10 | 13 | 8101835/01 | instructor | دکتر هاشمی |  |  | review |
| 10 | 13 | 8101835/01 | note |  |  |  | both_empty |
| 10 | 14 | 8111112/01 | title | امنیت حریم خصوصی کاربرمحور | امنیت حریم خصوصی کاربرمحور |  | agrees |
| 10 | 14 | 8111112/01 | instructor | دکتر سعیدی | دکتر سعیدی |  | agrees |
| 10 | 14 | 8111112/01 | note |  |  |  | both_empty |
| 10 | 15 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | رساله دکترا ( از ورودی ٩۳‏ به بعد ) | رساله دکترا ( از ورودی ‎٩۲‏ به بعد ) | agrees_isolated |
| 10 | 15 | 1111031/01 | instructor |  |  |  | both_empty |
| 10 | 15 | 1111031/01 | note |  |  |  | both_empty |
| 10 | 16 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | پایان نامه مقطع کارشناسی ارشد |  | agrees |
| 10 | 16 | 8120163/01 | instructor |  |  |  | both_empty |
| 10 | 16 | 8120163/01 | note |  |  |  | both_empty |
