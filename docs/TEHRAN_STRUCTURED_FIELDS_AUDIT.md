# Tehran timetable · structured-field audit addendum

**AI visual audit · 30 match, 0 error, 0 unclear.** The sample did not trigger a full structured-field review. Independent human sign-off is pending.

**Source PDF SHA-256** `ecda4f8bdf230c9f03a36fb47b7572cbd975fd34017a68736b20a1bf7b8df51f`. [Pinned PDF](https://github.com/Mohammad-Khoshroo/UT-PLAN/blob/main/official-semester-course-schedules/master%201405-06-1.pdf)

**Staged snapshot SHA-256** `347558237964d57e2ef8b2edfda30383f8e0809d855c4e6f233ddf37d6ce0aa7`. The corresponding source rows are in [the staged schedule](../data/tehran-expanded/pilot/).

The audit read cropped rows from the rendered PDF before looking up the matching staged records. It verified course code, section, units, track, room, every printed day and start/end pair, and the exam date and morning/afternoon or the no-written-exam statement. The staged comparison disregarded only digit/script presentation, whitespace and day ordering. A match includes agreement that days outside the listed meetings are blank.

The supplied sample reproduces exactly by sorting rows with at least one complete scheduled meeting on each page by ascending SHA-256 of the UTF-8 string `ut-ece-structured-v1|<PDF SHA-256>|<page>|<code>|<section>` and taking three per page. The ten pages contain 118 rows with at least one complete meeting. Page 8, 8111021/02 has the separately documented incomplete time, so it was outside this sample frame. Include it in a full review if escalation is triggered, for 119 rows with complete or partial timetable entries.

## Visual dispositions

**Observed values** are reported in the order units, track, room, meetings, exam. Dates retain the two-digit year printed in the PDF.

| Page | Code/section | Result | Observed value or note |
|---:|---|---|---|
| 1 | 8101365/01 | match | 3 · الکترونیک · 202 · یکشنبه و سه‌شنبه `09:00-10:30` · 05/11/03 عصر |
| 1 | 8111021/06 | match | 1 · الکترونیک · 201 · سه‌شنبه `15:00-16:30` · امتحان کتبی پایان ترم ندارد |
| 1 | 8111025/01 | match | 3 · الکترونیک · 220 · شنبه و دوشنبه `15:00-16:30` · 05/10/26 عصر |
| 2 | 8101832/01 | match | 3 · قدرت · 220 · یکشنبه و سه‌شنبه `07:30-09:00` · 05/11/05 عصر |
| 2 | 8101441/01 | match | 3 · قدرت · 201 · یکشنبه و سه‌شنبه `13:30-15:00` · 05/10/29 صبح |
| 2 | 8111048/01 | match | 3 · قدرت · 220 · یکشنبه و سه‌شنبه `10:30-12:00` · 05/10/27 عصر |
| 3 | 8101073/01 | match | 3 · مخابرات میدان · 203 · شنبه و دوشنبه `10:30-12:00` · 05/10/28 عصر |
| 3 | 8111063/01 | match | 3 · مخابرات میدان · 203 · یکشنبه و سه‌شنبه `10:30-12:00` · 05/10/30 عصر |
| 3 | 8111068/01 | match | 3 · مخابرات سیستم · 219 · یکشنبه و سه‌شنبه `10:30-12:00` · 05/11/03 صبح |
| 4 | 8111042/01 | match | 3 · کنترل · 5 · شنبه و دوشنبه `15:00-16:30` · 05/10/30 صبح |
| 4 | 8101001/01 | match | 3 · کنترل · 211 · شنبه و دوشنبه `10:30-12:00` · 05/10/30 عصر |
| 4 | 8111037/01 | match | 3 · کنترل · 202 · شنبه و دوشنبه `09:00-10:30` · 05/11/07 عصر |
| 5 | 8101345/01 | match | 3 · رباتیک · 219 · شنبه و دوشنبه `15:00-16:30` · 05/11/07 عصر |
| 5 | 8111092/01 | match | 3 · رباتیک · 212 · شنبه و دوشنبه `15:00-16:30` · 05/10/29 صبح |
| 5 | 8111042/01 | match | 3 · رباتیک · 5 · شنبه و دوشنبه `15:00-16:30` · 05/10/30 صبح |
| 6 | 8101946/01 | match | 3 · معماری کامپیوتر · 203 · شنبه و دوشنبه `13:30-15:00` · 05/10/26 عصر |
| 6 | 8111423/01 | match | 3 · معماری کامپیوتر · 220 · یکشنبه و سه‌شنبه `15:00-16:30` · 05/10/29 عصر |
| 6 | 8101511/01 | match | 3 · معماری کامپیوتر · 6 · یکشنبه و سه‌شنبه `09:00-10:30` · 05/11/10 عصر |
| 7 | 8111112/01 | match | 3 · نرم افزار · 210 · یکشنبه و سه‌شنبه `10:30-12:00` · 05/10/26 صبح |
| 7 | 8101920/01 | match | 3 · نرم افزار · 202 · یکشنبه و سه‌شنبه `10:30-12:00` · 05/11/10 صبح |
| 7 | 8111043/01 | match | 3 · نرم افزار · 208 · شنبه و دوشنبه `09:00-10:30` · 05/10/29 صبح |
| 8 | 8101994/01 | match | 3 · مهندسی پزشکی · 210 · شنبه و دوشنبه `10:30-12:00` · 05/11/10 صبح |
| 8 | 8101414/01 | match | 3 · مهندسی پزشکی · 208 · یکشنبه و سه‌شنبه `13:30-15:00` · 05/10/30 صبح |
| 8 | 8111058/01 | match | 3 · مهندسی پزشکی · 219 · یکشنبه و سه‌شنبه `13:30-15:00` · 05/11/03 صبح |
| 9 | 8101365/01 | match | 3 · سیستمهای دیجیتال · 202 · یکشنبه و سه‌شنبه `09:00-10:30` · 05/11/03 عصر |
| 9 | 8101427/01 | match | 3 · سیستمهای دیجیتال · 212 · شنبه و دوشنبه `09:00-10:30` · 05/10/28 عصر |
| 9 | 8111021/13 | match | 1 · سیستمهای دیجیتال · 219 · یکشنبه `15:00-16:30` · امتحان کتبی پایان ترم ندارد |
| 10 | 8111071/01 | match | 3 · شبکه و سیستمهای امن · 210 · شنبه و دوشنبه `09:00-10:30` · 05/10/30 صبح |
| 10 | 8111068/01 | match | 3 · شبکه و سیستمهای امن · 219 · یکشنبه و سه‌شنبه `10:30-12:00` · 05/11/03 صبح |
| 10 | 8101835/01 | match | 3 · شبکه و سیستمهای امن · 211 · یکشنبه و سه‌شنبه `13:30-15:00` · 05/10/26 عصر |

## Independent review and blind-test handling

For human sign-off, the independent reviewer should read the rendered source first, compare it with the staged row, and record a separate disposition for each sample row. One confirmed error requires a full structured-field check of all rows with scheduled classes. Resolve any unclear entries before sign-off.

All structured fields listed here and their repeated fact families are now development-audit material, including when a blind item would use one of those facts as part of a multi-source answer. This audit leaves fields outside its scope subject to the existing exclusion rules.
