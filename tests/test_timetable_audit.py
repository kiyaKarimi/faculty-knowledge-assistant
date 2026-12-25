from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1] / "data/tehran-expanded/pilot"


def row(page, code, group="01"):
    document = (ROOT / f"ut-4051-stage-p{page:02}.md").read_text(encoding="utf-8")
    (line,) = [line for line in document.splitlines() if f"کد درس {code} و گروه {group}؛" in line]
    return line


def field(line, label):
    return next((part.removeprefix(label).strip() for part in line.removesuffix(".").split("؛ ")
                 if part.startswith(label)), "")


@pytest.mark.parametrize("page,code,group,name", [
    (1, "8111020", "01", "دکتر وحدت"),
    (1, "8111025", "01", "دکتر مهدوی"),
    (4, "8101001", "01", "دکتر مشیری"),
    (4, "8101272", "02", "دکتر سرافراز"),
    (6, "8101946", "01", "دکتر علیزاده"),
    (6, "8111092", "01", "دکتر دوستی"),
    (6, "1111031", "01", ""),
    (7, "8101950", "01", "دکتر تقی یاره"),
    (7, "8101947", "01", "دکتر ابوالقاسمی"),
    (8, "8111058", "01", "دکتر ستاره دان"),
    (8, "8111043", "01", "دکتر ظروفی"),
    (10, "8101511", "01", "دکتر یزدانی"),
])
def test_audited_instructors(page, code, group, name):
    assert field(row(page, code, group), "مدرس ") == name


@pytest.mark.parametrize("page,code,expected", [
    (5, "8111003", "30"),
    (6, "8101511", "18"), (7, "8101511", "18"), (10, "8101511", "18"),
    (6, "8111098", "10"), (10, "8111098", "10"),
])
def test_audited_capacity(page, code, expected):
    note = field(row(page, code), "یادداشت ستون پیش‌نیاز و هم‌نیاز ")
    assert re.search(r"\b" + expected + r" نفر\b", note)


@pytest.mark.parametrize("page,code,label,value", [
    (2, "8101084", "امتحان طبق جدول ", "05/10/26 عصر"),
    (6, "8111092", "امتحان طبق جدول ", "05/10/29 صبح"),
    (2, "8111012", "کلاس ", "211"),
    (2, "8111048", "کلاس ", "220"),
    (2, "8101863", "کلاس ", "ساختمان فشارقوی"),
    (2, "8101108", "کلاس ", "ساختمان فشارقوی"),
])
def test_audited_exam_and_room(page, code, label, value):
    assert field(row(page, code), label) == value


@pytest.mark.parametrize("page", (4, 5))
def test_audited_instructor_shares(page):
    assert re.findall(r"\d+%", field(row(page, "8101640"), "مدرس ")) == ["50%", "50%"]


def test_previously_empty_titles_are_restored():
    previously_empty = [(1, "8101852"), (1, "8111024"), (1, "8111025"), (3, "8101637"),
                        (4, "8101272"), (5, "8101344"), (5, "8101640"), (8, "8111058"), (10, "8101931")]
    for page, code in previously_empty:
        line = row(page, code, "02" if code == "8101272" else "01")
        title = line.split(" با کد درس ")[0].removeprefix("درس ")
        assert title and title != "عنوان نامشخص"


def test_original_row_keys_and_unknown_source_time():
    keys = [(page, code, group) for page in range(1, 11)
            for code, group in re.findall(r"کد درس (\d+) و گروه (\d+)",
                                          (ROOT / f"ut-4051-stage-p{page:02}.md").read_text(encoding="utf-8"))]
    assert len(keys) == len(set(keys)) == 139
    assert len({key[1:] for key in keys}) == 99
    assert not field(row(8, "8111021", "02"), "زمان ")


def test_curriculum_spans_both_pages_and_keeps_scope():
    p11 = (ROOT / "ut-ca-curriculum-p11.md").read_text(encoding="utf-8")
    p12 = (ROOT / "ut-ca-curriculum-p12.md").read_text(encoding="utf-8")
    assert "درستی‌سنجی مدارهای دیجیتال" in p11 and "صفحهٔ ۱۲" in p11
    assert "حداقل سه درس و حداکثر هفت درس" in p12
    assert all("خط تیره" in page for page in (p11, p12))


def test_wrapped_rtl_title_closes_its_parenthetical():
    title = row(1, "8101646").split(" با کد درس ")[0]
    assert title.endswith("الکترونیک 1)")
    assert title.count("(") == title.count(")") == 1


def test_note_label_follows_printed_heading_on_each_page():
    control = row(4, "8101501")
    robotics = row(5, "8101501")
    assert field(control, "توضیحات ").startswith("دانشجویان کارشناسی")
    assert not field(control, "یادداشت ستون پیش‌نیاز و هم‌نیاز ")
    assert field(robotics, "یادداشت ستون پیش‌نیاز و هم‌نیاز ").startswith("دانشجویان کارشناسی")
