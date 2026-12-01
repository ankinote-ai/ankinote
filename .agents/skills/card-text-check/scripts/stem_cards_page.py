"""Render a STEM check's cards through the real templates into one HTML page.

Each item's back side, baseline and new side by side, with the card CSS and
MathJax, to see the Markdown (tables, lists, code) and formulas as Anki shows
them. Run from the repo root:

    uv run python .agents/skills/card-text-check/scripts/stem_cards_page.py \
        <compare_prompts --out dir> <page.html> [run number, default 0]

Open the page in a browser, or take a screenshot with a headless Chromium
(``--screenshot --virtual-time-budget=15000``) so MathJax has loaded.
"""

import html
import json
import sys
from pathlib import Path

from ankinote.card_render import render_card
from ankinote.card_theme import default_theme
from ankinote.collections.stem.collection import StemCollection
from ankinote.collections.stem.models import CARD_ADAPTER
from ankinote.collections.stem.templates import load_card_style, load_template
from ankinote.consts import Language

MATHJAX = (
    "<script>window.MathJax={tex:{inlineMath:[['\\\\(','\\\\)']],"
    "displayMath:[['\\\\[','\\\\]']]}};</script>"
    "<script src='https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-chtml.js'></script>"
)
PAGE_CSS = (
    "body{margin:0;background:#f4f1ea;font-family:system-ui,sans-serif}"
    "h1,h2{padding:0 16px}h2 small{font-weight:400;color:#888;font-size:.7em}"
    ".row{display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));"
    "gap:12px;padding:0 16px}"
    "@media (max-width:800px){.row{grid-template-columns:1fr}}"
    ".col h3{margin:.2rem 0;font:600 13px ui-monospace,monospace;color:#666}"
    ".col .card{min-height:0}"
)


def back_side(card: dict, lang: str) -> str:
    """The card's back as Anki shows it, in the item's language."""
    model = CARD_ADAPTER.validate_python(card)
    build = StemCollection(None, text_model="", text_service=None)._build_note_data  # type: ignore[arg-type]
    fields = build(model, None)
    language = Language.CHINESE_S if lang == "zh" else Language.ENGLISH
    front = render_card(
        load_template(f"{model.card_type}/front.html", language),
        fields,
        media_url=lambda name: name,
    )
    return render_card(
        load_template(f"{model.card_type}/back.html", language),
        {**fields, "Tags": " ".join(model.tags)},
        media_url=lambda name: name,
        front_side=front,
        answer=True,
    )


def main() -> None:
    out, page = Path(sys.argv[1]), Path(sys.argv[2])
    run = sys.argv[3] if len(sys.argv) > 3 else "0"
    variants = [v for v in ("baseline", "new") if (out / f"{v}-{run}.json").exists()]
    rows = {v: json.loads((out / f"{v}-{run}.json").read_text()) for v in variants}
    sections = []
    for i, item in enumerate(rows[variants[0]]):
        cols = []
        for variant in variants:
            row = rows[variant][i]
            body = (
                f"<div class='card'>{back_side(row['cards'][0], row.get('lang', 'en'))}</div>"
                if "cards" in row
                else f"<pre>{html.escape(row.get('error', ''))}</pre>"
            )
            cols.append(f"<div class='col'><h3>{variant}</h3>{body}</div>")
        sections.append(
            f"<section><h2>{html.escape(item['text'])} <small>{item.get('group')}</small>"
            f"</h2><div class='row'>{''.join(cols)}</div></section>"
        )
    page.write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>STEM check cards</title><style>{load_card_style(default_theme())}\n"
        f"{PAGE_CSS}:root{{--cols:{len(variants)}}}</style>{MATHJAX}</head><body>"
        f"<h1>STEM check cards, run {run}</h1>{''.join(sections)}</body></html>",
        encoding="utf-8",
    )
    print(page)


if __name__ == "__main__":
    main()
