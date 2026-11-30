"""Generate word/phrase card text with a real model and compare two prompt versions.

Text only: no pictures, no audio, no Anki. Each item is generated ``--runs``
times with the prompts in the source tree ("new") and, with ``--baseline``,
with the prompt files saved there ("baseline"). Every card is written to
``<out>/<variant>-<run>.json``; per-variant metrics are printed.

Run from the repo root with the key in the environment, e.g.:

    uv run --env-file .env python .agents/skills/card-text-check/scripts/compare_prompts.py \
        --items .agents/skills/card-text-check/assets/english-monolingual.json \
        --pair English:English --baseline <dir> --out <dir>

``--baseline`` mirrors ``<kind>/<prompt file>`` under ``collections/<kind>/prompts``,
e.g. ``<dir>/word/monolingual/english.md``; files it doesn't have are read
from the source tree. The metrics are rough screens, not verdicts: read the
cards too.
"""

import argparse
import asyncio
import json
import re
from pathlib import Path

from loguru import logger

from ankinote.collections import common
from ankinote.collections.phrase.collection import PhraseCollection
from ankinote.collections.word.collection import WordCollection
from ankinote.consts import Language, is_monolingual
from ankinote.services.ai import LiteLLMTextService

# Common English words above CEFR B1 seen in English → English output; a
# hand-made screen, not an English Vocabulary Profile lookup.
ENGLISH_ABOVE_B1 = {
    "supply",
    "impression",
    "doubt",
    "temporarily",
    "temporary",
    "obtain",
    "require",
    "occur",
    "appropriate",
    "individual",
    "uncertain",
    "hesitant",
    "precise",
    "consistently",
    "exactness",
    "originally",
    "personality",
    "tolerate",
    "anticipate",
    "acquire",
    "particular",
}
FUNCTION_WORDS = {"of", "with", "to", "up", "a", "the", "for", "on", "in", "at"}

real_read_prompt = common.read_prompt


def words(text: str) -> list[str]:
    return re.findall(r"[a-z']+", text.lower())


def leaks(headword: str, text: str) -> list[str]:
    """Words of ``text`` from the headword's family (a shared 5-letter stem)."""
    found = []
    for part in words(headword):
        if part in FUNCTION_WORDS:
            continue
        stem = part[:5]
        found += [
            w
            for w in words(text)
            if w == part or (len(stem) >= 4 and w.startswith(stem))
        ]
    return found


def senses_of(kind: str, card: dict) -> list[str]:
    core = card["core_meaning"]
    text = core.get("definition") or core.get("target_text", "")
    senses = [s.strip() for s in re.split(r"[;；]", text) if s.strip()]
    if kind == "phrase":
        senses += [
            s.get("definition") or s.get("target_text", "")
            for s in card.get("supporting_meanings", [])
        ]
    return senses


def check(kind: str, card: dict, english_mono: bool) -> dict:
    head = card["lemma"] if kind == "word" else card["phrase"]
    senses = senses_of(kind, card)
    hint = card.get("production_hint") or ""
    ipa = (card.get("pronunciation") or "").strip("/")
    return {
        "leaks": leaks(head, " ".join(senses)) + leaks(head, hint),
        "above_b1": sorted(
            {w for w in words(" ".join(senses) + " " + hint) if w in ENGLISH_ABOVE_B1}
        )
        if english_mono
        else [],
        "style_bad": any(s[:1].isupper() or s.endswith(".") for s in senses),
        "senses": len(senses),
        "longest_sense": max((len(words(s)) for s in senses), default=0),
        "ipa_mixed": english_mono and ("." in ipa or "əʊ" in ipa or "ɒ" in ipa),
    }


def baseline_reader(base: Path):
    def read(package: str, filename: str) -> str:
        override = base / package.rsplit(".", 1)[1] / filename
        if override.is_file():
            return override.read_text(encoding="utf-8")
        return real_read_prompt(package, filename)

    return read


async def run_once(args, native, target, items, sem) -> list[dict]:
    shared = {
        "native_language": native,
        "target_language": target,
        "text_model": args.model,
        "text_service": LiteLLMTextService(),
        "tts_service": None,
    }
    word_c = WordCollection(None, **shared, image_service=None)
    phrase_c = PhraseCollection(None, **shared)
    english_mono = is_monolingual(native, target) and target is Language.ENGLISH

    async def one(item: dict) -> dict:
        kind, text, context = item["kind"], item["text"], item.get("context")
        out = {**item}
        async with sem:
            collection = word_c if kind == "word" else phrase_c
            try:
                cards = await collection.generate_cards(text, context=context)
            except Exception as exc:
                return {**out, "error": str(exc)[:300]}
        dumped = [
            c.model.model_dump(exclude={"input_issues"}, exclude_none=True)
            for c in cards
        ]
        return {
            **out,
            "cards": dumped,
            "checks": [check(kind, c, english_mono) for c in dumped],
        }

    return list(await asyncio.gather(*(one(item) for item in items)))


def summarize(name: str, results: list[dict]) -> None:
    for group in sorted({r.get("group", "test") for r in results}):
        rows = [r for r in results if r.get("group", "test") == group]
        checks = [c for r in rows for c in r.get("checks", [])]
        n = max(1, len(checks))
        print(
            f"{name:9} {group:8} cards={len(checks):3} "
            f"errors={sum('error' in r for r in rows)} "
            f"leaks={sum(bool(c['leaks']) for c in checks)} "
            f"above_b1={sum(bool(c['above_b1']) for c in checks)} "
            f"style_bad={sum(c['style_bad'] for c in checks)} "
            f"senses_avg={sum(c['senses'] for c in checks) / n:.2f} "
            f"longest_sense_avg={sum(c['longest_sense'] for c in checks) / n:.1f} "
            f"ipa_mixed={sum(c['ipa_mixed'] for c in checks)}"
        )
        flagged = sorted({w for c in checks for w in c["above_b1"] + c["leaks"]})
        if flagged:
            print(f"{'':19}flagged words: {flagged}")
        for r in rows:
            if "error" in r:
                print(f"{'':19}error on {r['text']!r}: {r['error'][:120]}")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument(
        "--pair", required=True, help="native:target, e.g. English:English"
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument("--model", default="gemini/gemini-3.5-flash-lite")
    parser.add_argument("--concurrency", type=int, default=6)
    args = parser.parse_args()

    logger.remove()
    native, target = (Language(part) for part in args.pair.split(":"))
    items = json.loads(args.items.read_text(encoding="utf-8"))["items"]
    args.out.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(args.concurrency)
    variants = [("baseline", baseline_reader(args.baseline))] if args.baseline else []
    variants.append(("new", real_read_prompt))
    results: dict[str, list[dict]] = {}
    for name, reader in variants:
        common.read_prompt = reader
        results[name] = []
        for run in range(args.runs):
            got = await run_once(args, native, target, items, sem)
            (args.out / f"{name}-{run}.json").write_text(
                json.dumps(got, ensure_ascii=False, indent=1), encoding="utf-8"
            )
            results[name] += got
    common.read_prompt = real_read_prompt
    for name, got in results.items():
        summarize(name, got)


if __name__ == "__main__":
    asyncio.run(main())
