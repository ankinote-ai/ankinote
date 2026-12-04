"""Turn the words a learner marked in a text into items to make cards for.

The learner taps the words they don't know; one call to the main model says
what each mark should be learned as: the word, or the expression it is part
of in that sentence (a mark on "buying" in "nobody was buying it" gives the
phrase "buy it"; marks on "talk" and "into" give one "talk someone into
something"). The learner checks the list before any card is made.

The model answers once per mark, and the answers are checked against the
marks: one for no free mark is dropped, a mark left without one comes back
as the word as written, and marks of a sentence with the same item make one
item, so every mark is in exactly one item.
"""

import json
import unicodedata
from dataclasses import dataclass
from typing import Any, Literal, cast

from loguru import logger
from pydantic import BaseModel, Field, ValidationError, field_validator

from ankinote.collections.common import loads_model_json, read_prompt
from ankinote.consts import Language, is_monolingual, target_language_line
from ankinote.services.ai import DISABLE_REASONING, TextGenerationService

_PACKAGE = "ankinote.reading"

# The sort prompt per target language: its examples and object slots
# (someone/something, alguien/algo) are the target's own.
PROMPTS: dict[Language, str] = {
    Language.ENGLISH: "english.md",
    Language.SPANISH: "spanish.md",
}

type ItemKind = Literal["word", "phrase"]

# Per target: the pronouns a learner may mark in a pronominal verb ("me" in
# "no me acuerdo" is part of "acordarse"). An item holds such a mark when it
# has a pronominal verb (-rse) in it.
REFLEXIVE_PRONOUNS: dict[Language, frozenset[str]] = {
    Language.SPANISH: frozenset({"me", "te", "se", "nos", "os"}),
}


class BadAnswer(RuntimeError):
    """The model's answer can't be read as a list of answers per mark."""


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


class Answer(BaseModel):
    """The model's answer for one mark."""

    id: int
    word: str = ""
    base: str = ""
    item: str = Field(min_length=1)
    gloss: str = ""

    @field_validator("word", "base", "item", "gloss", mode="before")
    @classmethod
    def _text(cls, value: object) -> object:
        if value is None:
            return ""
        return value.strip() if isinstance(value, str) else value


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
        data = cast(dict[str, Any], data).get("marks", [])
    if not isinstance(data, list):
        raise BadAnswer(f"expected a list of marks, got {type(data).__name__}")
    return cast(list[Any], data)


type Place = tuple[int, MarkedSentence, Mark]


def _as_written(place: Place) -> str:
    _, sentence, mark = place
    return sentence.text[mark.start : mark.end]


def _folded(text: str) -> str:
    """Lower case without accents: "olvidársele" holds "olvidar"."""
    decomposed = unicodedata.normalize("NFD", text.casefold())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def _holds(item: str, base: str, written: str, pronouns: frozenset[str]) -> bool:
    """Whether an item has the marked word in it, as written or as its base."""
    folded = _folded(item)
    if _folded(base) in folded or _folded(written) in folded:
        return True
    return _folded(written) in pronouns and any(
        "rse" in word for word in folded.split()
    )


def _kind(text: str) -> ItemKind:
    return "phrase" if len(text.split()) > 1 else "word"


def _mark_of(answer: Answer, where: dict[int, Place], taken: set[int]) -> int | None:
    """The free mark an answer is about: its id, unless its word says otherwise.

    Models miscount ids (claude-haiku-5-5 gave the items of a sentence each
    the next mark's id), so an answer whose word isn't written at its id goes
    to the free mark written that way nearest its id.
    """
    free = [m for m in where if m not in taken]
    word = answer.word.casefold()
    if not word:
        return answer.id if answer.id in free else None
    if answer.id in free and _as_written(where[answer.id]).casefold() == word:
        return answer.id
    same = [m for m in free if _as_written(where[m]).casefold() == word]
    return min(same, key=lambda m: abs(m - answer.id)) if same else None


def settle(
    raw: list[Any],
    sentences: list[MarkedSentence],
    *,
    pronouns: frozenset[str] = frozenset(),
) -> list[Item]:
    """The model's answers as items to learn, each mark in exactly one.

    Each answer names a mark (``id`` and the ``word`` written there), its
    dictionary form (``base``), the ``item`` it belongs to and a ``gloss``.
    A malformed answer, or one naming no free mark, is dropped; a mark no
    answer covers becomes a word item of its own, as written. Marks of one
    sentence with the same item make one item.

    An item must hold the word marked, as written or in its dictionary form
    ("broken" holds a mark on "broken" whose base is "break"): "look forward
    to doing something" for a mark on "seeing" is a frame around the word,
    not its item, so that mark becomes "see" (with no gloss). An answer
    whose every base is the word as written gave no dictionary forms
    (gemini-3.5-flash-lite: "going" for "go out"), so its bases free nothing.
    Accents don't count ("olvidársele" holds "olvidar"), and a mark on one
    of ``pronouns`` is held by a pronominal verb ("me" by "acordarse").
    """
    where = {
        mark.id: (number, sentence, mark)
        for number, sentence in enumerate(sentences, start=1)
        for mark in sentence.marks
    }
    order = {mark_id: i for i, mark_id in enumerate(where)}
    answers: list[tuple[int, Answer]] = []
    taken: set[int] = set()
    for entry in raw:
        try:
            answer = Answer.model_validate(entry)
        except ValidationError as exc:
            logger.warning(f"Ignoring a malformed answer {entry!r}: {exc}")
            continue
        mark_id = _mark_of(answer, where, taken)
        if mark_id is None:
            logger.warning(f"Ignoring an answer for no free mark: {entry!r}")
            continue
        if mark_id != answer.id:
            logger.info(f"Answer for mark {answer.id} is mark {mark_id}'s")
        taken.add(mark_id)
        answers.append((mark_id, answer))
    judge = any(
        _folded(answer.base) != _folded(_as_written(where[m]))
        for m, answer in answers
        if answer.base
    )
    items: list[Item] = []
    for mark_id, answer in answers:
        text, gloss = answer.item, answer.gloss
        written = _as_written(where[mark_id])
        if judge and answer.base and not _holds(text, answer.base, written, pronouns):
            logger.info(f"{text!r} lacks the marked {answer.base!r}")
            text, gloss = answer.base, ""
        _add(items, text, mark_id, where[mark_id][0], gloss, order)
    for mark_id, place in where.items():
        if mark_id not in taken:
            _add(items, _as_written(place), mark_id, place[0], "", order)
    return sorted(items, key=lambda item: order[item.marks[0]])


def _add(
    items: list[Item],
    text: str,
    mark_id: int,
    sentence: int,
    gloss: str,
    order: dict[int, int],
) -> None:
    """Add a mark's item, joining an item of its sentence with the same text."""
    for item in items:
        if item.sentence == sentence and item.text.casefold() == text.casefold():
            item.marks = sorted([*item.marks, mark_id], key=order.__getitem__)
            item.gloss = item.gloss or gloss
            return
    items.append(
        Item(
            text=text, kind=_kind(text), marks=[mark_id], sentence=sentence, gloss=gloss
        )
    )


async def sort_marks(
    sentences: list[MarkedSentence],
    *,
    target: Language,
    native: Language,
    text_service: TextGenerationService,
    model: str,
) -> list[Item]:
    """What to learn from the marks in ``sentences``, one item per card.

    :raises BadAnswer: the model's answer isn't a JSON list of answers per mark.
    """
    gloss = target if is_monolingual(native, target) else native
    gloss_line = f"Gloss language: {gloss.value}"
    if gloss == target:
        gloss_line += " (simple words a learner knows)"
    user = f"{target_language_line(target)}\n{gloss_line}\n\n{render(sentences)}"
    content = await text_service.generate_text(
        model=model,
        messages=[
            {"role": "system", "content": read_prompt(_PACKAGE, PROMPTS[target])},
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
    pronouns = REFLEXIVE_PRONOUNS.get(target, frozenset())
    return settle(raw, sentences, pronouns=pronouns)
