# Tehran timetable · independent human review packet

**Review status · Pending.** This packet contains source-verification work only. It contains no blind questions, gold labels, or benchmark results.

**Data revision** `e1b3496`. **Pinned PDF SHA-256** `ecda4f8bdf230c9f03a36fb47b7572cbd975fd34017a68736b20a1bf7b8df51f`. [Source PDF](https://github.com/Mohammad-Khoshroo/UT-PLAN/blob/main/official-semester-course-schedules/master%201405-06-1.pdf)

## Instructions for the independent reviewer

1. Obtain the pinned PDF and verify its SHA-256. It is the dated public mirror used for this candidate. Confirm the page number and match the course code and section before checking each cell.
2. Review the two follow-up fixes against the PDF. Then complete the initial sample below. Compare the candidate against the rendered PDF, including word order, punctuation, and the column heading for notes. Record `match`, `error`, or `unclear`, and write the observed value when it differs.
3. If any initial sample error is confirmed, review all 180 entries in the escalation table. Resolve unclear entries separately before sign-off. The AI visual pass and the OCR matches provide preliminary evidence. The review decision belongs to the independent human reviewer.
4. Record the disposition with the reviewer name, date, any fixes, and source revision. Keep per-cell reviewer notes outside the development question set. If additional fact-specific findings are shared with development, apply the agreed fact-family exclusion rules.
5. Record a separate decision for timetable codes, sections, rooms, meetings and other structured values in the [human structured-field worksheet](TEHRAN_STRUCTURED_FIELDS_HUMAN_REVIEW.md).

## Follow-up corrections to sign off

| Page | Code/section | Field | Current candidate | Human result | Observed value or note |
|---:|---|---|---|---|---|
| 1 | 8101646/01 | Title ending | الکترونیک 1) | Pending | |
| 4 | 8101501/01 | Note header | توضیحات | Pending | |

The incomplete Tuesday time on page 8, 8111021/02, remains outside extracted time claims.

## Initial sample

The initial sample contains **30 of 180 cells** across all ten pages, including 12 titles, 12 instructor names, and 6 notes. 6 entries matched only after isolated-cell OCR.

Selection is deterministic. Sort candidates by ascending SHA-256 of the UTF-8 string `ut-ece-human-review-v1|<pinned PDF SHA-256>|<page>|<table row>|<code/section>|<field>`. Take all matched nonempty notes, the first available title and instructor per page, then additional isolated-cell matches until at least five are represented. Fill remaining places from the same ordering. This is a coverage-oriented audit sample.

| Page | PDF table row | Code/section | Field | Current candidate | OCR match mode | Human result | Observed value or note |
|---:|---:|---|---|---|---|---|---|
| 1 | 5 | 8101873/01 | instructor | دکتر مهاجرزاده | strip | Pending | |
| 1 | 6 | 8101859/01 | instructor | دکتر افضلی کوشا | strip | Pending | |
| 1 | 16 | 8111025/01 | instructor | دکتر مهدوی | strip | Pending | |
| 1 | 17 | 8101647/01 | note | ظرفیت فقط 6 نفر | strip | Pending | |
| 1 | 21 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | strip | Pending | |
| 2 | 7 | 8101084/01 | title | الکترونیک قدرت 2 | strip | Pending | |
| 2 | 9 | 8101862/01 | instructor | دکتر عابدینی | strip | Pending | |
| 2 | 14 | 8101108/01 | title | بررسی حالات گذرا در سیستمهای قدرت | strip | Pending | |
| 3 | 8 | 8111063/01 | instructor | دکتر محمدپور اقدم | isolated | Pending | |
| 3 | 8 | 8111063/01 | title | سیستمهای رادار | strip | Pending | |
| 3 | 10 | 8101452/01 | title | روشهای عددی در الکترومغناطیس | strip | Pending | |
| 4 | 9 | 8111007/01 | instructor | دکتر کبریائی | isolated | Pending | |
| 4 | 15 | 8111021/05 | title | روش تحقیق 2 گروه کنترل | strip | Pending | |
| 5 | 12 | 8111092/01 | instructor | دکتر دوستی | strip | Pending | |
| 5 | 19 | 8101345/01 | title | هوش مصنوعی در تحلیل بازارهای مالی (مباحث ویژه 2) | strip | Pending | |
| 6 | 5 | 8101682/01 | instructor | دکتر محمدی | strip | Pending | |
| 6 | 8 | 8101511/01 | note | ظرفیت 18 نفر | strip | Pending | |
| 6 | 10 | 8111098/01 | note | ظرفیت 10 نفر | strip | Pending | |
| 6 | 14 | 8111101/01 | title | هوش مصنوعی در سامانه های نهفته | strip | Pending | |
| 7 | 6 | 8101596/01 | title | پایگاه داده پیشرفته | strip | Pending | |
| 7 | 7 | 8101511/01 | note | ظرفیت 18 نفر | strip | Pending | |
| 7 | 9 | 8101834/01 | instructor | دکتر اسدپور | isolated | Pending | |
| 8 | 11 | 8111059/01 | instructor | دکتر حسین زاده | strip | Pending | |
| 8 | 14 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | Pending | |
| 9 | 7 | 8101427/01 | instructor | دکتر صفری | strip | Pending | |
| 9 | 8 | 8111021/13 | title | روش تحقیق 2 گرایش سیستمهای دیجیتال | isolated | Pending | |
| 10 | 7 | 8101511/01 | note | ظرفیت 18 نفر | strip | Pending | |
| 10 | 8 | 8111098/01 | instructor | دکتر خونساری | strip | Pending | |
| 10 | 8 | 8111098/01 | note | ظرفیت 10 نفر | isolated | Pending | |
| 10 | 15 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | isolated | Pending | |

## Escalation worksheet · all 180 cells

Use this full table if the initial sample reveals an error. Initial sample results can be transferred here.

| Page | PDF table row | Code/section | Field | Current candidate | OCR match mode | Group | Human result | Observed value or note |
|---:|---:|---|---|---|---|---|---|---|
| 1 | 4 | 8111022/01 | instructor | دکتر عبدالاحد | strip | additional | Pending | |
| 1 | 4 | 8111022/01 | title | مکانیک کوانتومی | strip | additional | Pending | |
| 1 | 5 | 8101873/01 | instructor | دکتر مهاجرزاده | strip | initial | Pending | |
| 1 | 6 | 8101859/01 | instructor | دکتر افضلی کوشا | strip | initial | Pending | |
| 1 | 6 | 8101859/01 | title | مدارمجتمع توان پایین | strip | additional | Pending | |
| 1 | 8 | 8111031/01 | title | مدارها و سیستمهای مجتمع زیستی | strip | additional | Pending | |
| 1 | 9 | 8101850/01 | title | مدارمجتمع فعال خطی | strip | additional | Pending | |
| 1 | 10 | 8101857/01 | instructor | دکتر آشتیانی | isolated | additional | Pending | |
| 1 | 10 | 8101857/01 | title | مدار مجتمع فعال خطی پیشرفته | isolated | additional | Pending | |
| 1 | 11 | 8101365/01 | instructor | دکتر معصومی | strip | additional | Pending | |
| 1 | 12 | 8101851/01 | instructor | دکتر کلاهدوز | strip | additional | Pending | |
| 1 | 12 | 8101851/01 | title | تئوری تکنولوژی ساخت ادوات نیمه هادی | strip | additional | Pending | |
| 1 | 13 | 8111027/01 | title | افزاره های ذخیره انرژی 1 | strip | additional | Pending | |
| 1 | 14 | 8111020/01 | instructor | دکتر وحدت | strip | additional | Pending | |
| 1 | 14 | 8111020/01 | title | محاسبات درون حافظه | strip | additional | Pending | |
| 1 | 15 | 8101646/01 | instructor | دکتر مهاجرزاده+دکتر سمیه محمدی | strip | additional | Pending | |
| 1 | 16 | 8111025/01 | instructor | دکتر مهدوی | strip | initial | Pending | |
| 1 | 16 | 8111025/01 | title | نانو بیوالکترونیک | strip | additional | Pending | |
| 1 | 17 | 8101647/01 | instructor | دکتر عبدالاحد | strip | additional | Pending | |
| 1 | 17 | 8101647/01 | note | ظرفیت فقط 6 نفر | strip | initial | Pending | |
| 1 | 17 | 8101647/01 | title | روشهای تجربی در بیوالکترونیک سرطان(مباحث ویژه در الکترونیک 2) | strip | additional | Pending | |
| 1 | 18 | 8111024/01 | title | حسگرهای نیمه هادی | strip | additional | Pending | |
| 1 | 19 | 8111021/07 | title | روش تحقیق 2 گرایش مدار | strip | additional | Pending | |
| 1 | 20 | 8111021/06 | instructor | دکتر عبدالاحد | strip | additional | Pending | |
| 1 | 20 | 8111021/06 | title | روش تحقیق 2 گرایش افزاره | strip | additional | Pending | |
| 1 | 21 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | strip | initial | Pending | |
| 1 | 22 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | additional | Pending | |
| 2 | 4 | 8101441/01 | instructor | دکتر واعظ زاده | strip | additional | Pending | |
| 2 | 5 | 8111045/01 | title | تئوری جامع و تحلیل ماشینهای الکتریکی | strip | additional | Pending | |
| 2 | 7 | 8101084/01 | instructor | دکتر خلج | strip | additional | Pending | |
| 2 | 7 | 8101084/01 | title | الکترونیک قدرت 2 | strip | initial | Pending | |
| 2 | 8 | 8101832/01 | title | الکترونیک قدرت 1 | strip | additional | Pending | |
| 2 | 9 | 8101862/01 | instructor | دکتر عابدینی | strip | initial | Pending | |
| 2 | 11 | 8101121/01 | instructor | دکتر پناهی | strip | additional | Pending | |
| 2 | 11 | 8101121/01 | title | بهره برداری از سیستمهای قدرت | strip | additional | Pending | |
| 2 | 12 | 8111048/01 | instructor | دکتر رضازاده | strip | additional | Pending | |
| 2 | 12 | 8111048/01 | title | خودروهای الکتریکی و ترکیبی | strip | additional | Pending | |
| 2 | 13 | 8101863/01 | title | فناوری عایقها و فشارقوی | strip | additional | Pending | |
| 2 | 14 | 8101108/01 | instructor | دکتر ترکمانی | strip | additional | Pending | |
| 2 | 14 | 8101108/01 | title | بررسی حالات گذرا در سیستمهای قدرت | strip | initial | Pending | |
| 2 | 15 | 8111012/01 | instructor | دکتر مهرج قدس | strip | additional | Pending | |
| 2 | 15 | 8111012/01 | title | طراحی ماشینهای الکتریکی بزرگ | strip | additional | Pending | |
| 2 | 16 | 8111021/03 | instructor | دکتر عابدینی | strip | additional | Pending | |
| 2 | 16 | 8111021/03 | title | روش تحقیق 2 گرایش سیستمهای قدرت | strip | additional | Pending | |
| 2 | 18 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | strip | additional | Pending | |
| 2 | 19 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | additional | Pending | |
| 3 | 5 | 8111068/01 | title | تئوری اطلاعات و یادگیری | strip | additional | Pending | |
| 3 | 6 | 8111069/01 | instructor | دکتر اخوان | strip | additional | Pending | |
| 3 | 6 | 8111069/01 | title | پردازش آرایه ای | strip | additional | Pending | |
| 3 | 7 | 8101172/01 | instructor | دکتر حقی | isolated | additional | Pending | |
| 3 | 7 | 8101172/01 | title | تئوری کدینگ | strip | additional | Pending | |
| 3 | 8 | 8111063/01 | instructor | دکتر محمدپور اقدم | isolated | initial | Pending | |
| 3 | 8 | 8111063/01 | title | سیستمهای رادار | strip | initial | Pending | |
| 3 | 9 | 8101967/01 | instructor | دکتر عامری | strip | additional | Pending | |
| 3 | 10 | 8101452/01 | instructor | دکتر فرجی دانا | strip | additional | Pending | |
| 3 | 10 | 8101452/01 | title | روشهای عددی در الکترومغناطیس | strip | initial | Pending | |
| 3 | 11 | 8101529/01 | instructor | دکتر راشد | strip | additional | Pending | |
| 3 | 12 | 8101073/01 | instructor | دکتر شاه آبادی | strip | additional | Pending | |
| 3 | 13 | 8101637/01 | instructor | دکتر عمارلو | strip | additional | Pending | |
| 3 | 13 | 8101637/01 | title | فوتونیک مجتمع ( مباحث ویژه در مخابرات) | strip | additional | Pending | |
| 3 | 14 | 8111021/01 | instructor | دکتر کمره ای | strip | additional | Pending | |
| 3 | 14 | 8111021/01 | title | روش تحقیق 2 گرایش مخابرات | strip | additional | Pending | |
| 3 | 15 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | isolated | additional | Pending | |
| 3 | 16 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | additional | Pending | |
| 4 | 4 | 8101501/01 | instructor | دکتر ابوالقاسمی + دکتر توسلی پور | strip | additional | Pending | |
| 4 | 4 | 8101501/01 | title | یادگیری ماشین (در سامانه بهستان بنا به دلایلی روز شنبه ساعت 7:30الی 9 ثبت شده در صورتیکه ساعت 10:30 الی 12 است) | strip | additional | Pending | |
| 4 | 5 | 8101062/01 | instructor | دکتر کبریائی | isolated | additional | Pending | |
| 4 | 6 | 8111042/01 | instructor | دکتر کلهر | isolated | additional | Pending | |
| 4 | 7 | 8111037/01 | instructor | دکتر یزدان پناه | isolated | additional | Pending | |
| 4 | 9 | 8111007/01 | instructor | دکتر کبریائی | isolated | initial | Pending | |
| 4 | 9 | 8111007/01 | title | بهینه سازی و یادگیری توزیع شده | strip | additional | Pending | |
| 4 | 10 | 8101994/01 | instructor | دکتر بهرامی | strip | additional | Pending | |
| 4 | 10 | 8101994/01 | title | سیستمهای دینامیک در علوم اعصاب | strip | additional | Pending | |
| 4 | 13 | 8101272/02 | instructor | دکتر سرافراز | strip | additional | Pending | |
| 4 | 14 | 8111041/01 | instructor | دکتر عباسیان | strip | additional | Pending | |
| 4 | 15 | 8111021/05 | instructor | دکتر اعرابی | strip | additional | Pending | |
| 4 | 15 | 8111021/05 | title | روش تحقیق 2 گروه کنترل | strip | initial | Pending | |
| 4 | 16 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | strip | additional | Pending | |
| 4 | 17 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | additional | Pending | |
| 5 | 4 | 8111010/01 | title | یادگیری تعاملی | strip | additional | Pending | |
| 5 | 5 | 8101501/01 | instructor | دکتر ابوالقاسمی + دکتر توسلی پور | strip | additional | Pending | |
| 5 | 5 | 8101501/01 | title | یادگیری ماشین (در سامانه بهستان بنا به دلایلی روز شنبه ساعت 7:30الی 9 ثبت شده در صورتیکه کلاس در ساعت 10:30 الی 12 است) | strip | additional | Pending | |
| 5 | 6 | 8101187/01 | instructor | دکترطالع ماسوله | strip | additional | Pending | |
| 5 | 7 | 8101834/01 | instructor | دکتر اسدپور | isolated | additional | Pending | |
| 5 | 8 | 8111042/01 | instructor | دکتر کلهر | isolated | additional | Pending | |
| 5 | 9 | 8101947/01 | instructor | دکتر ابوالقاسمی | strip | additional | Pending | |
| 5 | 9 | 8101947/01 | title | استنباط آماری | strip | additional | Pending | |
| 5 | 11 | 8101573/01 | title | پردازش زبان طبیعی | strip | additional | Pending | |
| 5 | 12 | 8111092/01 | instructor | دکتر دوستی | strip | initial | Pending | |
| 5 | 12 | 8111092/01 | title | سامانه های یادگیری ماشین توزیع شده | strip | additional | Pending | |
| 5 | 14 | 8111084/01 | instructor | دکتر توسلی پور | strip | additional | Pending | |
| 5 | 14 | 8111084/01 | title | مدلهای مولد | strip | additional | Pending | |
| 5 | 17 | 8111003/01 | instructor | دکتر سپهری | isolated | additional | Pending | |
| 5 | 18 | 8101344/01 | title | علوم اعصاب محیطی (مباحث ویژه 1 ) | strip | additional | Pending | |
| 5 | 19 | 8101345/01 | title | هوش مصنوعی در تحلیل بازارهای مالی (مباحث ویژه 2) | strip | initial | Pending | |
| 5 | 21 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | isolated | additional | Pending | |
| 5 | 22 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | additional | Pending | |
| 6 | 4 | 8101427/01 | instructor | دکتر صفری | strip | additional | Pending | |
| 6 | 4 | 8101427/01 | title | معماری کامپیوتر پیشرفته | strip | additional | Pending | |
| 6 | 5 | 8101682/01 | instructor | دکتر محمدی | strip | initial | Pending | |
| 6 | 6 | 8101920/01 | instructor | دکتر کارگهی | strip | additional | Pending | |
| 6 | 7 | 8111423/01 | instructor | دکتر یزدانی | strip | additional | Pending | |
| 6 | 8 | 8101511/01 | instructor | دکتر یزدانی | strip | additional | Pending | |
| 6 | 8 | 8101511/01 | note | ظرفیت 18 نفر | strip | initial | Pending | |
| 6 | 8 | 8101511/01 | title | شبکه های کامپیوتری پیشرفته | strip | additional | Pending | |
| 6 | 9 | 8101324/01 | instructor | دکتر نوابی | strip | additional | Pending | |
| 6 | 9 | 8101324/01 | title | آزمون پذیری | strip | additional | Pending | |
| 6 | 10 | 8111098/01 | instructor | دکتر خونساری | strip | additional | Pending | |
| 6 | 10 | 8111098/01 | note | ظرفیت 10 نفر | strip | initial | Pending | |
| 6 | 10 | 8111098/01 | title | پردازش اطلاعات کوانتومی | strip | additional | Pending | |
| 6 | 11 | 8101946/01 | title | متدولوژی طراحی اتوماتیک سیستمهای دیجیتال | strip | additional | Pending | |
| 6 | 12 | 8111021/08 | instructor | دکتر صالحی +دکتر مدرسی | isolated | additional | Pending | |
| 6 | 13 | 8111092/01 | instructor | دکتر دوستی | strip | additional | Pending | |
| 6 | 13 | 8111092/01 | title | سامانه های یادگیری ماشین توزیع شده | strip | additional | Pending | |
| 6 | 14 | 8111101/01 | instructor | دکتر مدرسی + دکتر صالحی | strip | additional | Pending | |
| 6 | 14 | 8111101/01 | title | هوش مصنوعی در سامانه های نهفته | strip | initial | Pending | |
| 6 | 15 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | strip | additional | Pending | |
| 6 | 16 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | additional | Pending | |
| 7 | 4 | 8101920/01 | instructor | دکتر کارگهی | strip | additional | Pending | |
| 7 | 5 | 8101500/01 | instructor | دکتر شاکری | strip | additional | Pending | |
| 7 | 5 | 8101500/01 | title | بازیابی هوشمند اطلاعات | strip | additional | Pending | |
| 7 | 6 | 8101596/01 | instructor | دکتر رهگذر+ دکتر زاهدی | strip | additional | Pending | |
| 7 | 6 | 8101596/01 | title | پایگاه داده پیشرفته | strip | initial | Pending | |
| 7 | 7 | 8101511/01 | instructor | دکتر یزدانی | strip | additional | Pending | |
| 7 | 7 | 8101511/01 | note | ظرفیت 18 نفر | strip | initial | Pending | |
| 7 | 7 | 8101511/01 | title | شبکه های کامپیوتری پیشرفته | strip | additional | Pending | |
| 7 | 8 | 8111423/01 | instructor | دکتر یزدانی | strip | additional | Pending | |
| 7 | 9 | 8101834/01 | instructor | دکتر اسدپور | isolated | initial | Pending | |
| 7 | 10 | 8111043/01 | instructor | دکتر ظروفی | strip | additional | Pending | |
| 7 | 10 | 8111043/01 | title | پردازش تصاویر دیجیتال | strip | additional | Pending | |
| 7 | 12 | 8101951/01 | title | مدلسازی و درستی یابی صوری | strip | additional | Pending | |
| 7 | 13 | 8101947/01 | instructor | دکتر ابوالقاسمی | strip | additional | Pending | |
| 7 | 13 | 8101947/01 | title | استنباط آماری | strip | additional | Pending | |
| 7 | 14 | 8111112/01 | instructor | دکتر سعیدی | strip | additional | Pending | |
| 7 | 14 | 8111112/01 | title | امنیت حریم خصوصی کاربرمحور | isolated | additional | Pending | |
| 7 | 15 | 8111021/09 | title | روش تحقیق 2 گرایش نرم افزار | strip | additional | Pending | |
| 7 | 16 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | strip | additional | Pending | |
| 7 | 17 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | additional | Pending | |
| 8 | 4 | 8101431/01 | instructor | دکتر ستاره دان | strip | additional | Pending | |
| 8 | 5 | 8111058/01 | instructor | دکتر ستاره دان | strip | additional | Pending | |
| 8 | 5 | 8111058/01 | title | ابزار دقیق پزشکی (بیواینسترومنت) | strip | additional | Pending | |
| 8 | 6 | 8101963/01 | instructor | دکتر حسین زاده +دکتر حکاک زاده | strip | additional | Pending | |
| 8 | 7 | 8111043/01 | instructor | دکتر ظروفی | strip | additional | Pending | |
| 8 | 7 | 8111043/01 | title | پردازش تصاویر دیجیتال | strip | additional | Pending | |
| 8 | 8 | 8101994/01 | instructor | دکتر بهرامی | strip | additional | Pending | |
| 8 | 8 | 8101994/01 | title | سیستمهای دینامیک در علوم اعصاب | strip | additional | Pending | |
| 8 | 9 | 8111021/02 | instructor | دکتر سلطانیان زاده | strip | additional | Pending | |
| 8 | 10 | 8101964/01 | title | آشوب و کاربردهای آن در مهندسی پزشکی | strip | additional | Pending | |
| 8 | 11 | 8111059/01 | instructor | دکتر حسین زاده | strip | initial | Pending | |
| 8 | 12 | 8101414/01 | instructor | دکتر سلطانیان زاده | strip | additional | Pending | |
| 8 | 13 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | strip | additional | Pending | |
| 8 | 14 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | initial | Pending | |
| 9 | 4 | 8101324/01 | instructor | دکتر نوابی | strip | additional | Pending | |
| 9 | 4 | 8101324/01 | title | آزمون پذیری | strip | additional | Pending | |
| 9 | 5 | 8101946/01 | title | متدولوژی طراحی اتوماتیک سیستمهای دیجیتال | isolated | additional | Pending | |
| 9 | 6 | 8101365/01 | instructor | دکتر معصومی | strip | additional | Pending | |
| 9 | 7 | 8101427/01 | instructor | دکتر صفری | strip | initial | Pending | |
| 9 | 7 | 8101427/01 | title | معماری کامپیوتر پیشرفته | isolated | additional | Pending | |
| 9 | 8 | 8111021/13 | title | روش تحقیق 2 گرایش سیستمهای دیجیتال | isolated | initial | Pending | |
| 9 | 9 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | isolated | additional | Pending | |
| 9 | 10 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | additional | Pending | |
| 10 | 4 | 8101922/01 | instructor | دکتر شاه منصوری | strip | additional | Pending | |
| 10 | 4 | 8101922/01 | title | شبکه های سلولی | strip | additional | Pending | |
| 10 | 5 | 8111071/01 | instructor | دکتر شاه منصوری | strip | additional | Pending | |
| 10 | 5 | 8111071/01 | title | شبکه های مخابرات داده | strip | additional | Pending | |
| 10 | 6 | 8111068/01 | title | تئوری اطلاعات و یادگیری | strip | additional | Pending | |
| 10 | 7 | 8101511/01 | instructor | دکتر یزدانی | strip | additional | Pending | |
| 10 | 7 | 8101511/01 | note | ظرفیت 18 نفر | strip | initial | Pending | |
| 10 | 7 | 8101511/01 | title | شبکه های کامپیوتری پیشرفته | strip | additional | Pending | |
| 10 | 8 | 8111098/01 | instructor | دکتر خونساری | strip | initial | Pending | |
| 10 | 8 | 8111098/01 | note | ظرفیت 10 نفر | isolated | initial | Pending | |
| 10 | 8 | 8111098/01 | title | پردازش اطلاعات کوانتومی | strip | additional | Pending | |
| 10 | 9 | 8111423/01 | instructor | دکتر یزدانی | strip | additional | Pending | |
| 10 | 10 | 8101931/01 | title | امنیت مخابرات (رمزنگاری ) | strip | additional | Pending | |
| 10 | 11 | 8101920/01 | instructor | دکتر کارگهی | strip | additional | Pending | |
| 10 | 13 | 8101835/01 | title | سیستمهای چند رسانه ای پیشرفته | strip | additional | Pending | |
| 10 | 14 | 8111112/01 | instructor | دکتر سعیدی | strip | additional | Pending | |
| 10 | 14 | 8111112/01 | title | امنیت حریم خصوصی کاربرمحور | strip | additional | Pending | |
| 10 | 15 | 1111031/01 | title | رساله دکترا ( از ورودی 92 به بعد ) | isolated | initial | Pending | |
| 10 | 16 | 8120163/01 | title | پایان نامه مقطع کارشناسی ارشد | strip | additional | Pending | |

## Return to the project owner

| Field | Reviewer entry |
| --- | --- |
| Independent human reviewer and date | |
| Pinned PDF checksum verified | |
| Data revision and pages reviewed | |
| Follow-up corrections reviewed | |
| Initial sample totals for match, error and unclear | |
| Escalation required and completed | |
| Escalation totals for match, error and unclear | |
| Findings, corrected cell IDs, and evidence locations | |
| Decision (approved, needs correction, or pending) | |

The blind-test custodian and second reviewer must also be named separately in the freeze checklist. This review packet does not appoint either person or authorize corpus freeze.
