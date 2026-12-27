"""Design tokens, page styles and HTML components. Every colour used in custom HTML is a token here."""
from html import escape
from urllib.parse import quote

TOKENS = {
    "light": {
        "surface": "#FFFFFF", "sunken": "#EDF2F7", "ink": "#0F172A", "muted": "#475569", "line": "#CBD5E1",
        "brand": "#1E3A5F", "on-brand": "#FFFFFF", "on-brand-muted": "#CFDCEC", "accent": "#2563EB", "gold": "#A16207",
        "mark": "#FDECC0", "on-mark": "#0F172A",
        "good": "#166534", "good-soft": "#DCFCE7", "warn": "#854D0E", "warn-soft": "#FEF3C7",
        "bad": "#991B1B", "bad-soft": "#FEE2E2", "series-full": "#2563EB", "series-plain": "#A16207",
    },
    "dark": {
        "surface": "#16233A", "sunken": "#1F2F4A", "ink": "#E6ECF5", "muted": "#A9B8CE", "line": "#31435F",
        "brand": "#1B3557", "on-brand": "#FFFFFF", "on-brand-muted": "#C6D5E8", "accent": "#8FB4FF", "gold": "#E3B457",
        "mark": "#5C4712", "on-mark": "#FFF4D6",
        "good": "#86EFAC", "good-soft": "#12382A", "warn": "#FCD34D", "warn-soft": "#3D2F0E",
        "bad": "#FCA5A5", "bad-soft": "#431C22", "series-full": "#4F83F1", "series-plain": "#B07A1E",
    },
}

STYLES = """
[data-testid="stMainBlockContainer"] { direction: rtl; text-align: right; max-width: 60rem; padding-top: 4.5rem; }
[data-testid="stMain"] :is([data-testid="stHeading"], [data-testid="stHeading"] *, [data-testid="stCaptionContainer"]) { text-align: right; }
[data-testid="stMain"] :is(p, li, label, [data-testid="stText"]) { line-height: 1.9; }
[data-testid="stMain"] [data-testid="stText"] { white-space: pre-wrap; overflow-wrap: anywhere; font-family: inherit; }
[data-testid="stMain"] :is(input, textarea) { text-align: start; unicode-bidi: plaintext; }
[data-testid="stMain"] [data-testid="InputInstructions"] { display: none; }
[data-testid="stMain"] :is(button, summary, [role="tab"], [role="combobox"]) { min-height: 44px; }
[data-testid="stMain"] :is(button, summary, [role="tab"], a):focus-visible { outline: 3px solid var(--fa-accent); outline-offset: 2px; }
[data-testid="stMain"] [role="tab"] { padding-inline: 1rem; }
[data-testid="stMain"] [role="tab"] p { font-size: 1rem; font-weight: 500; }
[data-testid="stMain"] [role="tab"][aria-selected="true"] { color: var(--fa-accent); }
[data-testid="stForm"], [data-testid="stExpander"] details { background: var(--fa-surface); border-color: var(--fa-line); }
[data-testid="stForm"] { padding: 1.25rem; }
.st-key-answer { background: var(--fa-surface); border-inline-start: 4px solid var(--fa-accent) !important; }
.st-key-answer [data-testid="stText"] { font-size: 1.0625rem; }
.st-key-examples button { justify-content: flex-start; background: var(--fa-surface); }
.st-key-examples button > div { justify-content: flex-start; width: 100%; }
[data-testid="stMain"] [data-testid="stCaptionContainer"] { color: var(--fa-muted); opacity: 1; }
[data-testid="stMain"] [data-testid="stCaptionContainer"] p { color: inherit; opacity: 1; }
[data-testid="stMain"] :is([data-testid="stRadio"], [data-testid="stCheckbox"]) label { gap: .5rem; }
.fa-hero { display: flex; align-items: center; gap: 1rem; flex-wrap: wrap; padding: 1.25rem 1.5rem; border-radius: 14px;
  background: var(--fa-brand); color: var(--fa-on-brand); border-bottom: 3px solid var(--fa-gold); }
.fa-logo { flex: none; width: 44px; height: 44px; background: currentColor; mask: var(--fa-logo) center / contain no-repeat; }
.fa-hero h1 { margin: 0; padding: 0; font-size: 1.625rem; line-height: 1.5; font-weight: 700; color: inherit; }
.fa-hero p { margin: 0; line-height: 1.8; color: var(--fa-on-brand-muted); }
.fa-hero-text { flex: 1 1 18rem; min-width: 0; }
.fa-chips { display: flex; flex-wrap: wrap; gap: .5rem; }
.fa-chip { display: inline-block; padding: .125rem .75rem; border-radius: 999px; font-size: .875rem; line-height: 1.9; font-weight: 500;
  background: var(--fa-sunken); color: var(--fa-ink); overflow-wrap: anywhere; }
.fa-hero .fa-chip { background: transparent; color: inherit; border: 1px solid var(--fa-on-brand-muted); }
.fa-good { background: var(--fa-good-soft); color: var(--fa-good); }
.fa-warn { background: var(--fa-warn-soft); color: var(--fa-warn); }
.fa-bad { background: var(--fa-bad-soft); color: var(--fa-bad); }
.fa-quote { margin: 0; padding: .75rem 1rem; border-radius: 10px; background: var(--fa-sunken); color: var(--fa-ink);
  line-height: 2; white-space: pre-wrap; overflow-wrap: anywhere; }
.fa-quote mark { background: var(--fa-mark); color: var(--fa-on-mark); padding: .125rem .25rem; border-radius: 4px;
  box-decoration-break: clone; -webkit-box-decoration-break: clone; }
.fa-docs { list-style: none; margin: 0 !important; padding: 0 !important; border: 1px solid var(--fa-line); border-radius: 10px; background: var(--fa-surface);
  max-height: 26rem; overflow-y: auto; }
.fa-docs li { margin: 0 !important; padding: .75rem 1rem; display: flex; flex-wrap: wrap; gap: .375rem 1rem; align-items: center; justify-content: space-between; }
.fa-docs li + li { border-top: 1px solid var(--fa-line); }
.fa-docs strong { font-weight: 700; overflow-wrap: anywhere; }
.fa-docs small { display: block; font-size: .875rem; color: var(--fa-muted); overflow-wrap: anywhere; }
.fa-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: .75rem; }
.fa-tile { padding: 1rem 1.25rem; border: 1px solid var(--fa-line); border-radius: 10px; background: var(--fa-surface); color: var(--fa-ink); }
.fa-tile b { display: block; font-size: 1.75rem; line-height: 1.5; font-weight: 700; }
.fa-tile span { font-size: .875rem; color: var(--fa-muted); }
.fa-chart { margin: 0; padding: 1rem 1.25rem; border: 1px solid var(--fa-line); border-radius: 10px; background: var(--fa-surface); color: var(--fa-ink); }
.fa-chart figcaption { font-weight: 700; margin-bottom: .25rem; }
.fa-legend { display: flex; flex-wrap: wrap; gap: .25rem 1.25rem; font-size: .875rem; color: var(--fa-muted); margin-bottom: .75rem; }
.fa-legend i { display: inline-block; width: 12px; height: 12px; border-radius: 3px; margin-inline-end: .5rem; vertical-align: -1px; }
.fa-group { display: grid; grid-template-columns: 5rem 1fr; gap: 0 .75rem; align-items: center; padding: .5rem 0; }
.fa-group + .fa-group { border-top: 1px solid var(--fa-line); }
.fa-bars { display: grid; gap: 2px; }
.fa-row { display: flex; align-items: center; gap: .5rem; font-size: .875rem; line-height: 1.7; }
.fa-row:hover .fa-bar { filter: brightness(1.12); }
.fa-bar { height: 14px; border-start-end-radius: 4px; border-end-end-radius: 4px; min-width: 2px; }
.fa-track { flex: 1; min-width: 0; }
.fa-row bdi { flex: none; width: 4rem; font-variant-numeric: tabular-nums; }
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] { padding-inline: 1rem; }
  .fa-hero { padding: 1rem; } .fa-hero h1 { font-size: 1.375rem; }
  .fa-group { grid-template-columns: 1fr; }
  .fa-hero-text { flex-basis: 12rem; }
  [data-testid="stMain"] [role="tablist"] { gap: 0; }
  [data-testid="stMain"] [role="tab"] { padding-inline: .5rem; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation-duration: .01ms !important; } }
"""

# st.html removes inline SVG, so the mark is a CSS mask and takes the surrounding text colour.
LOGO = (
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48' fill='none' stroke='black' stroke-width='2.5' "
    "stroke-linejoin='round' stroke-linecap='round'><path d='M24 13c-4-3-10-4-17-4v27c7 0 13 1 17 4 4-3 10-4 17-4V9c-7 0-13 1-17 4z'/>"
    "<path d='M24 13v27M13 17c2 0 4 .4 6 1M13 24c2 0 4 .4 6 1M29 18c2-.6 4-1 6-1M29 25c2-.6 4-1 6-1'/></svg>"
)


def stylesheet() -> str:
    # Streamlit sets color-scheme on the app, so light-dark() follows a theme change without a rerun.
    light, dark = TOKENS["light"], TOKENS["dark"]
    variables = "".join(f"--fa-{name}: light-dark({value}, {dark[name]});" for name, value in light.items())
    logo = f'--fa-logo: url("data:image/svg+xml,{quote(LOGO)}");'
    return "<style>:root {" + variables + logo + "}" + STYLES + "</style>"


def chip(text: str, tone: str = "") -> str:
    return f'<span class="fa-chip {f"fa-{tone}" if tone else ""}">{escape(text)}</span>'


def chips(*items: str) -> str:
    return f'<div class="fa-chips" dir="rtl">{"".join(items)}</div>'


def hero(title: str, subtitle: str, facts: list[str]) -> str:
    return (f'<header class="fa-hero" dir="rtl"><span class="fa-logo" aria-hidden="true"></span><div class="fa-hero-text"><h1>{escape(title)}</h1><p>{escape(subtitle)}</p></div>'
            f'{chips(*map(chip, facts))}</header>')


def quotation(text: str) -> str:
    return f'<blockquote class="fa-quote" dir="auto"><mark>{escape(text)}</mark></blockquote>'


def document_list(rows: list[tuple[str, str, list[str]]]) -> str:
    """Rows of title, detail line and version labels."""
    items = "".join(
        f'<li><div><strong><bdi>{escape(title)}</bdi></strong><small>{escape(detail)}</small></div>'
        f'<div class="fa-chips">{"".join(chip(label) for label in labels)}</div></li>'
        for title, detail, labels in rows
    )
    return f'<ul class="fa-docs" dir="rtl" tabindex="0" aria-label="اسناد فعال">{items}</ul>'


def tiles(values: list[tuple[str, str]]) -> str:
    return '<div class="fa-tiles" dir="rtl">' + "".join(
        f'<div class="fa-tile"><b><bdi>{escape(value)}</bdi></b><span>{escape(label)}</span></div>' for value, label in values
    ) + "</div>"


def paired_bars(title: str, series: list[tuple[str, str]], groups: list[tuple[str, list[tuple[int, int]]]]) -> str:
    """Horizontal bars from a shared zero. Series are (label, token); each group has one (passed, total) per series."""
    legend = "".join(f'<span><i style="background:var(--fa-{token})"></i>{escape(label)}</span>' for label, token in series)
    body = ""
    for name, values in groups:
        rows = "".join(
            f'<div class="fa-row" title="{escape(label)} · {passed} از {total}">'
            f'<div class="fa-track"><div class="fa-bar" style="width:{100 * passed / total:.1f}%;background:var(--fa-{token})"></div></div>'
            f'<bdi>{passed} / {total}</bdi></div>'
            for (label, token), (passed, total) in zip(series, values, strict=True)
        )
        body += f'<div class="fa-group"><bdi>{escape(name)}</bdi><div class="fa-bars">{rows}</div></div>'
    return (f'<figure class="fa-chart" dir="rtl"><figcaption>{escape(title)}</figcaption>'
            f'<div class="fa-legend">{legend}</div>{body}</figure>')
