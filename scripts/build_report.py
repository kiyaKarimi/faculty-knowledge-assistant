from __future__ import annotations

import argparse
import html
import re
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "ui" / "static"
PAGE_WIDTH = 595.28
PAGE_HEIGHT = 841.89
CONTENT_RECT = pymupdf.Rect(47, 55, 548, 800)

CSS = """
@font-face {
  font-family: Vaz;
  src: url(Vazirmatn-Regular.ttf);
  font-weight: normal;
}
@font-face {
  font-family: Vaz;
  src: url(Vazirmatn-Bold.ttf);
  font-weight: bold;
}
body {
  font-family: Vaz;
  font-size: 9.9pt;
  line-height: 1.5;
  color: #20312d;
  direction: rtl;
  text-align: right;
}
h1 {
  font-family: Vaz;
  font-size: 22pt;
  color: #183f35;
  margin: 0 0 7pt 0;
  padding: 0 0 7pt 0;
  border-bottom: 2.2pt solid #2e6653;
  line-height: 1.35;
}
h2 {
  font-family: Vaz;
  font-size: 13.2pt;
  color: #2e6653;
  margin: 11pt 0 4pt 0;
  padding: 0 0 2pt 0;
  border-bottom: 0.8pt solid #c7d6d0;
  line-height: 1.4;
}
h3 {
  font-family: Vaz;
  font-size: 11.6pt;
  color: #183f35;
  margin: 10pt 0 4pt 0;
}
p {
  margin: 0 0 4.8pt 0;
  text-align: right;
}
strong {
  font-family: Vaz;
  font-weight: bold;
  color: #183f35;
}
a {
  color: #2e6653;
  text-decoration: underline;
}
code {
  font-family: monospace;
  font-size: 8.6pt;
  background-color: #edf3f0;
  color: #183f35;
}
pre {
  direction: ltr;
  text-align: left;
  font-family: monospace;
  font-size: 8.5pt;
  background-color: #f1f5f3;
  border: 0.6pt solid #c7d6d0;
  padding: 5pt;
  margin: 5pt 0 8pt 0;
  white-space: pre-wrap;
  line-height: 1.35;
}
table {
  width: 100%;
  border-collapse: collapse;
  direction: rtl;
  margin: 4pt 0 7pt 0;
  font-size: 8.6pt;
  line-height: 1.35;
}
th {
  background-color: #e8f0ec;
  color: #183f35;
  font-weight: bold;
  border: 0.6pt solid #bfd0c9;
  padding: 3.5pt;
  text-align: center;
  vertical-align: middle;
}
td {
  border: 0.6pt solid #d2dfda;
  padding: 3.2pt;
  text-align: right;
  vertical-align: top;
}
td.ltr {
  direction: ltr;
  text-align: center;
  unicode-bidi: embed;
}
ul, ol {
  margin: 3pt 0 7pt 0;
  padding-right: 17pt;
  padding-left: 0;
}
li {
  margin: 0 0 2.5pt 0;
  text-align: right;
}
.listitem {
  margin: 0 0 2.6pt 0;
  text-align: right;
}
.marker {
  color: #2e6653;
  font-weight: bold;
}
"""

HEADER_CSS = """
@font-face { font-family: Vaz; src: url(Vazirmatn-Regular.ttf); }
@font-face { font-family: Vaz; src: url(Vazirmatn-Bold.ttf); font-weight: bold; }
* { font-family: Vaz; direction: rtl; }
body { margin: 0; padding: 0; color: #53655f; font-size: 8.7pt; }
.right { text-align: right; }
.left { text-align: left; }
.bold { font-family: Vaz; font-weight: bold; color: #2e6653; }
"""


def inline_markdown(text: str) -> str:
    escaped = html.escape(text, quote=False)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda match: f'<a href="{html.escape(match.group(2), quote=True)}">{match.group(1)}</a>',
        escaped,
    )
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escaped)
    return escaped


def direction_class(cell: str) -> str:
    if all(ord(ch) < 128 or ch.isspace() for ch in cell):
        return ' class="ltr"'
    return ""


def table_html(lines: list[str]) -> str:
    rows = []
    for line in lines:
        stripped = line.strip().strip("|")
        rows.append([cell.strip() for cell in stripped.split("|")])
    if len(rows) < 2:
        return "<p>" + inline_markdown(" ".join(lines)) + "</p>"
    header = rows[0]
    body = [row for row in rows[2:]]
    parts = ["<table><thead><tr>"]
    for cell in header:
        parts.append(f"<th>{inline_markdown(cell)}</th>")
    parts.append("</tr></thead><tbody>")
    for row in body:
        parts.append("<tr>")
        for index, cell in enumerate(row):
            header_cell = header[index] if index < len(header) else ""
            cell_class = direction_class(cell)
            parts.append(f"<td{cell_class}>{inline_markdown(cell)}</td>")
        parts.append("</tr>")
    parts.append("</tbody></table>")
    return "".join(parts)


def markdown_to_html(markdown_text: str) -> str:
    lines = markdown_text.replace("\r\n", "\n").split("\n")
    blocks: list[str] = []
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            index += 1
            continue
        if stripped.startswith("```"):
            code_lines = []
            index += 1
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(html.escape(lines[index]))
                index += 1
            index += 1
            blocks.append("<pre>" + "\n".join(code_lines) + "</pre>")
            continue
        if stripped.startswith("|") and stripped.endswith("|"):
            table_lines = []
            while index < len(lines) and lines[index].strip().startswith("|") and lines[index].strip().endswith("|"):
                table_lines.append(lines[index])
                index += 1
            blocks.append(table_html(table_lines))
            continue
        heading = re.match(r"^(#{1,3})\s+(.*)$", stripped)
        if heading:
            level = len(heading.group(1))
            blocks.append(f"<h{level}>{inline_markdown(heading.group(2))}</h{level}>")
            index += 1
            continue
        list_match = re.match(r"^\s*(?:([-*])|(\d+[.)])|([۰-۹]+[.)]))\s+(.*)$", line)
        if list_match:
            ordered = bool(list_match.group(2) or list_match.group(3))
            if ordered:
                items = []
                while index < len(lines):
                    item_match = re.match(r"^\s*(?:([-*])|(\d+[.)])|([۰-۹]+[.)]))\s+(.*)$", lines[index])
                    if not item_match or not (item_match.group(2) or item_match.group(3)):
                        break
                    marker = html.escape((item_match.group(2) or item_match.group(3)))
                    items.append(
                        f'<p class="listitem"><span class="marker">{marker}</span>&nbsp;{inline_markdown(item_match.group(4))}</p>'
                    )
                    index += 1
                blocks.append("".join(items))
                continue
            items = []
            while index < len(lines):
                item_match = re.match(r"^\s*([-*])\s+(.*)$", lines[index])
                if not item_match:
                    break
                items.append(f"<li>{inline_markdown(item_match.group(2))}</li>")
                index += 1
            blocks.append("<ul>" + "".join(items) + "</ul>")
            continue
        paragraph = [stripped]
        index += 1
        while index < len(lines):
            candidate = lines[index]
            candidate_stripped = candidate.strip()
            if not candidate_stripped:
                break
            if candidate_stripped.startswith(("#", "```", "|")):
                break
            if re.match(r"^\s*(?:([-*])|(\d+[.)])|([۰-۹]+[.)]))\s+", candidate):
                break
            paragraph.append(candidate_stripped)
            index += 1
        blocks.append("<p>" + "<br/>".join(inline_markdown(part) for part in paragraph) + "</p>")
    return "<html><body>" + "\n".join(blocks) + "</body></html>"


def add_running_header(document: pymupdf.Document, archive: pymupdf.Archive) -> None:
    total = len(document)
    for number, page in enumerate(document, start=1):
        page.draw_line(
            pymupdf.Point(47, 41),
            pymupdf.Point(548, 41),
            color=(0.8039, 0.8510, 0.8275),
            width=0.65,
        )
        page.insert_htmlbox(
            pymupdf.Rect(215, 11, 548, 35),
            f'<div class="right"><span class="bold">دستیار دانش دانشکده</span> | گزارش پروژهٔ یادگیری عمیق</div>',
            css=HEADER_CSS,
            archive=archive,
        )
        page.insert_htmlbox(
            pymupdf.Rect(47, 11, 215, 35),
            f'<div class="left">پروژهٔ ۰۲ | صفحهٔ {to_persian_digits(number)} از {to_persian_digits(total)}</div>',
            css=HEADER_CSS,
            archive=archive,
        )


def to_persian_digits(value: int) -> str:
    return str(value).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def build(input_path: Path, output_path: Path, fonts: Path) -> int:
    markdown_text = input_path.read_text(encoding="utf-8")
    html_text = markdown_to_html(markdown_text)
    archive = pymupdf.Archive(str(fonts))
    story = pymupdf.Story(html=html_text, user_css=CSS, archive=archive)
    page_rect = pymupdf.Rect(0, 0, PAGE_WIDTH, PAGE_HEIGHT)
    temporary = output_path.with_suffix(output_path.suffix + ".tmp")
    writer = pymupdf.DocumentWriter(str(temporary))

    def rectangle(number: int, filled: pymupdf.Rect):
        return page_rect, CONTENT_RECT, pymupdf.Matrix(1, 1)

    story.write(writer, rectangle)
    writer.close()
    del writer
    document = pymupdf.open(str(temporary))
    add_running_header(document, archive)
    document.set_metadata(
        {
            "title": "گزارش نهایی پروژهٔ ۰۲: دستیار دانش دانشکده",
            "author": "Faculty Knowledge Assistant",
            "subject": "گزارش درس یادگیری عمیق؛ RAG و Document AI",
            "keywords": "Faculty Knowledge Assistant; BM25; RAG; Persian; DeepSeek; opencode",
            "creator": "Faculty Knowledge Assistant (scripts/build_report.py)",
        }
    )
    document.save(str(output_path), garbage=4, deflate=True)
    pages = len(document)
    document.close()
    del document
    try:
        temporary.unlink(missing_ok=True)
    except PermissionError:
        pass
    return pages


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the Persian report PDF from REPORT_FA.md")
    parser.add_argument("--input", type=Path, default=ROOT / "REPORT_FA.md")
    parser.add_argument("--output", type=Path, default=ROOT / "Faculty_Knowledge_Assistant_Report.pdf")
    parser.add_argument("--fonts", type=Path, default=FONTS)
    arguments = parser.parse_args()
    pages = build(arguments.input.resolve(), arguments.output.resolve(), arguments.fonts.resolve())
    print(f"Wrote {arguments.output} ({pages} pages)")


if __name__ == "__main__":
    main()
