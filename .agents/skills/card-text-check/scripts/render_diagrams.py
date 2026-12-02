"""Draw the diagrams a STEM check's cards asked for, and show them on the cards.

Reads one ``compare_prompts.py`` output file (``<out>/new-0.json``), sends
each card's ``image_description`` through the app's image prompt
(``stem/prompts/image.md``, or ``--prompt``) to the image provider saved in
settings.json, and writes the PNGs plus a page with every card's back side as
Anki shows it, the description and the picture. Run from the repo root:

    uv run python .agents/skills/card-text-check/scripts/render_diagrams.py \
        <out>/new-0.json <dir> --budget-file <file> [--limit 12] [--only text…]

Pictures cost money: every image counts against ``--budget-file`` (a running
total shared by all rounds of one check) and the script stops at ``--budget``.
"""

import argparse
import asyncio
import html
import json
from pathlib import Path

from stem_cards_page import MATHJAX, PAGE_CSS

from ankinote.card_render import render_card
from ankinote.card_theme import default_theme
from ankinote.collections import common
from ankinote.collections.stem.collection import StemCollection
from ankinote.collections.stem.models import CARD_ADAPTER
from ankinote.collections.stem.templates import load_card_style, load_template
from ankinote.consts import Language
from ankinote.services.provider_factory import build_image_service
from ankinote.settings import load_settings, route_profiles


def back_with_image(card: dict, lang: str, image: str | None) -> str:
    model = CARD_ADAPTER.validate_python(card)
    build = StemCollection(None, text_model="", text_service=None)._build_note_data  # type: ignore[arg-type]
    fields = build(model, image)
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


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("cards", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--budget-file", type=Path, required=True)
    parser.add_argument("--budget", type=int, default=50)
    parser.add_argument("--limit", type=int, default=12)
    parser.add_argument("--only", nargs="*", help="item texts (prefixes) to draw")
    parser.add_argument("--prompt", type=Path, help="image prompt; default: app's")
    parser.add_argument("--profile", default="Gemini", help="image profile")
    parser.add_argument("--size", type=int, help="default: settings image_size")
    args = parser.parse_args()

    settings = load_settings()
    service = build_image_service(
        route_profiles(settings, "image")[args.profile],
        image_size=args.size or settings.image_size,
    )
    system = (
        args.prompt.read_text(encoding="utf-8")
        if args.prompt
        else common.read_prompt("ankinote.collections.stem", "image.md")
    )
    rows = json.loads(args.cards.read_text(encoding="utf-8"))
    wanted = [
        (i, r)
        for i, r in enumerate(rows)
        if "cards" in r
        and r["cards"][0].get("image_description")
        and (not args.only or any(r["text"].startswith(o) for o in args.only))
    ]
    used = int(args.budget_file.read_text()) if args.budget_file.exists() else 0
    room = min(args.limit, args.budget - used)
    if room < len(wanted):
        print(f"drawing {max(room, 0)} of {len(wanted)} (used {used}/{args.budget})")
    wanted = wanted[: max(room, 0)]
    args.out.mkdir(parents=True, exist_ok=True)
    args.budget_file.write_text(str(used + len(wanted)))

    async def draw(i: int, row: dict) -> tuple[int, str | None, str]:
        name = f"{i:02d}.png"
        try:
            png = await service.generate_image(
                prompt=f"{system}\n\n{row['cards'][0]['image_description']}"
            )
        except Exception as exc:
            return i, None, str(exc)[:200]
        (args.out / name).write_bytes(png)
        return i, name, ""

    drawn = {
        i: (name, err)
        for i, name, err in await asyncio.gather(*(draw(i, r) for i, r in wanted))
    }
    sections = []
    for i, row in enumerate(rows):
        if "cards" not in row:
            continue
        card = row["cards"][0]
        name, err = drawn.get(i, (None, ""))
        desc = card.get("image_description")
        note = (
            f"<p><b>image_description</b>: {html.escape(desc)}</p>"
            if desc
            else "<p><i>no diagram asked</i></p>"
        ) + (f"<pre>{html.escape(err)}</pre>" if err else "")
        sections.append(
            f"<section><h2>{i:02d} {html.escape(row['text'])} <small>{row.get('expect_image')} · "
            f"{html.escape(row.get('about', ''))}</small></h2>{note}"
            f"<div class='row'><div class='col'><div class='card'>"
            f"{back_with_image(card, row.get('lang', 'en'), name)}</div></div></div></section>"
        )
    page = args.out / "cards.html"
    page.write_text(
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>STEM diagrams</title><style>{load_card_style(default_theme())}\n"
        f"{PAGE_CSS}:root{{--cols:1}}section p{{padding:0 16px}}</style>{MATHJAX}</head>"
        f"<body><h1>STEM diagrams</h1>{''.join(sections)}</body></html>",
        encoding="utf-8",
    )
    print(
        f"drew {sum(1 for n, _ in drawn.values() if n)} images, "
        f"budget used {used + len(wanted)}/{args.budget}; {page}"
    )


if __name__ == "__main__":
    asyncio.run(main())
