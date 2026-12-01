"""Turn the words a learner marked in a text into items to make cards for.

The learner taps the words they don't know; one call to the main model says
what each mark should be learned as: the word, or the expression it is part
of in that sentence (a mark on "buying" in "nobody was buying it" gives the
phrase "buy it"; marks on "talk" and "into" give one "talk someone into
something"). The learner checks the list before any card is made.

The answer is checked against the marks: an unknown id is dropped, a mark
the model left out (or an item left without one) comes back as the word
as written, so every mark is in exactly one item.
"""

import json
from dataclasses import dataclass
from typing import Any, Literal, cast

from loguru import logger
from pydantic import BaseModel, Field, ValidationError, field_validator

from ankinote.collections.common import loads_model_json, read_prompt
from ankinote.consts import Language, is_monolingual, target_language_line
from ankinote.services.ai import DISABLE_REASONING, TextGenerationService

_PACKAGE = "ankinote.reading"

type ItemKind = Literal["word", "phrase"]


class BadAnswer(RuntimeError):
    """The model's answer can't be read as a list of items."""


@dataclass(frozen=True)
class Mark:
    """A marked word: its id, and where it is in its sentence."""

    id: int
    start: int
    end: int


@dataclass(frozen=True)
class MarkedSentence:
    text: str
    marks: list[Mark]


class Item(BaseModel):
    """One thing to learn: what the card is made for, and from which marks."""

    text: str = Field(min_length=1)
    kind: ItemKind
    marks: list[int]
    sentence: int
    gloss: str = ""

    @field_validator("kind", mode="before")
    @classmethod
    def _lower(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("gloss", mode="before")
    @classmethod
    def _null_gloss(cls, value: object) -> object:
        return "" if value is None else value


def render(sentences: list[MarkedSentence]) -> str:
    """The sentences as the prompt reads them: numbered, marks as ``⟦id:word⟧``."""
    lines = []
    for number, sentence in enumerate(sentences, start=1):
        text, cursor, parts = sentence.text, 0, []
        for mark in sorted(sentence.marks, key=lambda m: m.start):
            parts += [
                text[cursor : mark.start],
                f"⟦{mark.id}:{text[mark.start : mark.end]}⟧",
            ]
            cursor = mark.end
        parts.append(text[cursor:])
        lines.append(f"{number}: {''.join(parts)}")
    return "\n".join(lines)


def _parsed(content: str) -> list[Any]:
    stripped = content.strip()
    if stripped.startswith("```"):
        stripped = stripped.split("\n", 1)[1] if "\n" in stripped else ""
        stripped = stripped.rsplit("```", 1)[0]
    data = loads_model_json(stripped)
    if isinstance(data, dict):
        data = cast(dict[str, Any], data).get("items", [])
    if not isinstance(data, list):
        raise BadAnswer(f"expected a list of items, got {type(data).__name__}")
    return cast(list[Any], data)


def _as_written(place: tuple[int, MarkedSentence, Mark]) -> str:
    _, sentence, mark = place
    return sentence.text[mark.start : mark.end]


def _bases(entry: Any, item: Item) -> dict[int, str]:
    """Each of the item's marks with the dictionary form the model gave it.

    Empty when the answer has no usable ``base`` (one string per mark).
    """
    raw = entry.get("base") if isinstance(entry, dict) else None
    if not isinstance(raw, list) or len(raw) != len(item.marks):
        return {}
    pairs = zip(item.marks, cast(list[Any], raw), strict=True)
    return {m: b.strip() for m, b in pairs if isinstance(b, str) and b.strip()}


def settle(raw: list[Any], sentences: list[MarkedSentence]) -> list[Item]:
    """The model's items, made to cover each mark exactly once.

    A malformed item or an unknown mark id is dropped; a mark claimed twice
    stays with the first item; an item left with no marks goes; a mark no
    item covers becomes a word item of its own, as written.

    An item must hold the dictionary form (``base``) of each word it covers:
    "look forward to doing something" for a mark on "seeing" is a frame
    around the word, not its item. A mark whose base the text lacks leaves
    the item and becomes that base word; the item keeps the marks it holds.
    An answer whose every base is the word as written gave no dictionary
    forms (gemini-3.5-flash-lite: "going" for "go out"), so its bases free
    nothing. One expression given once per mark in a sentence comes back
    together.
    """
    where = {
        mark.id: (number, sentence, mark)
        for number, sentence in enumerate(sentences, start=1)
        for mark in sentence.marks
    }
    order = {mark_id: i for i, mark_id in enumerate(where)}
    parsed: list[tuple[Item, dict[int, str]]] = []
    for entry in raw:
        try:
            item = Item.model_validate(entry)
        except ValidationError as exc:
            logger.warning(f"Ignoring a malformed item {entry!r}: {exc}")
            continue
        parsed.append((item, _bases(entry, item)))
    if not _gives_dictionary_forms(parsed, where):
        parsed = [(item, {}) for item, _ in parsed]
    found: list[Item] = []
    taken: set[int] = set()
    for item, bases in parsed:
        marks = [m for m in dict.fromkeys(item.marks) if m in where and m not in taken]
        taken.update(marks)
        found += _held_and_freed(item.model_copy(update={"marks": marks}), bases)
    found += [
        Item(text=_as_written(place), kind="word", marks=[mark_id], sentence=0)
        for mark_id, place in where.items()
        if mark_id not in taken
    ]
    items: list[Item] = []
    for item in found:
        # The sentence follows the marks, whatever number the model gave.
        number = where[item.marks[0]][0]
        same = next(
            (
                k
                for k in items
                if k.sentence == number and k.text.casefold() == item.text.casefold()
            ),
            None,
        )
        if same:
            same.marks = sorted([*same.marks, *item.marks], key=order.__getitem__)
        else:
            items.append(item.model_copy(update={"sentence": number}))
    return sorted(items, key=lambda item: order[item.marks[0]])


def _gives_dictionary_forms(
    parsed: list[tuple[Item, dict[int, str]]],
    where: dict[int, tuple[int, MarkedSentence, Mark]],
) -> bool:
    """Whether some base differs from its word as written, so bases can judge items."""
    return any(
        base.casefold() != _as_written(where[m]).casefold()
        for _, bases in parsed
        for m, base in bases.items()
        if m in where
    )


def _held_and_freed(item: Item, bases: dict[int, str]) -> list[Item]:
    """The item with the marks its text holds, and a base word for each other."""
    text = item.text.casefold()
    freed = [m for m in item.marks if m in bases and bases[m].casefold() not in text]
    if freed:
        logger.info(f"{item.text!r} lacks the marked {[bases[m] for m in freed]}")
    held = [m for m in item.marks if m not in freed]
    out = [item.model_copy(update={"marks": held})] if held else []
    return out + [
        Item(text=bases[m], kind="word", marks=[m], sentence=0) for m in freed
    ]


async def sort_marks(
    sentences: list[MarkedSentence],
    *,
    target: Language,
    native: Language,
    text_service: TextGenerationService,
    model: str,
) -> list[Item]:
    """What to learn from the marks in ``sentences``, one item per card.

    :raises BadAnswer: the model's answer isn't a JSON list of items.
    """
    gloss = target if is_monolingual(native, target) else native
    gloss_line = f"Gloss language: {gloss.value}"
    if gloss == target:
        gloss_line += " (simple words a learner knows)"
    user = f"{target_language_line(target)}\n{gloss_line}\n\n{render(sentences)}"
    content = await text_service.generate_text(
        model=model,
        messages=[
            {"role": "system", "content": read_prompt(_PACKAGE, "sort.md")},
            {"role": "user", "content": user},
        ],
        temperature=0.2,
        reasoning_effort=DISABLE_REASONING,
    )
    logger.debug(content)
    try:
        raw = _parsed(content)
    except json.JSONDecodeError as exc:
        raise BadAnswer(f"AI returned invalid JSON: {exc}") from exc
    return settle(raw, sentences)
