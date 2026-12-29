"""Suggest questions the active documents can answer."""
import re

from faculty_assistant.schedule import structured_rows
from faculty_assistant.scope import normalize
from faculty_assistant.storage import Chunk

TEACHER = re.compile(r"مدرس درس ([^،.\n]{3,40})،")


def example_questions(chunks: list[Chunk], limit: int = 3) -> list[str]:
    found = []
    titles = {}
    for chunk in chunks:
        titles.update((match[1], None) for match, _ in structured_rows(chunk)
                      if match[1] != "عنوان نامشخص" and len(match[1]) < 35 and "(" not in match[1])
        if len(titles) >= 2:
            break
    names = list(titles)
    if names:
        found.extend(["چه درس‌هایی این ترم ارائه می‌شوند؟", f"استاد درس {names[0]} کیست؟"])
    if len(names) > 1:
        found.append(f"کلاس {names[1]} چه ساعتی و کجاست؟")
    if not found:
        found.extend(f"مدرس {match[1].strip()} کیست؟" for chunk in chunks if (match := TEACHER.search(chunk.text)))
    if any(chunk.metadata.source_kind in {"", "regulation"} and "حذف اضطراری" in normalize(chunk.text) for chunk in chunks):
        found.insert(1, "مهلت حذف اضطراری چه زمانی است؟")
    return found[:limit]
