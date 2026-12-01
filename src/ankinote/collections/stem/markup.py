r"""Markdown in STEM card fields, as the HTML Anki shows.

Models write the prose fields in Markdown (tables, lists, code, line breaks).
Formulas stay MathJax, ``\(…\)`` and ``\[…\]``: they are set aside before the
Markdown parse, so ``*``, ``_`` and ``|`` in them are never read as Markdown,
and put back HTML-escaped. ``$`` is plain text (finance cards have amounts).
No images (the diagram has its own field) and no raw HTML.
"""

import html
import re

from markdown_it import MarkdownIt
from markdown_it.renderer import RendererHTML

_MATH = re.compile(r"\\\(.*?\\\)|\\\[.*?\\\]", re.DOTALL)
# Private-use characters, which neither Markdown nor a model produces.
_SLOT = re.compile("\ue000(\\d+)\ue001")
_FENCE = re.compile(r"\s*(```|~~~)")
_TABLE_ROW = re.compile(r"\s*\|")
_LIST_ITEM = re.compile(r"\s*([-*+]|\d+[.)])\s")


def _text(self: RendererHTML, tokens, idx, options, env) -> str:
    # Quotes stay as typed, so a plain front matches the note it was saved as.
    return html.escape(tokens[idx].content, quote=False)


_MD = (
    MarkdownIt("commonmark", {"html": False, "breaks": True, "xhtmlOut": False})
    .enable(["table", "strikethrough"])
    .disable("image")
)
_MD.add_render_rule("text", _text)


def escape_math(latex: str) -> str:
    """``latex`` as HTML text: MathJax reads it back as written."""
    return html.escape(latex, quote=False)


def render(text: str, *, unwrap: bool = True) -> str:
    """``text`` (Markdown) as HTML; with ``unwrap``, one paragraph has no ``<p>``."""
    formulas: list[str] = []

    def keep(match: re.Match[str]) -> str:
        formulas.append(match.group(0))
        return f"\ue000{len(formulas) - 1}\ue001"

    source = _MATH.sub(keep, text.strip())
    tokens = _MD.parse(source)
    single = [t.type for t in tokens] == ["paragraph_open", "inline", "paragraph_close"]
    if unwrap and single:
        out = _MD.renderer.render(tokens[1].children or [], _MD.options, {})
    else:
        out = _MD.renderer.render(tokens, _MD.options, {}).rstrip("\n")
    return _SLOT.sub(lambda m: escape_math(formulas[int(m.group(1))]), out)


def render_lines(text: str) -> str:
    """``text`` with each plain line a paragraph of its own.

    For fields written one step per line. Table rows, list items and code
    blocks stay together.
    """
    parts: list[str] = []
    previous = ""
    in_fence = False
    for line in text.strip().splitlines():
        fence = bool(_FENCE.match(line))
        if in_fence or fence:
            kind = "code"
            in_fence = in_fence != fence
        elif not line.strip():
            previous = ""
            continue
        elif _TABLE_ROW.match(line):
            kind = "table"
        elif _LIST_ITEM.match(line):
            kind = "list"
        else:
            kind = "text"
        if parts:
            parts.append("\n" if kind == previous and kind != "text" else "\n\n")
        parts.append(line)
        previous = kind
    return render("".join(parts), unwrap=False)
