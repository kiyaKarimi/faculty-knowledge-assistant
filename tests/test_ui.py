from pathlib import Path

from streamlit.testing.v1 import AppTest

from faculty_assistant.demo import seed
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.storage import KnowledgeBase


def shown(app, *parts):
    """Custom HTML blocks of the given kinds: "answer" and "source"."""
    starts = tuple(f'<div class="fa-{part}' for part in parts)
    return "".join(item.proto.body for item in app.get("html") if item.proto.body.startswith(starts))


def test_streamlit_question_and_sources(tmp_path, monkeypatch):
    db = tmp_path / "test.sqlite3"
    seed(KnowledgeBase(db))
    monkeypatch.setenv("FACULTY_DB", str(db))
    monkeypatch.delenv("FACULTY_LLM_URL", raising=False)
    monkeypatch.delenv("FACULTY_LLM_MODEL", raising=False)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "ui/streamlit_app.py")).run()
    assert not app.exception
    app.text_input[0].set_value("مهلت حذف اضطراری چه زمانی است؟")
    app.button[0].click().run()
    assert not app.exception
    assert "هفته دوازدهم" in shown(app, "answer", "source")
    assert "آیین‌نامه" in shown(app, "source")
    evidence = next(item.proto.body for item in app.get("html") if "<mark>" in item.proto.body)
    assert "هفته دوازدهم" in evidence.partition("<mark>")[2].partition("</mark>")[0]


def test_streamlit_displays_document_markup_as_text_in_highlight(tmp_path, monkeypatch):
    db = tmp_path / "source.sqlite3"
    kb = KnowledgeBase(db)
    kb.put("نمونه", "source.txt",
           "مدرس درس هندسه دکتر آزمایشی است <b>. عبارت آزاد و بی‌ربط برای نمایش داده نشدن.".encode())
    monkeypatch.setenv("FACULTY_DB", str(db))
    for name in ("LLM_BASE_URL", "LLM_MODEL", "FACULTY_LLM_URL", "FACULTY_LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "ui/streamlit_app.py")).run()
    app.text_input[0].set_value("مدرس درس هندسه کیست؟")
    app.button[0].click().run()
    assert not app.exception
    evidence = next(item.proto.body for item in app.get("html") if "<mark>" in item.proto.body)
    assert "&lt;b&gt;" in evidence
    assert "<b>" not in evidence
    assert "عبارت آزاد و بی‌ربط" not in evidence


def test_streamlit_source_scope_applies_to_the_uploaded_version(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    db = tmp_path / "scoped.sqlite3"
    monkeypatch.setenv("FACULTY_DB", str(db))
    monkeypatch.setenv("FACULTY_ADMIN_PASSWORD", "test-password")
    for name in ("LLM_BASE_URL", "LLM_MODEL", "FACULTY_LLM_URL", "FACULTY_LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    app = AppTest.from_file(str(root / "ui/streamlit_app.py")).run()

    def field(elements, label):
        return next(element for element in elements if element.label == label)

    app.radio(key="fa_route").set_value("سندها").run()
    assert not app.file_uploader
    field(app.text_input, "رمز مدیریت").set_value("wrong-password").run()
    assert not app.file_uploader
    field(app.text_input, "رمز مدیریت").set_value("test-password").run()
    review_label = "متن و منبع این فایل را دیده‌ام و می‌شود منتشرش کرد."
    field(app.text_input, "نام سند").set_value("آیین‌نامهٔ ساختگی")
    field(app.text_input, "نیمسال").set_value("نیمسال اول ۱۴۰۵")
    field(app.text_input, "سال‌های ورود").set_value("۱۴۰۳")
    field(app.selectbox, "نوع سند").select("regulation")
    app.file_uploader[0].upload("first.txt", "مهلت اعتراض نمره تا ۲۵ خرداد است.".encode(), "text/plain")
    field(app.button, "سند را اضافه کن").click().run()
    assert any("دانشگاه را وارد کنید" in item.value for item in app.error)
    assert not KnowledgeBase(db).documents()
    field(app.text_input, "دانشگاه").set_value("دانشگاه تهران")
    field(app.button, "سند را اضافه کن").click().run()
    assert any("متن و منبع فایل" in item.value for item in app.error)
    assert not KnowledgeBase(db).documents()
    field(app.checkbox, review_label).set_value(True)
    field(app.button, "سند را اضافه کن").click().run()
    assert any("نسخهٔ ۱" in item.value for item in app.success)
    doc, = KnowledgeBase(db).documents()
    assert doc.metadata.source_kind == "regulation" and doc.metadata.entry_years == "۱۴۰۳"

    def ask(year):
        app.radio(key="fa_route").set_value("پرسش").run()
        field(app.text_input, "دربارهٔ درس، استاد، کلاس، امتحان یا آیین‌نامه چه می‌خواهید بدانید؟").set_value(
            f"مهلت اعتراض نمره دانشگاه تهران در نیمسال اول ۱۴۰۵ برای ورودی {year} چیست؟"
        )
        field(app.button, "بپرس").click().run()
        assert not app.exception and not app.error

    ask("۱۴۰۳")
    assert "۲۵ خرداد" in shown(app, "answer", "source")
    assert any("سال ورود ۱۴۰۳" in item.value for item in app.caption)
    ask("۱۴۰۴")
    assert any("شواهد کافی برای سال ورود" in item.value for item in app.info)

    app.radio(key="fa_route").set_value("سندها").run()
    field(app.radio, "چه کار می‌کنید؟").set_value("جایگزینی").run()
    field(app.selectbox, "کدام سند؟").select((doc.source, 1))
    app.file_uploader[0].upload("second.txt", "مهلت اعتراض نمره تا ۳۰ تیر است.".encode(), "text/plain")
    field(app.checkbox, "مطمئنم همین سند را انتخاب کرده‌ام.").set_value(True)
    field(app.button, "نسخهٔ جدید را بگذار").click().run()
    assert KnowledgeBase(db).documents()[0].version == 1
    field(app.checkbox, review_label).set_value(True)
    field(app.button, "نسخهٔ جدید را بگذار").click().run()
    assert any("نسخهٔ ۲" in item.value for item in app.success)
    replacement, = KnowledgeBase(db).documents()
    assert not replacement.metadata.entry_years and not replacement.metadata.term
    ask("۱۴۰۳")
    assert any("شواهد کافی برای سال ورود" in item.value for item in app.info)


def test_streamlit_without_password_keeps_questions_available_and_disables_document_writes(tmp_path, monkeypatch):
    db = tmp_path / "read-only.sqlite3"
    seed(KnowledgeBase(db))
    monkeypatch.setenv("FACULTY_DB", str(db))
    monkeypatch.setenv("FACULTY_ADMIN_PASSWORD", "")
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "ui/streamlit_app.py")).run()
    app.radio(key="fa_route").set_value("سندها").run()
    assert not app.file_uploader
    assert any("مدیریت اسناد غیرفعال است" in item.value for item in app.info)
    app.radio(key="fa_route").set_value("پرسش").run()
    app.text_input[0].set_value("مهلت حذف اضطراری چه زمانی است؟")
    app.button[0].click().run()
    assert "هفته دوازدهم" in shown(app, "answer", "source")


def test_streamlit_accepts_short_reply_to_group_clarification(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    db = tmp_path / "groups.sqlite3"
    seed_pilot(KnowledgeBase(db), root / "data/tehran-expanded/manifest.csv")
    monkeypatch.setenv("FACULTY_DB", str(db))
    for name in ("LLM_BASE_URL", "LLM_MODEL", "FACULTY_LLM_URL", "FACULTY_LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    app = AppTest.from_file(str(root / "ui/streamlit_app.py"), default_timeout=20).run()
    app.text_input[0].set_value("استاد فرآیندهای اتفاقی کیست؟")
    app.button[0].click().run()
    assert any("شمارهٔ گروه را بفرستید" in element.value for element in app.info)
    app.text_input[0].set_value("گروه ۲")
    app.button[0].click().run()
    assert not app.exception and not app.error
    assert "دکتر سرافراز" in shown(app, "answer", "source")
    assert "صفحهٔ ۴" in shown(app, "source")
    evidence = next(item.proto.body for item in app.get("html") if "<mark>" in item.proto.body)
    assert "دکتر سرافراز" in evidence.partition("<mark>")[2].partition("</mark>")[0]
    assert "section_clarification" not in app.session_state


def test_streamlit_followup_keeps_the_cited_offering(tmp_path, monkeypatch):
    from faculty_assistant.storage import SourceMetadata

    db = tmp_path / "context.sqlite3"
    kb = KnowledgeBase(db)
    for term, group, room in (("اول", "01", "101"), ("اول", "02", "102"), ("دوم", "02", "202")):
        kb.put(term + group, "schedule.txt", (
            f"درس بینایی ماشین با کد درس 8109001 و گروه {group}؛ کلاس {room}؛ مدرس دکتر آزما."
        ).encode(), metadata=SourceMetadata(
            institution="دانشگاه تهران", term=f"نیمسال {term} ۱۴۰۵", source_kind="schedule",
        ))
    monkeypatch.setenv("FACULTY_DB", str(db))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "ui/streamlit_app.py")).run()

    def ask(query):
        app.text_input[0].set_value(query)
        app.button[0].click().run()
        assert not app.exception

    ask("استاد درس بینایی ماشین گروه ۲ نیمسال دوم ۱۴۰۵ کیه؟")
    assert "دکتر آزما" in shown(app, "answer", "source")
    ask("کلاسش کجاست؟")
    assert "کلاس 202" in shown(app, "answer", "source")
    ask("قیمت دلار چنده؟")
    ask("کلاسش کجاست؟")
    assert not shown(app, "answer", "source")


def test_streamlit_warns_about_an_empty_base_and_shows_heldout_results(tmp_path, monkeypatch):
    monkeypatch.setenv("FACULTY_DB", str(tmp_path / "empty.sqlite3"))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "ui/streamlit_app.py")).run()
    assert not app.exception
    assert any("خالی است" in warning.value for warning in app.warning)
    app.radio(key="fa_route").set_value("ارزیابی").run()
    run = next(box for box in app.selectbox if box.label == "کدام آزمون؟")
    for option in run.options:
        run.set_value(option).run()
        assert not app.exception
        assert "سامانهٔ کامل" in app.table[0].value.to_string()


def test_example_question_button_asks_a_question_the_documents_answer(tmp_path, monkeypatch):
    db = tmp_path / "examples.sqlite3"
    seed(KnowledgeBase(db))
    monkeypatch.setenv("FACULTY_DB", str(db))
    for name in ("LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    path = str(Path(__file__).resolve().parents[1] / "ui/streamlit_app.py")
    count = sum((button.key or "").startswith("example-") for button in AppTest.from_file(path).run().button)
    assert count
    for number in range(count):
        app = AppTest.from_file(path).run()
        label = app.button(key=f"example-{number}").label
        app.button(key=f"example-{number}").click().run()
        assert not app.exception
        assert app.text_input[0].value == label
        assert shown(app, "answer", "source") and "<mark>" in shown(app, "source")


def test_theme_text_colours_meet_contrast():
    from presentation.theme import TOKENS

    def luminance(value):
        parts = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    pairs = [("ink", "paper"), ("muted", "paper"), ("on-mark", "mark")]
    for tokens in TOKENS.values():
        for text, ground in pairs:
            low, high = sorted((luminance(tokens[text]), luminance(tokens[ground])))
            assert (high + 0.05) / (low + 0.05) >= 4.5, (text, ground)


def test_answer_leads_with_the_fact_and_marks_it_in_the_source(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    db = tmp_path / "tehran.sqlite3"
    for name in ("manifest.csv", "manifest-supplement.csv", "manifest-policy.csv"):
        seed_pilot(KnowledgeBase(db), root / "data/tehran-expanded" / name)
    monkeypatch.setenv("FACULTY_DB", str(db))
    for name in ("LLM_BASE_URL", "LLM_MODEL"):
        monkeypatch.delenv(name, raising=False)
    app = AppTest.from_file(str(root / "ui/streamlit_app.py"), default_timeout=30).run()
    app.text_input[0].set_value("استاد درس مکانیک کوانتومی کیست؟")
    app.button[0].click().run()
    assert '<p class="fa-fact">مدرس دکتر عبدالاحد</p>' in shown(app, "answer")
    assert "<mark>مدرس دکتر عبدالاحد</mark>" in shown(app, "source")
    follow = next(button for button in app.button if button.label == "کلاسش کجاست؟")
    follow.click().run()
    assert "کلاس 208" in shown(app, "answer", "source")

    app.radio(key="fa_route").set_value("ارزیابی").run()
    app.button(key="trial-run").click().run()
    assert not app.exception
    app.button(key="trial-no").click().run()
    app.button(key="trial-skip").click().run()
    assert any("تا اینجا ۱ پرسش" in item.value and "۰ جواب درست" in item.value for item in app.markdown)
