import json
from hmac import compare_digest

import streamlit as st

from api.conversation import ask as ask_with_context
from faculty_assistant.answering import llm_from_env
from faculty_assistant.config import ROOT, load_embedding_settings, local_environment
from faculty_assistant.storage import KnowledgeBase, SourceMetadata
from presentation import theme
from presentation.examples import example_questions

SOURCE_KINDS = {
    "": "تشخیص خودکار یا متن عمومی",
    "schedule": "برنامهٔ کلاس‌ها",
    "curriculum": "چارت درسی",
    "regulation": "آیین‌نامه",
    "learning": "منبع آموزشی",
}

st.set_page_config(page_title="دستیار دانش دانشکده", page_icon=":material/menu_book:", layout="wide")
st.html(theme.stylesheet())

STATUS = {
    "answer": ("پاسخ با استناد", "good"),
    "partial": ("پاسخ جزئی", "warn"),
    "conflict": ("تعارض در اسناد", "bad"),
}


def choose_example(text: str) -> None:
    st.session_state.question = text
    st.session_state.ask_example = True


kb = KnowledgeBase()
documents = kb.documents()
st.html(theme.hero(
    "دستیار دانش دانشکده",
    "پاسخ دربارهٔ درس‌ها، استادان، برنامه و آیین‌نامه، همراه با شاهد از متن سند",
    [f"{len(documents)} سند فعال"],
))
if local_environment().get("FACULTY_DEMO_DATA") == "1":
    st.info("این نمونه با اسناد ساختگی اجرا می‌شود.", icon=":material/science:")
qa, admin, evaluation = st.tabs([
    ":material/search: پرسش از اسناد", ":material/folder_open: مدیریت اسناد", ":material/analytics: ارزیابی",
])

with qa:
    empty_notice = st.empty()  # A fixed slot keeps the form's position stable once documents arrive.
    if not documents:
        empty_notice.warning("پایگاه دانش خالی است. از تب مدیریت اسناد سند اضافه کنید یا دادهٔ نمونه را بارگذاری کنید.")
    try:
        generator = llm_from_env(kb.settings)
    except ValueError as exc:
        st.error(str(exc))
        generator = None
    st.caption("پاسخ‌گو: شواهد ساختاریافته و انتخاب شاهد با مدل زبانی" if generator
               else "پاسخ‌گو: گزیدهٔ مستقیم از سند")
    with st.form("ask"):
        question = st.text_input("پرسش فارسی", key="question", max_chars=kb.settings.max_question_chars, placeholder="پیش‌نیاز یادگیری عمیق چیست؟")
        labels = {"bm25": "BM25 · واژه‌ها", "char3": "شباهت سه‌حرفی", "fusion": "ادغام رتبهٔ واژه و سه‌حرفی"}
        try:
            if load_embedding_settings():
                labels["hybrid"] = "ترکیبی · بردار چندزبانه و BM25"
        except ValueError as exc:
            st.error(str(exc))
        default = kb.settings.retrieval_method if kb.settings.retrieval_method in labels else "bm25"
        options, submit = st.columns([3, 1], vertical_alignment="bottom")
        method = options.selectbox("روش بازیابی", list(labels), index=list(labels).index(default), format_func=labels.__getitem__)
        synthesize = st.checkbox("جمله‌بندی پاسخ با مدل و بررسی استناد هر گزاره") if generator else False
        ask = submit.form_submit_button("پاسخ را پیدا کن", type="primary", icon=":material/search:", width="stretch")
    ask = st.session_state.pop("ask_example", False) or ask
    if not ask and (examples := example_questions(kb.chunks())):
        with st.container(key="examples"):
            st.caption("نمونه پرسش از اسناد فعال")
            for number, example in enumerate(examples):
                st.button(example, key=f"example-{number}", on_click=choose_example, args=(example,),
                          icon=":material/chat:", width="stretch")
    if ask:
        try:
            section_clarification = st.session_state.pop("section_clarification", None)
            if synthesize:
                generator = llm_from_env(kb.settings, synthesize=True)
            with st.spinner("در حال بررسی منابع…"):
                result, context = ask_with_context(kb, question, method, generator,
                                                   section_clarification=section_clarification,
                                                   context=st.session_state.get("course_context"), synthesize=synthesize)
            st.session_state.course_context = context
            if result.section_clarification is not None:
                st.session_state.section_clarification = result.section_clarification
            if result.notice:
                st.warning(result.notice)
            if result.citations:
                label, tone = STATUS.get(result.action, STATUS["answer"])
                with st.container(border=True, key="answer"):
                    st.html(theme.chips(theme.chip(label, tone), theme.chip(f"{len(result.citations)} استناد")))
                    if result.mode == "generation":
                        st.caption("متن را مدل زبانی با استناد به گزیده‌ها جمله‌بندی کرده است.")
                    if result.action == "conflict":
                        st.warning(result.text, icon=":material/warning:")
                    else:
                        st.text(result.text)
                st.subheader("منابع")
                for i, citation in enumerate(result.citations, start=1):
                    chunk = citation.chunk
                    page = f" · صفحهٔ {chunk.page}" if chunk.page is not None else ""
                    with st.expander(f"[{i}] {chunk.source} · نسخهٔ {chunk.version}{page}"):
                        st.text(chunk.filename)
                        entry_years = chunk.metadata.entry_years
                        context = " · ".join(filter(None, (
                            chunk.metadata.institution, chunk.metadata.term,
                            f"سال ورود {entry_years}" if entry_years else "",
                        )))
                        if context:
                            st.caption(context)
                        if chunk.metadata.source_url:
                            st.link_button("مشاهدهٔ مأخذ", chunk.metadata.source_url)
                        if chunk.metadata.source_version_date:
                            st.caption(f"تاریخ نسخهٔ منبع · {chunk.metadata.source_version_date}")
                        if chunk.metadata.source_status == "mirror_snapshot":
                            st.caption("نسخهٔ آینه‌شده · آخرین تغییرات دانشگاه تأیید نشده است.")
                        elif chunk.metadata.source_status == "staged_mirror":
                            st.caption("دادهٔ موقت از آینهٔ عمومی · نیازمند ممیزی کامل و تأیید دامنه")
                        elif chunk.metadata.source_status == "unverified_replacement":
                            st.caption("سند جایگزین · مأخذ و شمارهٔ صفحهٔ نسخهٔ پیشین اعتبار ندارند.")
                        elif chunk.metadata.source_status == "operator_supplied":
                            st.caption("دامنهٔ سند را ثبت‌کننده وارد کرده است.")
                        if citation.quote and citation.quote in chunk.text:
                            st.caption("عبارت پشتیبان در متن نمایه‌شده")
                            st.html(theme.quotation(citation.quote))
                        else:
                            st.caption("گزیدهٔ استناد")
                            st.text(citation.quote)
            else:
                st.info(result.message, icon=":material/info:")
        except (ValueError, RuntimeError) as exc:
            st.error(str(exc))

with admin:
    password = local_environment().get("FACULTY_ADMIN_PASSWORD") or ""
    if not password.strip():
        st.info("مدیریت اسناد غیرفعال است. برای فعال‌کردن آن، FACULTY_ADMIN_PASSWORD را تنظیم کنید.")
    elif not compare_digest(
            st.text_input("رمز مدیریت", type="password").encode(), password.encode()):
        st.info("برای افزودن، جایگزینی یا حذف اسناد رمز مدیریت را وارد کنید.")
    else:
        notice = st.session_state.pop("notice", None)
        if notice:
            st.success(notice)
        for issue in st.session_state.pop("pdf_warnings", []):
            st.warning(issue)
        docs = {doc.source: doc for doc in kb.documents()}
        st.subheader("اسناد فعال")
        if docs:
            archived = kb.archived_versions()
            rows = []
            for doc in docs.values():
                details = [doc.filename, doc.metadata.institution, doc.metadata.term]
                if doc.metadata.entry_years:
                    details.append(f"سال ورود {doc.metadata.entry_years}")
                versions = [f"نسخهٔ {doc.version}"]
                if doc.source in archived:
                    versions.append("بایگانی: نسخهٔ " + "، ".join(map(str, archived[doc.source])))
                rows.append((doc.source, " · ".join(filter(None, details)), versions))
            st.html(theme.document_list(rows))
        else:
            st.caption("هنوز سندی وارد نشده است.")

        action = st.radio("عملیات", ["افزودن", "جایگزینی", "حذف"], horizontal=True)
        if action != "افزودن" and not docs:
            st.info("برای این عملیات ابتدا یک سند اضافه کنید.")
        else:
            form_revision = st.session_state.get("admin_form_revision", 0)
            with st.form(f"admin-{action}-{form_revision}"):
                if action == "افزودن":
                    source = st.text_input("نام منبع", max_chars=kb.settings.max_source_chars)
                else:
                    target = st.selectbox("منبع و نسخه", [(doc.source, doc.version) for doc in docs.values()],
                                          index=None, format_func=lambda pair: f"{pair[0]} · نسخهٔ {pair[1]}")
                    confirmed = st.checkbox(f"عملیات «{action}» روی نسخهٔ انتخاب‌شده را تأیید می‌کنم.")
                if action == "حذف":
                    st.warning("حذف برگشت‌پذیر نیست و نسخه‌های بایگانی‌شدهٔ سند را هم پاک می‌کند.", icon=":material/warning:")
                if action != "حذف":
                    upload = st.file_uploader("فایل سند", type=["pdf", "txt", "md", "markdown"], max_upload_size=kb.settings.max_file_mib)
                    reviewed = st.checkbox("مأخذ و محتوای این نسخه را بررسی کرده‌ام و انتشار آن را تأیید می‌کنم.")
                    st.caption("بعد از ذخیره، متن سند می‌تواند در پاسخ و بخش شواهد نمایش داده شود.")
                    with st.expander("دامنهٔ سند (اختیاری)"):
                        institution = st.text_input("دانشگاه", max_chars=120)
                        term = st.text_input("نیمسال", placeholder="نیمسال اول ۱۴۰۵", max_chars=80)
                        entry_years = st.text_input("سال‌های ورود", placeholder="۱۴۰۳، ۱۴۰۴", max_chars=100)
                        source_kind = st.selectbox("نوع سند", list(SOURCE_KINDS), format_func=SOURCE_KINDS.__getitem__)
                        st.caption("اگر دامنه را دستی وارد می‌کنید، هنگام جایگزینی مقادیر معتبر نسخهٔ تازه را دوباره ثبت کنید.")
                save = st.form_submit_button(action, type="primary")
            if save:
                warnings = []
                try:
                    version = None
                    if action != "افزودن":
                        if target is None or not confirmed:
                            raise ValueError("ابتدا سند و نسخه را انتخاب کنید و عملیات را تأیید کنید.")
                        source, version = target
                    if action == "حذف":
                        kb.delete(source, version)
                        st.session_state.notice = "سند حذف شد."
                    else:
                        if upload is None:
                            raise ValueError("یک فایل انتخاب کنید.")
                        institution, term, entry_years = (value.strip() for value in (institution, term, entry_years))
                        if (term or entry_years) and not institution:
                            raise ValueError("برای ثبت نیمسال یا سال ورود، دانشگاه را وارد کنید.")
                        if not reviewed:
                            raise ValueError("پیش از ذخیره، مأخذ و محتوای همین نسخه را بررسی و تأیید کنید.")
                        metadata = None
                        if any((institution, term, entry_years, source_kind)):
                            metadata = SourceMetadata(institution=institution, term=term, entry_years=entry_years,
                                                      source_kind=source_kind, source_status="operator_supplied")
                        saved = kb.put(source, upload.name, upload.getvalue(), replace_version=version, warnings=warnings,
                                       metadata=metadata)
                        st.session_state.pdf_warnings = warnings
                        st.session_state.notice = f"سند ذخیره شد. نسخهٔ {saved.version}"
                    st.session_state.admin_form_revision = form_revision + 1
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
                    for issue in warnings:
                        st.warning(issue)

with evaluation:
    st.subheader("آزمون کنارگذاشته‌شده")
    heldout_runs = {
        "مجموعهٔ دوم · اجرای اول، کور": "heldout2-first-run.json",
        "مجموعهٔ اول · اجرای اول، کور": "heldout-first-run.json",
        "مجموعهٔ دوم · پس از اصلاح، غیرکور": "heldout2-after-fixes.json",
        "مجموعهٔ اول · پس از اصلاح، غیرکور": "heldout-after-fixes.json",
    }
    chosen = st.selectbox("اجرای ثبت‌شده", list(heldout_runs))
    system_labels = {"plain_rag": "بازیابی و استخراج ساده", "full": "سامانهٔ کامل"}
    try:
        heldout = json.loads((ROOT / "reports/runs" / heldout_runs[chosen]).read_text(encoding="utf-8"))["methods"]
        comparison = [
            {
                "بازیاب": name,
                "Recall@1": data["retrieval"]["recall_at_1"],
                "Recall@5": data["retrieval"]["recall_at_5"],
                "MRR@10": data["retrieval"]["mrr_at_10"],
                "مسیر پاسخ": label,
                "پاسخ درست با استناد درست": f'{data[system]["summary"]["passed"]} / {data[system]["summary"]["questions"]}',
                "بازهٔ ۹۵٪": " تا ".join(map(str, data[system]["summary"]["pass_rate_95ci"])),
                "خودداری درست": data[system]["summary"]["correct_abstentions"],
            }
            for name, data in heldout.items() for system, label in system_labels.items()
        ]
    except (OSError, ValueError, KeyError, TypeError):
        st.info("خروجی آزمون کنارگذاشته‌شده در دسترس نیست.")
    else:
        st.caption("سؤال‌ها را یک عامل هوش مصنوعیِ جدا، بدون دیدن کد و سؤال‌های توسعه نوشته است. برچسب‌ها بازبین انسانی ندارند.")
        best = {system: max((data[system]["summary"] for data in heldout.values()), key=lambda item: item["passed"])
                for system in system_labels}
        st.html(theme.tiles([
            (f'{best["full"]["passed"]} / {best["full"]["questions"]}', "پاسخ درست سامانهٔ کامل، بهترین بازیاب"),
            (f'{best["plain_rag"]["passed"]} / {best["plain_rag"]["questions"]}', "پاسخ درست استخراج ساده، بهترین بازیاب"),
            (best["full"]["correct_abstentions"].replace("/", " / "), "خودداری درست سامانهٔ کامل"),
        ]))
        st.html(theme.paired_bars(
            "تعداد پاسخ درست با استناد درست",
            [(system_labels["full"], "series-full"), (system_labels["plain_rag"], "series-plain")],
            [(name, [(data[system]["summary"]["passed"], data[system]["summary"]["questions"]) for system in ("full", "plain_rag")])
             for name, data in heldout.items()],
        ))
        with st.expander("جدول کامل معیارها"):
            st.table(comparison)
        failed_method = st.selectbox("بازیاب برای مرور خطاها", list(heldout), key="heldout_method")
        failures = [case for case in heldout[failed_method]["full"]["cases"] if not case["passed"]]
        st.caption(f"خطاهای سامانهٔ کامل · {len(failures)} مورد")
        for case in failures:
            with st.expander(f'{case["id"]} · {case["question"]}'):
                st.caption(f'پاسخ مرجع · {case["gold_answer"] or "خودداری"}')
                st.text(case["answer"])

    st.subheader("نتایج آزمون توسعه")
    st.caption("پرسش‌های شناخته‌شده‌ای که هنگام توسعه دیده شده‌اند")
    reports = {
        "استخراج مستقیم": "m5-pilot.json",
        "استخراج مستقیم · ترکیب پیشین": "m5-pilot-offset60.json",
        "مدل زبانی محلی": "m5-pilot-model-current.json",
        "مدل زبانی محلی · پرامپت پیشین": "m5-pilot-model.json",
    }
    report = st.selectbox("مسیر پاسخ در اجرای ثبت‌شده", list(reports))
    saved_run = ROOT / "reports/runs" / reports[report]
    try:
        results = json.loads(saved_run.read_text(encoding="utf-8"))
        methods = results["runs"]["configured"]["methods"]
    except (OSError, ValueError, KeyError, TypeError):
        st.info("خروجی ثبت‌شدهٔ ارزیابی در دسترس نیست.")
    else:
        if offset := results.get("hybrid_rrf_offset"):
            st.caption(f"آفست ادغام رتبه‌ها در روش ترکیبی · {offset}")
        st.table([
            {
                "روش": method,
                "موفقیت عملی": f'{data["summary"]["practical_passes"]} / {data["summary"]["questions"]}',
                "یادآوری شواهد در ۵ نتیجه": data["summary"]["recall_at_5"],
                "پوشش شواهد ارسالی به مدل": data["summary"].get("model_candidate_recall"),
                "F1 خودداری": data["summary"]["abstention_f1"],
                "تأخیر صدک ۹۵ (میلی‌ثانیه)": data["summary"]["p95_ms"],
            }
            for method, data in methods.items()
        ])
        method = st.selectbox("روش گزارش", list(methods), key="evaluation_method")
        for case in methods[method]["cases"]:
            recall = case.get("recall_at_5")
            missed_evidence = recall is not None and recall < 1
            if not case["practical_pass"] or missed_evidence:
                with st.expander(f'{case["id"]} · {case["question"]}'):
                    st.caption(f'اقدام مورد انتظار {case["expected_action"]} · اقدام ثبت‌شده {case["action"]}')
                    if missed_evidence:
                        st.caption(f"پوشش شواهد در پنج نتیجهٔ اول {recall:.0%}")
                    if (candidate_recall := case.get("model_candidate_recall")) is not None:
                        st.caption(f"پوشش شواهد ارسالی به مدل {candidate_recall:.0%}")
                    st.text(case["answer"])
