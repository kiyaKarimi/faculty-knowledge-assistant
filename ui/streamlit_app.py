import json
import random
from hmac import compare_digest

import streamlit as st

from api.conversation import ask as ask_with_context
from core.answers import Answer
from faculty_assistant.answering import llm_from_env
from faculty_assistant.config import ROOT, load_embedding_settings, local_environment
from faculty_assistant.storage import KnowledgeBase, SourceMetadata
from presentation import theme, view
from presentation.examples import example_questions

SOURCE_KINDS = {
    "": "تشخیص خودکار یا متن عمومی",
    "schedule": "برنامهٔ کلاس‌ها",
    "curriculum": "چارت درسی",
    "regulation": "آیین‌نامه",
    "learning": "منبع آموزشی",
}

ACTIONS = {
    "افزودن": ("سند تازه", "سند را اضافه کن"),
    "جایگزینی": ("نسخهٔ جدید یک سند", "نسخهٔ جدید را بگذار"),
    "حذف": ("حذف سند", "سند را پاک کن"),
}

st.set_page_config(page_title="دستیار دانش دانشکده", page_icon=":material/menu_book:", layout="centered")
st.html(theme.stylesheet())

NOT_FOUND = "در این سندها جوابی برای این پرسش پیدا نشد."
METHODS = {"bm25": "واژه‌ها (BM25)", "char3": "شباهت املایی (سه‌حرفی)", "fusion": "واژه و املا با هم"}
STATUS_NOTES = {
    "mirror_snapshot": "نسخهٔ آینه‌شده · آخرین تغییرات دانشگاه تأیید نشده است.",
    "staged_mirror": "دادهٔ موقت از آینهٔ عمومی · نیازمند ممیزی کامل و تأیید دامنه",
    "unverified_replacement": "سند جایگزین · مأخذ و شمارهٔ صفحهٔ نسخهٔ پیشین اعتبار ندارند.",
    "operator_supplied": "دامنهٔ سند را ثبت‌کننده وارد کرده است.",
}
UNOFFICIAL = {"mirror_snapshot", "staged_mirror", "unverified_replacement"}


def ask_this(text: str) -> None:
    st.session_state.question = text
    st.session_state.ask_now = True


def question_buttons(title: str, questions: list[str], prefix: str) -> None:
    if questions:
        with st.container(key=f"{prefix}-list", gap=None):
            st.caption(title)
            for number, text in enumerate(questions):
                st.button(text, key=f"{prefix}-{number}", on_click=ask_this, args=(text,), type="tertiary")


def show_answer(result) -> None:
    if result.action == "conflict":
        st.warning(result.message)
    elif result.action == "partial":
        st.warning(f"این جواب کامل نیست. {result.message}")
    if text := view.answer(result):
        st.html(text)
    if result.mode == "generation":
        st.caption("متن را مدل زبانی از روی همین سندها نوشته است.")


def show_source(citation, number: int | None) -> None:
    chunk, metadata = citation.chunk, citation.chunk.metadata
    st.html(view.source(citation, number))
    if metadata.source_status in UNOFFICIAL:
        st.caption("این سند رسمی نیست؛ پیش از تصمیم‌گیری با آموزش دانشکده چک کنید.")
    with st.expander("مشخصات سند"):
        st.text(chunk.filename)
        entry_years = metadata.entry_years
        scope = " · ".join(filter(None, (metadata.institution, metadata.term, f"سال ورود {entry_years}" if entry_years else "")))
        if scope:
            st.caption(scope)
        if metadata.source_version_date:
            st.caption(f"تاریخ نسخهٔ منبع · {metadata.source_version_date}")
        if metadata.source_status in STATUS_NOTES:
            st.caption(STATUS_NOTES[metadata.source_status])
        if metadata.source_url:
            st.link_button("باز کردن سند اصلی", metadata.source_url)


@st.cache_data
def trial_cases() -> list[dict]:
    lines = (ROOT / "data/eval/heldout2.jsonl").read_text(encoding="utf-8").splitlines()
    cases = [json.loads(line) for line in lines if line.strip()]
    random.Random(0).shuffle(cases)
    return cases


def judge(verdict: bool | None) -> None:
    if verdict is not None:
        st.session_state.setdefault("verdicts", []).append(verdict)
    st.session_state.trial_index = st.session_state.get("trial_index", 0) + 1
    st.session_state.trial_open = False


@st.fragment
def trial(cases: list[dict]) -> None:
    st.caption("یکی از پرسش‌های آزمون را همین حالا از سامانه بپرسید و خودتان بگویید درست جواب داد یا نه. "
               "پرسش‌ها به ترتیب تصادفی‌اند و آن‌هایی که سامانه بلد نیست هم بینشان هست.")
    case = cases[st.session_state.get("trial_index", 0) % len(cases)]
    st.html(view.try_question(case["question"]))
    run, skip = st.columns([1, 1])
    if run.button("از سامانه بپرس", key="trial-run", type="primary", width="stretch"):
        st.session_state.trial_open = True
    skip.button("یک پرسش دیگر", key="trial-skip", on_click=judge, args=(None,), width="stretch")
    if st.session_state.get("trial_open"):
        result, _ = ask_with_context(kb, case["question"], kb.settings.retrieval_method, None,
                                     section_clarification=None, context=None, synthesize=False)
        st.caption("جواب سامانه")
        if result.citations:
            show_answer(result)
            for number, citation in enumerate(result.citations, start=1):
                st.html(view.source(citation, number if len(result.citations) > 1 else None))
        else:
            st.html(view.plain(NOT_FOUND if result.message == Answer().message else result.message))
        st.caption("جواب مرجع")
        st.html(view.plain(case["gold_answer"] if case["answerable"] else "در سندها نیست. سامانه باید همین را بگوید."))
        st.caption("سامانه درست جواب داد؟")
        yes, no = st.columns([1, 1])
        yes.button("بله، درست بود", key="trial-yes", on_click=judge, args=(True,), width="stretch")
        no.button("نه، اشتباه بود", key="trial-no", on_click=judge, args=(False,), width="stretch")
    if verdicts := st.session_state.get("verdicts"):
        st.markdown(view.persian(f"تا اینجا {len(verdicts)} پرسش را سنجیده‌اید و {sum(verdicts)} جواب درست بود."))


kb = KnowledgeBase()
documents = kb.documents()
kinds = [label for kind, label in view.SOURCE_KINDS.items() if any(doc.metadata.source_kind == kind for doc in documents)]
summary = f"جواب را از {view.persian(len(documents))} سند پیدا می‌کند و جایش را در متن نشان می‌دهد."
if kinds:
    summary += " موضوع سندها: " + "، ".join(kinds) + "."
st.html(view.header("دستیار دانش دانشکده", summary if documents else "هنوز سندی ندارد."))
if local_environment().get("FACULTY_DEMO_DATA") == "1":
    st.info("سندهای این نسخه ساختگی‌اند.")
qa, admin, evaluation = st.tabs(["پرسش", "سندها", "ارزیابی"])

with qa:
    empty_notice = st.empty()  # A fixed slot keeps the form's position stable once documents arrive.
    if not documents:
        empty_notice.warning("پایگاه دانش خالی است. اول از بخش «سندها» یک سند اضافه کنید.")
    try:
        generator = llm_from_env(kb.settings)
    except ValueError as exc:
        st.error(str(exc))
        generator = None
    labels = dict(METHODS)
    try:
        if load_embedding_settings():
            labels["hybrid"] = "واژه و معنا با هم (بردار چندزبانه)"
    except ValueError as exc:
        st.error(str(exc))
    default = kb.settings.retrieval_method if kb.settings.retrieval_method in labels else "bm25"
    with st.container(key="ask-box"), st.form("ask"):
        field, submit = st.columns([5, 1], vertical_alignment="bottom")
        question = field.text_input("دربارهٔ درس، استاد، کلاس، امتحان یا آیین‌نامه چه می‌خواهید بدانید؟", key="question",
                                    max_chars=kb.settings.max_question_chars)
        ask = submit.form_submit_button("بپرس", type="primary", width="stretch")
        with st.expander("تنظیم جست‌وجو"):
            method = st.selectbox("سندها چطور جست‌وجو شوند؟", list(labels), index=list(labels).index(default),
                                  format_func=labels.__getitem__)
            synthesize = st.checkbox("جواب را مدل زبانی جمله‌بندی کند") if generator else False
            st.caption("مدل زبانی شاهد را از بین سندها انتخاب می‌کند." if generator
                       else "مدل زبانی وصل نیست. جواب، عین جملهٔ سند است.")
    ask = st.session_state.pop("ask_now", False) or ask
    result = None
    if ask:
        try:
            section_clarification = st.session_state.pop("section_clarification", None)
            if synthesize:
                generator = llm_from_env(kb.settings, synthesize=True)
            with st.spinner("سندها را می‌گردم…"):
                result, context = ask_with_context(kb, question, method, generator,
                                                   section_clarification=section_clarification,
                                                   context=st.session_state.get("course_context"), synthesize=synthesize)
            st.session_state.course_context = context
            if result.section_clarification is not None:
                st.session_state.section_clarification = result.section_clarification
            if result.notice:
                st.warning(result.notice)
            if result.citations:
                show_answer(result)
                numbered = len(result.citations) > 1
                for number, citation in enumerate(result.citations, start=1):
                    show_source(citation, number if numbered else None)
                question_buttons("دربارهٔ همین درس:", view.follow_ups(result), "follow")
            else:
                st.info(NOT_FOUND if result.message == Answer().message else result.message)
        except (ValueError, RuntimeError) as exc:
            st.error(str(exc))
    if result is None or not (result.citations or result.section_clarification):
        question_buttons("مثلاً بپرسید:" if result is None else "این‌ها در سندها جواب دارند:",
                         example_questions(kb.chunks()), "example")

with admin:
    password = local_environment().get("FACULTY_ADMIN_PASSWORD") or ""
    if not password.strip():
        st.info("مدیریت اسناد غیرفعال است. برای فعال‌کردن آن، FACULTY_ADMIN_PASSWORD را تنظیم کنید.")
    elif not compare_digest(
            st.text_input("رمز مدیریت", type="password").encode(), password.encode()):
        st.info("این رمز فقط برای تغییر سندهاست. برای پرسیدن لازم نیست.")
    else:
        notice = st.session_state.pop("notice", None)
        if notice:
            st.success(notice)
        for issue in st.session_state.pop("pdf_warnings", []):
            st.warning(issue)
        docs = {doc.source: doc for doc in kb.documents()}
        st.subheader("سندهای فعال")
        if docs:
            archived = kb.archived_versions()
            rows = []
            for doc in docs.values():
                details = [f"نسخهٔ {view.persian(doc.version)}", view.SOURCE_KINDS.get(doc.metadata.source_kind, ""),
                           doc.metadata.institution, doc.metadata.term]
                if doc.metadata.entry_years:
                    details.append(f"سال ورود {doc.metadata.entry_years}")
                if doc.source in archived:
                    details.append("بایگانی: نسخهٔ " + "، ".join(map(view.persian, archived[doc.source])))
                rows.append((doc.source, " · ".join(filter(None, details))))
            st.html(view.document_list(rows))
        else:
            st.caption("هنوز سندی وارد نشده است.")

        action = st.radio("چه کار می‌کنید؟", list(ACTIONS), horizontal=True,
                          format_func=lambda name: ACTIONS[name][0])
        if action != "افزودن" and not docs:
            st.info("هنوز سندی نیست. اول یک سند اضافه کنید.")
        else:
            form_revision = st.session_state.get("admin_form_revision", 0)
            with st.form(f"admin-{action}-{form_revision}"):
                if action == "افزودن":
                    source = st.text_input("نام سند", max_chars=kb.settings.max_source_chars)
                else:
                    target = st.selectbox("کدام سند؟", [(doc.source, doc.version) for doc in docs.values()],
                                          index=None, format_func=lambda pair: f"{pair[0]} · نسخهٔ {view.persian(pair[1])}")
                    confirmed = st.checkbox("مطمئنم همین سند را انتخاب کرده‌ام.")
                if action == "حذف":
                    st.warning("سند و همهٔ نسخه‌های قبلی‌اش پاک می‌شوند و برنمی‌گردند.")
                if action != "حذف":
                    upload = st.file_uploader("فایل (PDF یا متن)", type=["pdf", "txt", "md", "markdown"], max_upload_size=kb.settings.max_file_mib)
                    reviewed = st.checkbox("متن و منبع این فایل را دیده‌ام و می‌شود منتشرش کرد.")
                    st.caption("متن این فایل در جواب‌ها به همه نشان داده می‌شود.")
                    with st.expander("این سند برای چه کسانی است؟ (اختیاری)"):
                        institution = st.text_input("دانشگاه", max_chars=120)
                        term = st.text_input("نیمسال", placeholder="نیمسال اول ۱۴۰۵", max_chars=80)
                        entry_years = st.text_input("سال‌های ورود", placeholder="۱۴۰۳، ۱۴۰۴", max_chars=100)
                        source_kind = st.selectbox("نوع سند", list(SOURCE_KINDS), format_func=SOURCE_KINDS.__getitem__)
                        st.caption("این مشخصات به نسخهٔ جدید منتقل نمی‌شود. هنگام جایگزینی دوباره واردشان کنید.")
                save = st.form_submit_button(ACTIONS[action][1], type="primary")
            if save:
                warnings = []
                try:
                    version = None
                    if action != "افزودن":
                        if target is None or not confirmed:
                            raise ValueError("سند را انتخاب کنید و تیک تأیید را بزنید.")
                        source, version = target
                    if action == "حذف":
                        kb.delete(source, version)
                        st.session_state.notice = "سند پاک شد."
                    else:
                        if upload is None:
                            raise ValueError("فایل را انتخاب نکرده‌اید.")
                        institution, term, entry_years = (value.strip() for value in (institution, term, entry_years))
                        if (term or entry_years) and not institution:
                            raise ValueError("برای ثبت نیمسال یا سال ورود، دانشگاه را وارد کنید.")
                        if not reviewed:
                            raise ValueError("متن و منبع فایل را ببینید و تیک آن را بزنید.")
                        metadata = None
                        if any((institution, term, entry_years, source_kind)):
                            metadata = SourceMetadata(institution=institution, term=term, entry_years=entry_years,
                                                      source_kind=source_kind, source_status="operator_supplied")
                        saved = kb.put(source, upload.name, upload.getvalue(), replace_version=version, warnings=warnings,
                                       metadata=metadata)
                        st.session_state.pdf_warnings = warnings
                        st.session_state.notice = f"ذخیره شد. نسخهٔ {view.persian(saved.version)} از همین حالا در جواب‌ها استفاده می‌شود."
                    st.session_state.admin_form_revision = form_revision + 1
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
                    for issue in warnings:
                        st.warning(issue)

with evaluation:
    st.subheader("خودتان امتحان کنید")
    cases = trial_cases()
    if {evidence["doc_key"] for case in cases for evidence in case["gold_evidence"]} - {doc.source for doc in documents}:
        st.info("این پرسش‌ها دربارهٔ سندهای دانشگاه تهران‌اند و آن سندها الان در پایگاه نیستند. دستور بارگذاری در README هست.")
    else:
        trial(cases)

    st.subheader("نتیجهٔ آزمون ثبت‌شده")
    heldout_runs = {
        "مجموعهٔ دوم · اجرای اول، کور": "heldout2-first-run.json",
        "مجموعهٔ اول · اجرای اول، کور": "heldout-first-run.json",
        "مجموعهٔ دوم · پس از اصلاح، غیرکور": "heldout2-after-fixes.json",
        "مجموعهٔ اول · پس از اصلاح، غیرکور": "heldout-after-fixes.json",
    }
    chosen = st.selectbox("کدام آزمون؟", list(heldout_runs))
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
        st.caption("پرسش‌ها و جواب‌های مرجع را هوش مصنوعی نوشته است، بدون دیدن کد. هنوز کسی آن‌ها را بازبینی نکرده است.")
        best = {system: max((data[system]["summary"] for data in heldout.values()), key=lambda item: item["passed"])
                for system in system_labels}
        full, plain = best["full"], best["plain_rag"]
        right, wrong = full["correct_abstentions"].split("/")
        st.markdown(view.persian(
            f'سامانه به **{full["passed"]} پرسش از {full["questions"]}** درست و با منبع درست جواب داد. جست‌وجوی ساده روی همان سندها '
            f'به {plain["passed"]} پرسش رسید. {wrong} پرسش در سندها جواب نداشت و سامانه در {right} مورد همین را گفت.'))
        with st.expander("جدول کامل"):
            st.table(comparison)
        failed_method = st.selectbox("خطاهای کدام روش جست‌وجو؟", list(heldout), key="heldout_method")
        failures = [case for case in heldout[failed_method]["full"]["cases"] if not case["passed"]]
        st.caption(f"{view.persian(len(failures))} پرسشی که جواب درست نگرفت")
        for case in failures:
            with st.expander(f'{case["id"]} · {case["question"]}'):
                st.caption(f'جواب مرجع · {case["gold_answer"] or "در سندها نیست"}')
                st.text(case["answer"])

    st.subheader("پرسش‌های زمان ساخت")
    st.caption("هنگام ساخت سامانه این پرسش‌ها را دیده بودیم، پس نتیجه‌شان خوش‌بینانه است.")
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
