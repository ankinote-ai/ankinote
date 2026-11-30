"""Generate word/phrase card text with a real model and compare two prompt versions.

Text only: no pictures, no audio, no Anki. Each item is generated ``--runs``
times with the prompts in the source tree ("new") and, with ``--baseline``,
with the prompt files saved there ("baseline"). Every card is written to
``<out>/<variant>-<run>.json``; per-variant metrics and token usage (prompt,
cached, cache written, completion, reasoning) are printed.

Run from the repo root with the key in the environment, e.g.:

    uv run --env-file .env python .agents/skills/card-text-check/scripts/compare_prompts.py \
        --items .agents/skills/card-text-check/assets/english-monolingual.json \
        --pair English:English --baseline <dir> --out <dir>

or with ``--profile <name>`` instead of the key in the environment: a text
provider saved in settings.json (web Settings page), routed as the app does.

``--baseline`` mirrors ``<kind>/<prompt file>`` under ``collections/<kind>/prompts``,
e.g. ``<dir>/word/monolingual/english.md``; files it doesn't have are read
from the source tree. The metrics are rough screens, not verdicts: read the
cards too.
"""

import argparse
import asyncio
import contextvars
import json
import re
from collections import Counter
from pathlib import Path

import httpx
from loguru import logger

from ankinote.collections import common
from ankinote.collections.phrase.collection import PhraseCollection
from ankinote.collections.word.collection import WordCollection
from ankinote.consts import Language
from ankinote.services import ai
from ankinote.services.ai import LiteLLMTextService
from ankinote.services.provider_factory import build_text_service
from ankinote.settings import load_settings, route_profiles

# CEFR levels of English words, from the CEFR-J Wordlist 1.5 (A1–B2; Tono
# Laboratory, TUFS, http://www.cefr-j.org/) and the Octanove Vocabulary Profile
# C1/C2 1.0 (CC BY-SA 4.0, http://www.octanove.com/), via
# github.com/openlanguageprofiles/olp-en-cefrj. Downloaded on first use into a
# cache outside the repo, never committed: CEFR-J allows use with citation but
# grants no redistribution.
CEFR_SOURCE = (
    "https://raw.githubusercontent.com/openlanguageprofiles/olp-en-cefrj/master/"
)
CEFR_FILES = (
    "cefrj-vocabulary-profile-1.5.csv",
    "octanove-vocabulary-profile-c1c2-1.0.csv",
)
CEFR_CACHE = Path.home() / ".cache" / "ankinote-card-text-check"
ABOVE_B1 = {"B2", "C1", "C2"}
# Where CEFR-J's level is clearly off for learners in general (Oxford 3000:
# "friendly" A1). Add a word only with a second list that disagrees.
CEFR_OVERRIDES = {"friendly": "A1"}


def load_cefr() -> dict[str, str]:
    """Each listed word's lowest level over all its parts of speech.

    The lowest level keeps the screen lenient: a word flagged above B1 is
    above B1 in every part of speech the lists give it.
    """
    levels: dict[str, str] = {}
    CEFR_CACHE.mkdir(parents=True, exist_ok=True)
    for name in CEFR_FILES:
        path = CEFR_CACHE / name
        if not path.is_file():
            response = httpx.get(CEFR_SOURCE + name, follow_redirects=True)
            response.raise_for_status()
            path.write_bytes(response.content)
        for line in path.read_text(encoding="utf-8").splitlines()[1:]:
            headword, _pos, level = line.split(",")[:3]
            for form in headword.lower().split("/"):
                form = form.strip()
                if form and (form not in levels or level < levels[form]):
                    levels[form] = level
    return levels | CEFR_OVERRIDES


IRREGULAR = {
    "found": "find",
    "came": "come",
    "ran": "run",
    "meant": "mean",
    "knew": "know",
    "known": "know",
    "understood": "understand",
    "went": "go",
    "gone": "go",
    "gave": "give",
    "given": "give",
    "took": "take",
    "taken": "take",
    "made": "make",
    "said": "say",
    "got": "get",
    "thought": "think",
    "told": "tell",
    "felt": "feel",
    "left": "leave",
    "kept": "keep",
    "brought": "bring",
    "bought": "buy",
    "began": "begin",
    "begun": "begin",
    "saw": "see",
    "seen": "see",
    "spent": "spend",
    "sent": "send",
    "built": "build",
    "lost": "lose",
    "paid": "pay",
    "held": "hold",
    "stood": "stand",
    "met": "meet",
    "ate": "eat",
    "eaten": "eat",
    "wrote": "write",
    "written": "write",
    "chose": "choose",
    "chosen": "choose",
    "broke": "break",
    "broken": "break",
    "fell": "fall",
    "fallen": "fall",
    "did": "do",
    "done": "do",
    "had": "have",
    "was": "be",
    "were": "be",
    "been": "be",
    "lent": "lend",
    "won": "win",
    "sold": "sell",
}
INFLECTIONS = (
    ("ies", "y"),
    ("ied", "y"),
    ("ier", "y"),
    ("iest", "y"),
    ("es", ""),
    ("s", ""),
    ("ed", ""),
    ("ed", "e"),
    ("d", ""),
    ("ing", ""),
    ("ing", "e"),
    ("er", ""),
    ("er", "e"),
    ("est", ""),
    ("est", "e"),
)


def _stems(word: str, suffixes) -> list[str]:
    forms = []
    for suffix, repl in suffixes:
        if word.endswith(suffix) and len(word) - len(suffix) >= 2:
            stem = word[: len(word) - len(suffix)] + repl
            forms.append(stem)
            if repl == "" and len(stem) > 2 and stem[-1] == stem[-2]:
                forms.append(stem[:-1])  # stopped -> stop
    return forms


def level_of(word: str, cefr: dict[str, str]) -> str | None:
    """A word's level: the lowest of the word and what it is inflected from.

    "means" counts as "mean" and "found" as "find". A derived "-ly" adverb
    is looked up as its adjective only when the lists don't give the adverb
    itself ("originally" is B2 though "original" is A2).
    """
    forms = [word, *_stems(word, INFLECTIONS)]
    if word in IRREGULAR:
        forms.append(IRREGULAR[word])
    found = [cefr[form] for form in forms if form in cefr]
    if not found:
        found = [cefr[f] for f in _stems(word, (("ily", "y"), ("ly", ""))) if f in cefr]
    return min(found, default=None)


FUNCTION_WORDS = {"of", "with", "to", "up", "a", "the", "for", "on", "in", "at"}

real_read_prompt = common.read_prompt


def words(text: str) -> list[str]:
    # Letters of any Latin-script language ("canción", not "canci" + "n").
    return re.findall(r"[a-z\u00e0-\u024f]+(?:'[a-z\u00e0-\u024f]+)*", text.lower())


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


def screened(words_: list[str], head: str, cefr: dict[str, str]) -> tuple[list, list]:
    """(above-B1 words, words in neither list), the headword's family left out."""
    family = set(leaks(head, " ".join(words_)))
    above, unlisted = set(), set()
    for w in (w.strip("'") for w in words_):
        if w in family or w in FUNCTION_WORDS or len(w) < 3:
            continue
        level = level_of(w, cefr)
        if level is None:
            unlisted.add(w)
        elif level in ABOVE_B1:
            above.add(w)
    return sorted(above), sorted(unlisted)


CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
KANA = re.compile(r"[\u3040-\u30ff]")


def _in_native(field: str, text: str, native: Language) -> bool:
    """Whether ``text`` looks written in ``native`` (a CJK language).

    Japanese sentences always have kana; one without is likely Chinese. A
    translation (``native_text``) may be kanji alone, so it isn't held to it.
    """
    if not CJK.search(text):
        return False
    if native is Language.JAPANESE and field != "native_text" and len(text) > 8:
        return bool(KANA.search(text))
    return True


# Words only one of the two languages uses, to tell English from Spanish text
# ("a", "o" and "no" are both, so they're left out).
STOPWORDS = {
    Language.ENGLISH: {
        "the", "to", "of", "and", "or", "something", "someone", "is", "that",
        "with", "for", "in", "on", "which", "when", "it", "you", "used", "means",
    },
    Language.SPANISH: {
        "el", "la", "los", "las", "un", "una", "de", "que", "y", "algo",
        "alguien", "en", "con", "para", "por", "del", "al", "se", "es", "lo",
    },
}  # fmt: skip


# Vosotros forms and a few words said mostly in Spain (Latin America:
# carro, computadora, jugo, celular, manejar, tomar).
SPAIN_ONLY = (
    r"\bvosotr[oa]s\b|\bos\b|\b\w+(?:áis|éis)\b|\bcoche|\bordenador|\bzumo"
    r"|\bmóvil|\bconduc[ie]r|\bcog(?:e|er|es|ió|í|emos|en|ido)\b|\bvale\b"
)


REGIONS = (
    r"\b(Spain|Spanish-speaking countr|Latin Americ|Mexic|Argentin|Chile|Peru|"
    r"Colombia|Caribbean|Central Americ|España|Latinoam|Méxic)"
)


def written_in(text: str) -> Language | None:
    """English or Spanish, whichever has more of its own small words; else None."""
    counts = Counter()
    for w in words(text):
        for language, stop in STOPWORDS.items():
            counts[language] += w in stop
    counts[Language.SPANISH] += len(re.findall(r"[áéíóúñ¿¡]", text.lower()))
    (top, n), *rest = counts.most_common() or [(None, 0)]
    return top if n and (not rest or n > rest[0][1]) else None


def native_checks(card: dict, native: Language | None, target: Language) -> dict:
    """Bilingual cards: sense alignment, and native-language fields in that language.

    The script test works for natives written in CJK, and for an English and
    Spanish pair by their small words (a rough guess: confusions quote words
    of the other language); for others only the alignment is checked.
    """
    if native is None:
        return {}
    core = card["core_meaning"]
    split = lambda t: [s for s in re.split(r"[;；]", t or "") if s.strip()]
    cjk_native = native in {
        Language.CHINESE_S,
        Language.CHINESE_T,
        Language.JAPANESE,
        Language.KOREAN,
    }
    latin_pair = {native, target} <= set(STOPWORDS)
    hook = card.get("etymology_or_memory")
    fields = {"native_text": core.get("native_text")}
    fields |= {
        f"translation{i}": e.get("translation")
        for i, e in enumerate(card.get("examples", []))
    }
    fields |= {f"confusion{i}": c for i, c in enumerate(card.get("confusions") or [])}
    fields["memory"] = hook
    fields |= {
        f"issue_note{i}": issue.get("note")
        for i, issue in enumerate(card.get("input_issues") or [])
    }
    not_native = []
    if cjk_native:
        not_native = [
            k for k, v in fields.items() if v and not _in_native(k, v, native)
        ]
    elif latin_pair:
        # Spanish where English is wanted, or Chinese (DeepSeek, from the
        # prompt's Chinese examples).
        not_native = [
            k
            for k, v in fields.items()
            if v and (written_in(v) is target or CJK.search(v))
        ]
    target_text = core.get("target_text") or ""
    return {
        # The target-language definition written in the native language.
        "target_native": bool(CJK.search(target_text))
        if cjk_native
        else latin_pair and written_in(target_text) is native,
        "misaligned": len(split(core.get("target_text")))
        != len(split(core.get("native_text"))),
        "not_native": not_native,
        "hook_null": not hook,
    }


def check(
    kind: str,
    card: dict,
    item: dict,
    cefr: dict[str, str] | None,
    native: Language | None = None,
    target: Language = Language.ENGLISH,
) -> dict:
    head = card["lemma"] if kind == "word" else card["phrase"]
    senses = senses_of(kind, card)
    hint = card.get("production_hint") or ""
    ipa = (card.get("pronunciation") or "").strip("/")
    context = (item.get("context") or "").strip()
    rest = [e["sentence"] for e in card.get("examples", []) if e["sentence"] != context]
    rest += card.get("confusions") or []
    rest.append(card.get("etymology_or_memory") or "")
    verb = (
        card.get("part_of_speech") in {"verb", "phrasal verb"}
        if kind == "word"
        else bool(item.get("verb"))
    )
    # A card for an inflected form names its base word ("the plural of child").
    base = re.match(r"the [a-z ]+ of (\w+)", senses[0]) if senses else None
    result = {
        "leaks": [
            w
            for w in leaks(head, " ".join(senses)) + leaks(head, hint)
            if not base or w != base.group(1)
        ],
        "above_b1": [],
        "above_b1_rest": [],
        "unlisted": [],
        "style_bad": any(s[:1].isupper() or s.endswith(".") for s in senses),
        "verb_no_to": sum(not s.startswith("to ") for s in senses)
        if verb and not base and target is Language.ENGLISH
        else 0,
        "senses": len(senses),
        "longest_sense": max((len(words(s)) for s in senses), default=0),
        "ipa_mixed": cefr is not None and ("." in ipa or "əʊ" in ipa or "ɒ" in ipa),
    } | native_checks(card, native, target)
    if target is Language.SPANISH:
        # Cards use Latin American Spanish (the voice is es-US): /s/ for z
        # and c before e or i, never Spain's /θ/, and no vosotros or words
        # mostly said in Spain in the examples and collocations.
        spanish = " ".join(
            [e["sentence"] for e in card.get("examples", [])]
            + (card.get("collocations") or [])
        ).lower()
        result |= {
            "ipa_theta": "θ" in ipa,
            # Confusions naming a country or region (the prompt allows two cases).
            "regional": any(
                re.search(REGIONS, c) for c in card.get("confusions") or []
            ),
            # Between slashes the IPA is phonemic: /b d ɡ/, not [β ð ɣ].
            "ipa_allophone": bool(re.search("[βðɣ]", ipa)),
            "spain_only": re.findall(SPAIN_ONLY, spanish),
            "gender_missing": card.get("part_of_speech") == "noun"
            and not re.search(
                r"masc|fem|\b[mf]\.|\b(el|la)\b",
                (card.get("morphology") or "").lower(),
            ),
        }
    if friend := item.get("false_friend"):
        # A whole word for Latin script ("carpeta" holds "carpet").
        pattern = re.compile(
            rf"\b{re.escape(friend)}\b" if friend.isascii() else re.escape(friend),
            re.IGNORECASE,
        )
        result["friend_missed"] = not any(
            pattern.search(c) for c in card.get("confusions") or []
        )
        result["friend_translated"] = bool(
            pattern.search(card["core_meaning"]["native_text"])
        )
    if cefr is not None:
        main, unlisted = screened(words(" ".join(senses) + " " + hint), head, cefr)
        other, unlisted_rest = screened(words(" ".join(rest)), head, cefr)
        result |= {
            "above_b1": main,
            "above_b1_rest": other,
            "unlisted": sorted(set(unlisted) | set(unlisted_rest)),
        }
    return result


def baseline_reader(base: Path):
    def read(package: str, filename: str) -> str:
        override = base / package.rsplit(".", 1)[1] / filename
        if override.is_file():
            return override.read_text(encoding="utf-8")
        return real_read_prompt(package, filename)

    return read


async def run_once(args, native, target, items, sem, cefr) -> list[dict]:
    shared = {
        "native_language": native,
        "target_language": target,
        "text_model": args.model,
        "text_service": args.text_service(),
        "tts_service": None,
    }
    word_c = WordCollection(None, **shared, image_service=None)
    phrase_c = PhraseCollection(None, **shared)

    async def one(item: dict) -> dict:
        kind, text, context = item["kind"], item["text"], item.get("context")
        out = {**item}
        async with sem:
            collection = word_c if kind == "word" else phrase_c
            raw: list[str] = []
            RAW_ANSWERS.set(raw)
            try:
                cards = await collection.generate_cards(text, context=context)
            except Exception as exc:
                return {**out, "error": str(exc)[:300], "raw": raw}
        dumped = [c.model.model_dump(exclude_none=True) for c in cards]
        return {
            **out,
            "cards": dumped,
            "checks": [
                check(kind, c, item, cefr, None if native is target else native, target)
                for c in dumped
            ],
        }

    return list(await asyncio.gather(*(one(item) for item in items)))


def summarize_native(rows: list[dict], checks: list[dict]) -> None:
    """The bilingual screens of one group."""
    print(
        f"{'':19}target_native={sum(c['target_native'] for c in checks)} "
        f"misaligned={sum(c['misaligned'] for c in checks)} "
        f"not_native={sum(bool(c['not_native']) for c in checks)} "
        f"hook_null={sum(c['hook_null'] for c in checks)}"
    )
    friends = [r for r in rows if r.get("false_friend") and r.get("checks")]
    if friends:
        # Per item: one false friend is enough in any of its records.
        print(
            f"{'':19}false friends: missed="
            f"{sum(all(c['friend_missed'] for c in r['checks']) for r in friends)}"
            f"/{len(friends)} as translation="
            f"{sum(any(c['friend_translated'] for c in r['checks']) for r in friends)}"
        )
    seen = Counter(re.sub(r"\d", "", k) for c in checks for k in c["not_native"])
    if seen:
        print(f"{'':19}not_native: {dict(seen)}")
    if "ipa_theta" in checks[0]:
        print(
            f"{'':19}ipa_theta={sum(c['ipa_theta'] for c in checks)} "
            f"ipa_allophone={sum(c['ipa_allophone'] for c in checks)} "
            f"regional={sum(c['regional'] for c in checks)} "
            f"spain_only={sum(bool(c['spain_only']) for c in checks)} "
            f"{dict(Counter(w for c in checks for w in c['spain_only']))} "
            f"gender_missing={sum(c['gender_missing'] for c in checks)}"
        )


def summarize(name: str, results: list[dict], usage: list[dict]) -> None:
    for group in sorted({r.get("group", "test") for r in results}):
        rows = [r for r in results if r.get("group", "test") == group]
        checks = [c for r in rows for c in r.get("checks", [])]
        n = max(1, len(checks))
        print(
            f"{name:9} {group:8} cards={len(checks):3} "
            f"errors={sum('error' in r for r in rows)} "
            f"leaks={sum(bool(c['leaks']) for c in checks)} "
            f"above_b1={sum(bool(c['above_b1']) for c in checks)} "
            f"above_b1_rest={sum(bool(c['above_b1_rest']) for c in checks)} "
            f"style_bad={sum(c['style_bad'] for c in checks)} "
            f"verb_no_to={sum(c['verb_no_to'] for c in checks)} "
            f"senses_avg={sum(c['senses'] for c in checks) / n:.2f} "
            f"longest_sense_avg={sum(c['longest_sense'] for c in checks) / n:.1f} "
            f"ipa_mixed={sum(c['ipa_mixed'] for c in checks)}"
        )
        if checks and "misaligned" in checks[0]:
            summarize_native(rows, checks)
        # Items with an ``expect_lemma``: the first card's lemma, when it's another.
        expected = [r for r in rows if r.get("expect_lemma") and r.get("cards")]
        if expected:
            wrong = Counter(
                f"{r['text']}→{r['cards'][0]['lemma']}"
                for r in expected
                if r["cards"][0]["lemma"] != r["expect_lemma"]
            )
            print(
                f"{'':19}lemma_wrong={sum(wrong.values())}/{len(expected)}"
                + (f" {dict(wrong)}" if wrong else "")
            )
        for key in ("above_b1", "above_b1_rest", "leaks"):
            seen = Counter(w for c in checks for w in set(c[key]))
            if seen:
                print(f"{'':19}{key}: {dict(seen.most_common())}")
        for r in rows:
            if "error" in r:
                print(f"{'':19}error on {r['text']!r}: {r['error'][:120]}")
    unlisted = Counter(
        w for r in results for c in r.get("checks", []) for w in c["unlisted"]
    )
    if unlisted:
        print(
            f"{name:9} unlisted (in no CEFR list; check by eye): {dict(unlisted.most_common(20))}"
        )
    if usage:
        total = {k: sum(u[k] for u in usage) for k in usage[0]}
        print(
            f"{name:9} usage    calls={len(usage)} prompt={total['prompt']} "
            f"cached={total['cached']} ({total['cached'] / max(1, total['prompt']):.0%}) "
            f"calls_with_cache={sum(u['cached'] > 0 for u in usage)} "
            f"cache_written={total['written']} completion={total['completion']} "
            f"(avg {total['completion'] / len(usage):.0f}) reasoning={total['reasoning']}"
        )


real_acompletion = ai.acompletion
# The model's answers for the item being generated, kept in the output when
# the card fails so the answer's shape can be seen.
RAW_ANSWERS: contextvars.ContextVar[list[str] | None] = contextvars.ContextVar(
    "raw_answers", default=None
)


def _count(obj: object, name: str) -> int:
    return int(getattr(obj, name, None) or 0)


def recording_acompletion(usage: list[dict]):
    """The app's ``acompletion``, recording each call's token usage."""

    async def call(**kwargs):
        response = await real_acompletion(**kwargs)
        if (raw := RAW_ANSWERS.get()) is not None:
            raw.append(response.choices[0].message.content or "")
        u = getattr(response, "usage", None)
        prompt_details = getattr(u, "prompt_tokens_details", None)
        completion_details = getattr(u, "completion_tokens_details", None)
        usage.append(
            {
                "prompt": _count(u, "prompt_tokens"),
                "cached": _count(prompt_details, "cached_tokens"),
                "written": _count(u, "cache_creation_input_tokens"),
                "completion": _count(u, "completion_tokens"),
                "reasoning": _count(completion_details, "reasoning_tokens"),
            }
        )
        return response

    return call


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument(
        "--pair", required=True, help="native:target, e.g. English:English"
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument(
        "--profile", help="text provider saved in settings.json; default: env keys"
    )
    parser.add_argument(
        "--model", help="default: the profile's model, or gemini-3.5-flash-lite"
    )
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument(
        "--cross",
        action="store_true",
        help="only the items marked cross: the fixed subset for other providers",
    )
    args = parser.parse_args()
    args.text_service = LiteLLMTextService
    if args.profile:
        profiles = route_profiles(load_settings(), "text")
        if args.profile not in profiles:
            parser.error(f"no text profile {args.profile!r}; saved: {sorted(profiles)}")
        profile = profiles[args.profile]
        args.model = args.model or profile.model
        args.text_service = lambda: build_text_service(profile)
    args.model = args.model or "gemini/gemini-3.5-flash-lite"

    logger.remove()
    usage: list[dict] = []
    ai.acompletion = recording_acompletion(usage)
    native, target = (Language(part) for part in args.pair.split(":"))
    # English definitions are screened for any native language: simple
    # English helps a bilingual card too, though there it is only a hint.
    cefr = load_cefr() if target is Language.ENGLISH else None
    items = json.loads(args.items.read_text(encoding="utf-8"))["items"]
    if args.cross:
        items = [item for item in items if item.get("cross")]
    args.out.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(args.concurrency)
    variants = [("baseline", baseline_reader(args.baseline))] if args.baseline else []
    variants.append(("new", real_read_prompt))
    results: dict[str, list[dict]] = {}
    usage_of: dict[str, list[dict]] = {}
    for name, reader in variants:
        common.read_prompt = reader
        results[name] = []
        usage.clear()
        for run in range(args.runs):
            got = await run_once(args, native, target, items, sem, cefr)
            (args.out / f"{name}-{run}.json").write_text(
                json.dumps(got, ensure_ascii=False, indent=1), encoding="utf-8"
            )
            results[name] += got
        usage_of[name] = list(usage)
    common.read_prompt = real_read_prompt
    for name, got in results.items():
        summarize(name, got, usage_of[name])


if __name__ == "__main__":
    asyncio.run(main())
