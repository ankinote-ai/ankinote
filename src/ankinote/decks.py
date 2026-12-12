"""The decks cards go into: ``<root>::Words`` and the rest.

The root is the learner's setting (``Settings.deck_root``). Installs from
before the setting keep ``AINote``; new ones start with ``AnkiNote``.
"""

from typing import Literal

DEFAULT_ROOT = "AnkiNote"
LEGACY_ROOT = "AINote"

DeckKind = Literal["word", "phrase", "sentence", "stem"]

_SUBDECKS: dict[DeckKind, str] = {
    "word": "Words",
    "phrase": "Phrases",
    "sentence": "Sentences",
    "stem": "Knowledge",
}

# Before STEM cards were renamed Knowledge, they went into ``<root>::STEM``.
_KNOWLEDGE_BEFORE = "STEM"


class InvalidDeckRoot(ValueError):
    """A top-level deck name that can't be used; ``reason`` says why."""

    def __init__(self, reason: Literal["empty", "nested"]) -> None:
        super().__init__(reason)
        self.reason = reason


def clean_root(name: str) -> str:
    """``name`` trimmed, as a top-level deck name.

    :raises InvalidDeckRoot: ``empty``, or ``nested`` for a name with ``::``
        (one level only: no nesting under the learner's own decks).
    """
    name = name.strip()
    if not name:
        raise InvalidDeckRoot("empty")
    if "::" in name:
        raise InvalidDeckRoot("nested")
    return name


def deck_for(root: str, kind: DeckKind) -> str:
    """The deck ``kind`` cards go into under ``root``."""
    return f"{root}::{_SUBDECKS[kind]}"


def stray_deck(deck_name: str) -> str | None:
    """Where an older CLI puts the cards meant for ``deck_name``.

    Versions before the setting always add into ``AINote::<subdeck>``, also
    after the learner renamed the top-level deck. ``None`` when ``deck_name``
    is not one of ours, or is already under ``AINote`` (in any case).
    """
    root, sep, sub = deck_name.partition("::")
    if not sep or sub not in _SUBDECKS.values():
        return None
    if root.casefold() == LEGACY_ROOT.casefold():
        return None
    if sub == _SUBDECKS["stem"]:
        sub = _KNOWLEDGE_BEFORE
    return f"{LEGACY_ROOT}::{sub}"


def knowledge_deck_before(deck_name: str) -> str | None:
    """The deck older releases put ``deck_name``'s knowledge cards into.

    ``<root>::STEM`` for ``<root>::Knowledge``; ``None`` for any other deck.
    """
    root, sep, sub = deck_name.partition("::")
    if not sep or sub != _SUBDECKS["stem"]:
        return None
    return f"{root}::{_KNOWLEDGE_BEFORE}"


def subdecks(root: str) -> list[str]:
    """Every deck cards go into under ``root``."""
    return [deck_for(root, kind) for kind in _SUBDECKS]
