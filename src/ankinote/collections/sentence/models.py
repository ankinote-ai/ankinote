"""Sentence card data models for Anki."""

from dataclasses import dataclass

from pydantic import BaseModel, Field, field_validator

from ankinote.collections.common import (
    SENTENCE_ISSUE_KINDS,
    InputIssue,
    InputIssues,
    only_kinds,
)
from ankinote.collections.editing import Form, Lines, Rows, Text


class PhraseModel(BaseModel):
    """Structured phrase model for AI generation.

    The phrase collection is for translation-style cards:
    front shows the native language phrase, back shows the target language.
    """

    phrase: str
    translation: str
    example: str


class SentenceModel(BaseModel):
    """Structured sentence model for AI generation.

    The sentence collection is for production-style cards. The learner submits
    a target-language sentence; the front shows its native-language translation
    and the back shows the target-language sentence with learning notes.
    """

    target_sentence: str
    native_sentence: str
    notes: list[str] = []
    phrases: list[PhraseModel] = []
    # Problems with the input the model reported; never stored on the note.
    input_issues: InputIssues = Field(default_factory=list)

    @field_validator("input_issues")
    @classmethod
    def _asked_kinds(cls, issues: list[InputIssue]) -> list[InputIssue]:
        return only_kinds(issues, SENTENCE_ISSUE_KINDS)


# What a user may change before saving, in the order the card shows it.
EDIT_FORM: Form = (
    Text("native_sentence", multiline=True),
    Rows("phrases", ("phrase", "translation", "example")),
    Lines("notes"),
)


@dataclass
class SentenceNoteType:
    """Anki note type for sentence cards (all string fields)."""

    target_sentence: str
    native_sentence: str
    pron_audio: str
    notes: str
    phrases: str
    user_notes: str
    target_language: str
