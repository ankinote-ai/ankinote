"""Sort a fixed set of marked sentences with a real model and grade each mark.

Runs the app's ``sort_marks`` (the prompt and ``settle``) on every sentence of
an item set at once, as the web app's "From text" does, and checks the item
each mark lands in against the set's accepted items (regexes on the
lower-cased text, ``somebody``/``sb`` read as ``someone``). Also screens the
word/phrase kind and whether the gloss is in the native language (CJK only).

Each run writes ``<out>/run-<n>.json`` with the model's raw answer, the
settled items and the graded marks; per-group totals are printed.

    uv run --env-file .env python .agents/skills/card-text-check/scripts/check_sort.py \
        --items .agents/skills/card-text-check/assets/reading-sort-english-chinese.json \
        --out <dir> (--profile <name> | --model gemini/gemini-3.5-flash-lite)
"""

import argparse
import asyncio
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from loguru import logger

from ankinote.consts import Language
from ankinote.reading.sorter import BadAnswer, Item, Mark, MarkedSentence, sort_marks
from ankinote.services.ai import LiteLLMTextService
from ankinote.services.provider_factory import build_text_service
from ankinote.settings import load_settings, route_profiles

CJK = re.compile(r"[぀-ヿ一-鿿]")


def build(spec: dict) -> tuple[list[MarkedSentence], dict[int, dict]]:
    """The sentences with numbered marks, and each mark's word, group and accepted items."""
    sentences, expect, next_id = [], {}, 1
    for sentence in spec["sentences"]:
        marks = []
        for mark in sentence["marks"]:
            found = re.search(rf"\b{re.escape(mark['word'])}\b", sentence["text"])
            assert found, (mark["word"], sentence["text"])
            marks.append(Mark(next_id, found.start(), found.end()))
            expect[next_id] = {**mark, "group": sentence.get("group", "test")}
            next_id += 1
        sentences.append(MarkedSentence(sentence["text"], marks))
    return sentences, expect


def norm(text: str) -> str:
    t = text.casefold().strip().strip(".!?").replace("’", "'")
    t = re.sub(r"\b(somebody|sb)\b", "someone", t)
    t = re.sub(r"\bsth\b", "something", t).replace("cannot", "can't")
    return re.sub(r"\s+", " ", t)


def grade(items: list[Item], expect: dict[int, dict], cjk_gloss: bool) -> list[dict]:
    rows = []
    for mark_id, mark in expect.items():
        item = next(i for i in items if mark_id in i.marks)
        rows.append(
            {
                "mark": mark["word"],
                "group": mark["group"],
                "item": item.text,
                "kind": item.kind,
                "gloss": item.gloss,
                "ok": any(re.fullmatch(a, norm(item.text)) for a in mark["accept"]),
                "kind_ok": item.kind
                == ("phrase" if " " in item.text.strip() else "word"),
                "gloss_ok": bool(item.gloss)
                and (not cjk_gloss or bool(CJK.search(item.gloss))),
            }
        )
    return rows


class Recording:
    """The text service, keeping each raw answer."""

    def __init__(self, service: Any) -> None:
        self.service, self.answers = service, []

    async def generate_text(self, **kwargs: Any) -> str:
        content = await self.service.generate_text(**kwargs)
        self.answers.append(content)
        return content


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--profile", help="text provider saved in settings.json")
    parser.add_argument("--model", help="with keys from the environment")
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--pair", default="Chinese(Simplified):English")
    args = parser.parse_args()
    if args.profile:
        profile = route_profiles(load_settings(), "text")[args.profile]
        model, make = profile.model, lambda: build_text_service(profile)
    elif args.model:
        model, make = args.model, LiteLLMTextService
    else:
        parser.error("--profile or --model is required")
    native, target = (Language(x) for x in args.pair.split(":"))
    cjk = native.value.startswith(("Chinese", "Japanese"))
    sentences, expect = build(json.loads(args.items.read_text(encoding="utf-8")))
    logger.remove()
    args.out.mkdir(parents=True, exist_ok=True)

    async def run(n: int) -> list[dict]:
        service = Recording(make())
        try:
            items = await sort_marks(
                sentences,
                target=target,
                native=native,
                text_service=service,
                model=model,
            )
        except BadAnswer as exc:
            print(f"run {n}: BadAnswer {exc}")
            items, rows = [], []
        else:
            rows = grade(items, expect, cjk)
        (args.out / f"run-{n}.json").write_text(
            json.dumps(
                {
                    "raw": service.answers,
                    "items": [i.model_dump() for i in items],
                    "graded": rows,
                },
                ensure_ascii=False,
                indent=1,
            ),
            encoding="utf-8",
        )
        return rows

    runs = await asyncio.gather(*(run(n) for n in range(args.runs)))
    print(model, json.dumps(summarize(runs), ensure_ascii=False))


def summarize(runs: list[list[dict]]) -> dict[str, int]:
    """Print each mark that failed a screen; the totals per group."""
    totals: Counter = Counter()
    for n, rows in enumerate(runs):
        if not rows:
            totals["bad_answer"] += 1
        for r in rows:
            g = r["group"]
            totals[f"{g} marks"] += 1
            for key in ("ok", "kind_ok", "gloss_ok"):
                totals[f"{g} {key}"] += r[key]
            if not (r["ok"] and r["kind_ok"] and r["gloss_ok"]):
                got = f"{r['item']!r} ({r['kind']}) {r['gloss']!r}"
                print(f"run {n} [{g}] {r['mark']!r} -> {got}")
    return dict(sorted(totals.items()))


if __name__ == "__main__":
    asyncio.run(main())
