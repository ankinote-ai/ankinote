"""List the senses of a word or phrase before its card is made.

A word typed on its own may have several parts of speech and senses; a card
covering them all asks the learner for several meanings at once, and its
examples and picture follow only the first. One short call to the main
model lists them instead, each with a short gloss and whether a card made
without asking would cover it (``pick``); the learner chooses, and the card
is then made for exactly those senses (``ChosenSense``).

The answer is checked against the limits a card can hold: at most
``MAX_PARTS`` parts of speech with ``MAX_SENSES`` senses each, the senses of
one part of speech together, and no more picks than a card takes
(``MAX_PICKS``); at least one sense is picked.
"""

import json
from dataclasses import dataclass
from typing import Any, Literal, cast

from loguru import logger

from ankinote.collections.common import loads_model_json, read_prompt, with_as_typed
from ankinote.consts import Language, is_monolingual, target_language_line
from ankinote.services.ai import DISABLE_REASONING, TextGenerationService

_PACKAGE = "ankinote.senses"

type Kind = Literal["word", "phrase"]

# Parts of speech a word's list may have, senses per part of speech (per
# phrase), and how many a card takes: a word's `core_meaning` holds up to
# three senses per part of speech, a phrase's a core and two supporting ones.
MAX_PARTS = 3
MAX_SENSES = 4
MAX_PICKS = 3
_GLOSS_LIMIT = 80


class BadAnswer(RuntimeError):
    """The model's answer can't be read as a list of senses."""


@dataclass(frozen=True)
class ListedSense:
    """One sense: its gloss, a word's part of speech, and whether it's picked."""

    gloss: str
    part_of_speech: str | None
    pick: bool


@dataclass(frozen=True)
class SenseList:
    """What the model listed: the lemma it read, and its senses in order.

    Empty when the input isn't one word or phrase (several, a sentence…):
    the card is then made as usual, which reports the problem.
    """

    lemma: str
    senses: list[ListedSense]


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _entries(loaded: object) -> tuple[str, list[Any]]:
    """The lemma and the raw senses of an answer; a bare list has no lemma."""
    if isinstance(loaded, list):
        return "", cast(list[Any], loaded)
    if not isinstance(loaded, dict):
        raise BadAnswer(f"expected an object, got {type(loaded).__name__}")
    data = cast(dict[str, Any], loaded)
    senses = data.get("senses") or []
    if not isinstance(senses, list):
        raise BadAnswer(f"expected a list of senses, got {type(senses).__name__}")
    return _text(data.get("lemma")), cast(list[Any], senses)


def settle(loaded: object, kind: Kind) -> SenseList:
    """The model's answer within the limits a card can hold.

    A malformed sense (no gloss) or a repeated one is dropped. A word's
    senses are grouped by part of speech in the order the parts first come;
    parts past ``MAX_PARTS`` and senses past ``MAX_SENSES`` (per part of
    speech, or per phrase) are left out. Picks past ``MAX_PICKS`` (per part
    of speech, or per phrase) are unpicked; with none picked, the first is.
    """
    lemma, raw = _entries(loaded)
    groups: dict[str | None, list[ListedSense]] = {}
    seen: set[tuple[str | None, str]] = set()
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        item = cast(dict[str, Any], entry)
        gloss = _text(item.get("gloss"))[:_GLOSS_LIMIT]
        part = (
            (_text(item.get("part_of_speech")).lower() or "other")
            if kind == "word"
            else None
        )
        if not gloss or (part, gloss.casefold()) in seen:
            continue
        seen.add((part, gloss.casefold()))
        if part not in groups and len(groups) >= MAX_PARTS:
            continue
        group = groups.setdefault(part, [])
        if len(group) < MAX_SENSES:
            group.append(ListedSense(gloss, part, item.get("pick") is True))
    senses = []
    for group in groups.values():
        picked = 0
        for sense in group:
            pick = sense.pick and picked < MAX_PICKS
            picked += pick
            senses.append(ListedSense(sense.gloss, sense.part_of_speech, pick))
    if senses and not any(s.pick for s in senses):
        senses[0] = ListedSense(senses[0].gloss, senses[0].part_of_speech, True)
    return SenseList(lemma, senses)


def _parsed(content: str) -> object:
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = stripped.split("\n", 1)[1] if "\n" in stripped else ""
        stripped = stripped.rsplit("```", 1)[0]
    try:
        return loads_model_json(stripped)
    except json.JSONDecodeError as exc:
        raise BadAnswer(f"AI returned invalid JSON: {exc}") from exc


async def list_senses(
    text: str,
    kind: Kind,
    *,
    target: Language,
    native: Language,
    text_service: TextGenerationService,
    model: str,
    as_typed: bool = False,
) -> SenseList:
    """The senses of the word or phrase ``text``, for the learner to choose.

    Glosses are in the native language, or in simple target-language words
    for a monolingual pair (English → English).

    :raises BadAnswer: the answer isn't JSON holding a list of senses.
    """
    gloss = target if is_monolingual(native, target) else native
    gloss_line = f"Gloss language: {gloss.value}"
    if gloss == target:
        gloss_line += " (simple words a learner knows)"
    label = "Word" if kind == "word" else "Phrase"
    user = f"{label}: {text}\n{target_language_line(target)}\n{gloss_line}"
    user = with_as_typed(user, as_typed)
    content = await text_service.generate_text(
        model=model,
        messages=[
            {"role": "system", "content": read_prompt(_PACKAGE, f"{kind}.md")},
            {"role": "user", "content": user},
        ],
        temperature=0.2,
        reasoning_effort=DISABLE_REASONING,
    )
    logger.debug(content)
    listed = settle(_parsed(content), kind)
    logger.info(f"Listed {len(listed.senses)} sense(s) of {kind} {text!r}")
    return listed
