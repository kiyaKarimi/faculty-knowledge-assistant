import streamlit as st

from faculty_assistant.answering import answer, llm_from_env
from faculty_assistant.config import local_environment
from faculty_assistant.storage import KnowledgeBase

st.set_page_config(page_title="دستیار دانش دانشکده", page_icon="📚")
st.markdown("""
<style>
main .stMarkdown, main label, main .stAlert, main .stCaption {
    direction: rtl;
    text-align: right;
}
main h1, main h2 { direction: rtl; text-align: right; }
main input, main textarea { direction: auto; }
</style>
""", unsafe_allow_html=True)

kb = KnowledgeBase()
st.title("دستیار دانش دانشکده")
if local_environment().get("FACULTY_DEMO_DATA") == "1":
    st.info("این نمونه با اسناد ساختگی اجرا می‌شود.")
qa, admin = st.tabs(["پرسش از اسناد", "مدیریت اسناد"])

with qa:
    try:
        generator = llm_from_env(kb.settings)
    except ValueError as exc:
        st.error(str(exc))
        generator = None
    st.caption("پاسخ‌گو: مدل زبانی" if generator else "پاسخ‌گو: گزیدهٔ مستقیم از سند")
    with st.form("ask"):
        question = st.text_input("پرسش فارسی", max_chars=kb.settings.max_question_chars, placeholder="پیش‌نیاز یادگیری عمیق چیست؟")
        labels = {"bm25": "BM25 · واژه‌ها", "char3": "شباهت سه‌حرفی"}
        method = st.selectbox("روش بازیابی", list(labels), index=list(labels).index(kb.settings.retrieval_method), format_func=labels.__getitem__)
        ask = st.form_submit_button("پاسخ را پیدا کن", type="primary")
    if ask:
        try:
            with st.spinner("در حال بررسی منابع…"):
                result = answer(kb, question, method, generator)
            if result.citations:
                st.text(result.text)
                st.subheader("منابع")
                for i, citation in enumerate(result.citations, start=1):
                    chunk = citation.chunk
                    page = f" · صفحهٔ {chunk.page}" if chunk.page is not None else ""
                    with st.expander(f"[{i}] {chunk.source} · نسخهٔ {chunk.version}{page}"):
                        st.text(chunk.filename)
                        st.text(chunk.text)
            else:
                st.info(result.message)
        except (ValueError, RuntimeError) as exc:
            st.error(str(exc))

with admin:
    notice = st.session_state.pop("notice", None)
    if notice:
        st.success(notice)
    docs = {doc.source: doc for doc in kb.documents()}
    st.subheader("اسناد فعال")
    if docs:
        for doc in docs.values():
            st.text(f"{doc.source} · {doc.filename} · نسخهٔ {doc.version}")
    else:
        st.caption("هنوز سندی وارد نشده است.")

    action = st.radio("عملیات", ["افزودن", "جایگزینی", "حذف"], horizontal=True)
    if action != "افزودن" and not docs:
        st.info("برای این عملیات ابتدا یک سند اضافه کنید.")
    else:
        with st.form(f"admin-{action}"):
            source = (st.text_input("نام منبع", max_chars=kb.settings.max_source_chars) if action == "افزودن"
                      else st.selectbox("نام منبع", list(docs)))
            if action == "حذف":
                confirmed = st.checkbox("حذف سند از پایگاه دانش را تأیید می‌کنم.")
            else:
                upload = st.file_uploader("فایل سند", type=["pdf", "txt", "md", "markdown"], max_upload_size=kb.settings.max_file_mib)
            save = st.form_submit_button(action)
        if save:
            try:
                if action == "حذف":
                    if not confirmed:
                        raise ValueError("برای حذف سند، کادر تأیید را انتخاب کنید.")
                    kb.delete(source, docs[source].version)
                    st.session_state.notice = "سند حذف شد."
                else:
                    if upload is None:
                        raise ValueError("یک فایل انتخاب کنید.")
                    version = docs[source].version if action == "جایگزینی" else None
                    saved = kb.put(source, upload.name, upload.getvalue(), replace_version=version)
                    st.session_state.notice = f"سند ذخیره شد. نسخهٔ {saved.version}"
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
