"""Development contrast pairs. Each case uses a separate synthetic corpus."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from faculty_assistant.answering import answer
from faculty_assistant.storage import KnowledgeBase, SourceMetadata

PAIRS = [
    ("ثبت نام کارگاه کدنویسی", "هزینه ثبت نام کارگاه کدنویسی ۸۰۰۰۰ تومان است.", "هزینه", "حداقل معدل", "۸۰۰۰۰ تومان"),
    ("دوره زبان تابستانی", "هزینه دوره زبان تابستانی ۹۰۰۰۰ تومان است.", "هزینه", "حداقل معدل", "۹۰۰۰۰ تومان"),
    ("طرح کارآموزی", "حداقل معدل طرح کارآموزی ۱۳ است.", "حداقل معدل", "هزینه", "۱۳"),
    ("مسابقه پژوهشی", "حداقل معدل مسابقه پژوهشی ۱۵ است.", "حداقل معدل", "شهریه", "۱۵"),
    ("انتقال دانشجو", "هزینه انتقال دانشجو ۵۰۰۰۰ ریال است.", "هزینه", "حداقل معدل", "۵۰۰۰۰ ریال"),
    ("گواهی آزمایشگاه", "هزینه گواهی آزمایشگاه ۳۰۰۰۰ تومان است.", "هزینه", "حداقل معدل", "۳۰۰۰۰ تومان"),
    ("وام کتاب", "حداقل معدل دریافت وام کتاب ۱۲ است.", "حداقل معدل", "شهریه", "۱۲"),
    ("بورسیه سفر", "حداقل معدل بورسیه سفر ۱۷ است.", "حداقل معدل", "هزینه", "۱۷"),
    ("عضویت انجمن علمی", "حق ثبت عضویت انجمن علمی بدون هزینه است.", "هزینه", "حداقل معدل", "بدون هزینه"),
    ("کارورزی صنعتی", "حداقل معدل طرح کارورزی صنعتی ۱۶ است.", "حداقل معدل", "مبلغ", "۱۶"),
]
PARAPHRASES = [
    ("اگه بخوام میهمان بشم موافقت کی لازمه؟", "موافقت"),
    ("چند بار غیبت کنم حذف میشم؟", "سه شانزدهم"),
    ("سقف ارشد چند ترمه؟", "پنج نیمسال"),
    ("کتابخونه چه روزی بسته است؟", "پنجشنبه"),
]


def measure(kb, question, expected):
    result = answer(kb, question, "bm25")
    passed = expected in result.text if expected is not None else result.action == "abstain"
    return {"question": question, "expected": expected, "action": result.action, "answer": result.text, "passed": passed}


def main():
    report = {"scope": "synthetic_development", "pairs": [], "paraphrases": []}
    with TemporaryDirectory() as work:
        for i, (topic, body, positive, negative, fact) in enumerate(PAIRS):
            kb = KnowledgeBase(Path(work) / f"{i}.sqlite3")
            kb.put("نمونه", "rule.txt", body.encode(), metadata=SourceMetadata(source_kind="regulation"))
            report["pairs"].append({"supported": measure(kb, f"{positive} {topic} چقدر است؟", fact),
                                    "unsupported": measure(kb, f"{negative} {topic} چقدر است؟", None)})
        kb = KnowledgeBase(Path(work) / "paraphrases.sqlite3")
        body = ("دانشجو برای مهمانی به موافقت معاون آموزشی نیاز دارد.\n\n"
                "غیبت بیش از سه شانزدهم ساعات درس باعث حذف درس است.\n\n"
                "حداکثر مدت تحصیل کارشناسی ارشد پنج نیمسال است.\n\n"
                "کتابخانه پنجشنبه ها تعطیل است.")
        kb.put("نمونه", "rule.txt", body.encode(), metadata=SourceMetadata(source_kind="regulation"))
        report["paraphrases"] = [measure(kb, question, expected) for question, expected in PARAPHRASES]
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
