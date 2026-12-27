"""Design tokens and page styles. Ink on paper; the only colour is the marker on the words that answer the question."""

TOKENS = {
    "light": {"ink": "#141414", "paper": "#FFFFFF", "muted": "#595959", "line": "#D2D2D2", "mark": "#FFE14D", "on-mark": "#141414"},
    "dark": {"ink": "#EDEDED", "paper": "#161616", "muted": "#ABABAB", "line": "#444444", "mark": "#FFE14D", "on-mark": "#141414"},
}

STYLES = """
[data-testid="stMainBlockContainer"] { direction: rtl; text-align: right; max-width: 46rem; padding-top: 4rem; }
[data-testid="stMain"] :is([data-testid="stHeading"], [data-testid="stHeading"] *, [data-testid="stCaptionContainer"]) { text-align: right; }
[data-testid="stMain"] :is(p, li, label, [data-testid="stText"]) { line-height: 1.9; }
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p { direction: rtl; }
[data-testid="stMain"] :is([data-testid="stMarkdown"], [data-testid="stAlert"]) p { text-align: right; }
[data-testid="stMain"] [data-testid="stHeading"] h3 { font-size: 1.25rem; }
[data-testid="stMain"] [data-testid="stText"] { white-space: pre-wrap; overflow-wrap: anywhere; font-family: inherit; }
[data-testid="stMain"] :is(input, textarea) { text-align: start; unicode-bidi: plaintext; }
[data-testid="stMain"] [data-testid="InputInstructions"] { display: none; }
[data-testid="stMain"] :is(button, summary, [role="tab"], [role="combobox"]) { min-height: 44px; }
[data-testid="stMain"] :is(button, summary, [role="tab"], a):focus-visible { outline: 3px solid var(--fa-ink); outline-offset: 2px; }
[data-testid="stMain"] [role="tab"] p { font-size: 1rem; }
[data-testid="stMain"] [role="tab"][aria-selected="true"] { color: var(--fa-ink); }
[data-testid="stMain"] [role="tab"][aria-selected="true"] p { font-weight: 700; }
[data-testid="stMain"] [data-testid="stCaptionContainer"] { color: var(--fa-muted); opacity: 1; }
[data-testid="stMain"] [data-testid="stCaptionContainer"] p { color: inherit; opacity: 1; }
[data-testid="stMain"] :is([data-testid="stRadio"], [data-testid="stCheckbox"]) label { gap: .5rem; }
[data-testid="stMain"] [data-testid^="stBaseButton-primary"] { background: var(--fa-ink); border-color: var(--fa-ink); color: var(--fa-paper); }
[data-testid="stMain"] [data-testid^="stBaseButton-primary"]:hover { opacity: .85; }
[data-testid="stMain"] [data-testid="stBaseButton-tertiary"] { text-decoration: underline; text-underline-offset: .4em; text-decoration-color: var(--fa-line); text-align: right; }
[data-testid="stMain"] [data-testid="stBaseButton-tertiary"]:hover { color: var(--fa-ink); text-decoration-color: currentColor; }
.st-key-ask-box [data-testid="stForm"] { border: 0; padding: 0; }
[data-testid="stMain"] [data-testid="stExpander"] details { border: 0; }
[data-testid="stMain"] [data-testid="stExpander"] summary { padding-inline: 0; color: var(--fa-muted); }
[data-testid="stMain"] [data-testid="stExpander"] summary:hover { color: var(--fa-ink); }
[data-testid="stMain"] [data-testid="stExpanderDetails"] { padding-inline: 0; }
.st-key-ask-box [data-testid="stTextInputRootElement"], .st-key-ask-box [data-testid="stTextInputRootElement"] * { background: var(--fa-paper); }
.st-key-ask-box input { font-size: 1.125rem; min-height: 3rem; }
.fa-top h1 { margin: 0; padding: 0; font-size: 1.5rem; line-height: 1.6; font-weight: 700; }
.fa-top p, .fa-about, .fa-from { margin: 0; color: var(--fa-muted); font-size: .9375rem; line-height: 1.9; }
.fa-answer { margin: .5rem 0 0; color: var(--fa-ink); }
.fa-answer p.fa-fact { margin: 0; font-size: 1.375rem; line-height: 1.8; font-weight: 700; overflow-wrap: anywhere; }
.fa-answer p.fa-prose { margin: 0; font-size: 1.125rem; line-height: 2; overflow-wrap: anywhere; white-space: pre-wrap; }
.fa-answer div + div { margin-top: 1rem; }
.fa-source { margin: 0; padding-top: .75rem; border-top: 1px solid var(--fa-line); }
.fa-source blockquote { margin: .25rem 0 0; padding: 0; border: 0; color: var(--fa-ink); font-size: 1.0625rem; line-height: 2.1; white-space: pre-wrap; overflow-wrap: anywhere; }
.fa-source mark { background: var(--fa-mark); color: var(--fa-on-mark); padding: .1em .2em; box-decoration-break: clone; -webkit-box-decoration-break: clone; }
.fa-docs { list-style: none; margin: 0 !important; padding: 0 !important; max-height: 26rem; overflow-y: auto; border-block: 1px solid var(--fa-line); }
.fa-docs li { margin: 0 !important; padding: .625rem 0; }
.fa-docs li + li { border-top: 1px solid var(--fa-line); }
.fa-docs small { display: block; font-size: .875rem; line-height: 1.8; color: var(--fa-muted); overflow-wrap: anywhere; }
.fa-try { margin: 0; font-size: 1.25rem; line-height: 1.9; font-weight: 700; }
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] { padding-inline: 1rem; }
  .fa-answer p.fa-fact { font-size: 1.25rem; }
}
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation-duration: .01ms !important; } }
"""


def stylesheet() -> str:
    # Streamlit sets color-scheme on the app, so light-dark() follows a theme change without a rerun.
    light, dark = TOKENS["light"], TOKENS["dark"]
    variables = "".join(f"--fa-{name}: light-dark({value}, {dark[name]});" for name, value in light.items())
    return "<style>:root {" + variables + "}" + STYLES + "</style>"
