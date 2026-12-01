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
    "stem": "STEM",
}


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
