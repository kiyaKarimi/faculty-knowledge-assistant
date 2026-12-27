from pathlib import Path

from streamlit.testing.v1 import AppTest

from faculty_assistant.demo import seed
from faculty_assistant.pilot import seed_pilot
from faculty_assistant.storage import KnowledgeBase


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
    assert any("هفته دوازدهم" in text.value for text in app.text)
    assert any("آیین‌نامه" in expander.label for expander in app.expander)
    evidence = next(item.proto.body for item in app.get("html") if "<mark>" in item.proto.body)
    assert "هفته دوازدهم" in evidence.partition("<mark>")[2].partition("</mark>")[0]
    assert "عبارت پشتیبان در متن نمایه‌شده" in [caption.value for caption in app.caption]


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

    assert not app.file_uploader
    field(app.text_input, "رمز مدیریت").set_value("wrong-password").run()
    assert not app.file_uploader
    field(app.text_input, "رمز مدیریت").set_value("test-password").run()
    review_label = "مأخذ و محتوای این نسخه را بررسی کرده‌ام و انتشار آن را تأیید می‌کنم."
    field(app.text_input, "نام منبع").set_value("آیین‌نامهٔ ساختگی")
    field(app.text_input, "نیمسال").set_value("نیمسال اول ۱۴۰۵")
    field(app.text_input, "سال‌های ورود").set_value("۱۴۰۳")
    field(app.selectbox, "نوع سند").select("regulation")
    app.file_uploader[0].upload("first.txt", "مهلت اعتراض نمره تا ۲۵ خرداد است.".encode(), "text/plain")
    field(app.button, "افزودن").click().run()
    assert any("دانشگاه را وارد کنید" in item.value for item in app.error)
    assert not KnowledgeBase(db).documents()
    field(app.text_input, "دانشگاه").set_value("دانشگاه تهران")
    field(app.button, "افزودن").click().run()
    assert any("مأخذ و محتوای همین نسخه" in item.value for item in app.error)
    assert not KnowledgeBase(db).documents()
    field(app.checkbox, review_label).set_value(True)
    field(app.button, "افزودن").click().run()
    assert any("نسخهٔ 1" in item.value for item in app.success)
    doc, = KnowledgeBase(db).documents()
    assert doc.metadata.source_kind == "regulation" and doc.metadata.entry_years == "۱۴۰۳"

    def ask(year):
        field(app.text_input, "پرسش فارسی").set_value(
            f"مهلت اعتراض نمره دانشگاه تهران در نیمسال اول ۱۴۰۵ برای ورودی {year} چیست؟"
        )
        field(app.button, "پاسخ را پیدا کن").click().run()
        assert not app.exception and not app.error

    ask("۱۴۰۳")
    assert any("۲۵ خرداد" in item.value for item in app.text)
    assert any("سال ورود ۱۴۰۳" in item.value for item in app.caption)
    ask("۱۴۰۴")
    assert any("شواهد کافی برای سال ورود" in item.value for item in app.info)

    field(app.radio, "عملیات").set_value("جایگزینی").run()
    field(app.selectbox, "منبع و نسخه").select((doc.source, 1))
    app.file_uploader[0].upload("second.txt", "مهلت اعتراض نمره تا ۳۰ تیر است.".encode(), "text/plain")
    field(app.checkbox, "عملیات «جایگزینی» روی نسخهٔ انتخاب‌شده را تأیید می‌کنم.").set_value(True)
    field(app.button, "جایگزینی").click().run()
    assert KnowledgeBase(db).documents()[0].version == 1
    field(app.checkbox, review_label).set_value(True)
    field(app.button, "جایگزینی").click().run()
    assert any("نسخهٔ 2" in item.value for item in app.success)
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
    assert not app.file_uploader and not app.tabs[1].radio
    assert any("مدیریت اسناد غیرفعال است" in item.value for item in app.tabs[1].info)
    app.text_input[0].set_value("مهلت حذف اضطراری چه زمانی است؟")
    app.button[0].click().run()
    assert any("هفته دوازدهم" in item.value for item in app.tabs[0].text)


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
    assert any("دکتر سرافراز" in item.value for item in app.text)
    assert any("صفحهٔ 4" in item.label for item in app.expander)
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
    assert "دکتر آزما" in app.tabs[0].text[0].value
    ask("کلاسش کجاست؟")
    assert "کلاس 202" in app.tabs[0].text[0].value
    ask("قیمت دلار چنده؟")
    ask("کلاسش کجاست؟")
    assert not app.tabs[0].text


def test_streamlit_warns_about_an_empty_base_and_shows_heldout_results(tmp_path, monkeypatch):
    monkeypatch.setenv("FACULTY_DB", str(tmp_path / "empty.sqlite3"))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "ui/streamlit_app.py")).run()
    assert not app.exception
    assert any("خالی است" in warning.value for warning in app.warning)
    run = next(box for box in app.selectbox if box.label == "اجرای ثبت‌شده")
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
        assert any("پاسخ با استناد" in item.proto.body for item in app.get("html"))


def test_theme_text_colours_meet_contrast():
    from presentation.theme import TOKENS

    def luminance(value):
        parts = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [part / 12.92 if part <= 0.04045 else ((part + 0.055) / 1.055) ** 2.4 for part in parts]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    pairs = [("ink", "surface"), ("ink", "sunken"), ("muted", "surface"), ("on-brand", "brand"), ("on-brand-muted", "brand"),
             ("on-mark", "mark"), ("good", "good-soft"), ("warn", "warn-soft"), ("bad", "bad-soft")]
    for tokens in TOKENS.values():
        for text, ground in pairs:
            low, high = sorted((luminance(tokens[text]), luminance(tokens[ground])))
            assert (high + 0.05) / (low + 0.05) >= 4.5, (text, ground)
