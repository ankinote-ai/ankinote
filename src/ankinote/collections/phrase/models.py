"""Phrase / idiom / sentence card data models for Anki V2."""

from dataclasses import dataclass

from pydantic import BaseModel, Field, field_validator, model_validator

from ankinote.collections.common import (
    WORD_ISSUE_KINDS,
    InputIssue,
    InputIssues,
    NoteTexts,
    only_kinds,
)
from ankinote.collections.editing import Form, Lines, Rows, Text


class Sense(BaseModel):
    """A compact sense summary used to build learning-oriented cards."""

    target_text: str
    native_text: str


class Example(BaseModel):
    """A high-value example sentence with a concise explanation."""

    sentence: str
    translation: str
    highlights: list[str] = Field(default_factory=list)


class PhraseModel(BaseModel):
    """Structured phrase/idiom model for AI generation.

    Mirrors WordModel's structure: core meaning + supporting meanings,
    example highlights list, usage pattern, production hint, confusions,
    and etymology/memory hook.
    """

    phrase: str
    difficulty: str
    core_meaning: Sense
    supporting_meanings: list[Sense] = Field(default_factory=list, max_length=2)
    examples: list[Example] = Field(default_factory=list, min_length=1, max_length=3)
    usage_pattern: str | None = None
    production_hint: str | None = None
    confusions: NoteTexts = Field(default_factory=list, max_length=2)
    etymology_or_memory: str | None = None
    associations: list[str] = Field(default_factory=list, max_length=5)
    # Problems with the input the model reported; never stored on the note.
    input_issues: InputIssues = Field(default_factory=list)

    @field_validator("input_issues")
    @classmethod
    def _asked_kinds(cls, issues: list[InputIssue]) -> list[InputIssue]:
        return only_kinds(issues, WORD_ISSUE_KINDS)

    @model_validator(mode="after")
    def validate_content(self) -> PhraseModel:
        """Ensure the core sense is not duplicated in supporting meanings."""
        normalized_core = (
            self.core_meaning.target_text.strip(),
            self.core_meaning.native_text.strip(),
        )
        supporting_pairs = {
            (sense.target_text.strip(), sense.native_text.strip())
            for sense in self.supporting_meanings
        }
        if normalized_core in supporting_pairs:
            msg = "supporting_meanings must not duplicate core_meaning"
            raise ValueError(msg)
        return self


# What a user may change before saving, in the order the card shows it.
EDIT_FORM: Form = (
    Text("difficulty"),
    Text("core_meaning.target_text", multiline=True),
    Text("core_meaning.native_text"),
    Text("usage_pattern", multiline=True),
    Rows("examples", ("sentence", "translation")),
    Rows("supporting_meanings", ("target_text", "native_text")),
    Lines("confusions"),
    Text("etymology_or_memory", multiline=True),
    Lines("associations"),
    Text("production_hint", multiline=True),
)


class MonolingualSense(BaseModel):
    """A sense explained in simple target-language text, with no translation."""

    definition: str


class MonolingualExample(BaseModel):
    """An example sentence, with no translation."""

    sentence: str
    highlights: list[str] = Field(default_factory=list)


class MonolingualPhraseModel(BaseModel):
    """A phrase card explained in the target language itself.

    Fills the same note fields as ``PhraseModel``.
    """

    phrase: str
    difficulty: str
    core_meaning: MonolingualSense
    supporting_meanings: list[MonolingualSense] = Field(
        default_factory=list, max_length=2
    )
    examples: list[MonolingualExample] = Field(
        default_factory=list, min_length=1, max_length=3
    )
    usage_pattern: str | None = None
    production_hint: str | None = None
    confusions: NoteTexts = Field(default_factory=list, max_length=2)
    etymology_or_memory: str | None = None
    associations: list[str] = Field(default_factory=list, max_length=5)
    # Problems with the input the model reported; never stored on the note.
    input_issues: InputIssues = Field(default_factory=list)

    @field_validator("input_issues")
    @classmethod
    def _asked_kinds(cls, issues: list[InputIssue]) -> list[InputIssue]:
        return only_kinds(issues, WORD_ISSUE_KINDS)

    @model_validator(mode="after")
    def validate_content(self) -> MonolingualPhraseModel:
        """Ensure the core sense is not duplicated in supporting meanings."""
        core = self.core_meaning.definition.strip()
        if core in {sense.definition.strip() for sense in self.supporting_meanings}:
            msg = "supporting_meanings must not duplicate core_meaning"
            raise ValueError(msg)
        return self


MONOLINGUAL_EDIT_FORM: Form = (
    Text("difficulty"),
    Text("core_meaning.definition", multiline=True),
    Text("usage_pattern", multiline=True),
    Rows("examples", ("sentence",)),
    Rows("supporting_meanings", ("definition",)),
    Lines("confusions"),
    Text("etymology_or_memory", multiline=True),
    Lines("associations"),
    Text("production_hint", multiline=True),
)


@dataclass
class PhraseNoteType:
    """Anki note fields for the phrase V2 note type."""

    phrase: str
    pron_audio: str
    difficulty: str
    core_meaning: str
    sense_notes: str
    translations: str
    examples: str
    example_audio_refs: str
    usage_pattern: str
    confusions: str
    etymology_or_memory: str
    associations: str
    production_hint: str
    user_notes: str
    target_language: str
