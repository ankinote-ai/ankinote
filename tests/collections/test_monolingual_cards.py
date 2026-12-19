"""Monolingual word and phrase cards (#4): English explained in English.

A separate prompt and data model make the card; it fills the existing note
fields, so note types, templates and decks don't change. Contract:
docs/plans/monolingual-cards.md.
"""

import copy
import dataclasses
import io
import json
import re
from collections.abc import Sequence
from types import SimpleNamespace
from typing import Any, cast

import pytest
from PIL import Image
from pydantic import ValidationError

from ankinote import consts
from ankinote.card_render import render_card
from ankinote.collections.editing import describe, revise
from ankinote.collections.phrase import models as phrase_models
from ankinote.collections.phrase.collection import PhraseCollection
from ankinote.collections.word import models as word_models
from ankinote.collections.word.collection import WordCardData, WordCollection
from ankinote.collections.word.generator import WordMediaFiles
from ankinote.consts import MONOLINGUAL_TARGETS, Language
from ankinote.services.ai import (
    ImageGenerationService,
    TextGenerationService,
    TextMessage,
)
from ankinote.services.anki import AnkiCollectionClient
from ankinote.utils.img import to_jpeg

EN = Language.ENGLISH

UBIQUITOUS: dict[str, Any] = {
    "lemma": "ubiquitous",
    "part_of_speech": "adjective",
    "pronunciation": "/juːˈbɪkwɪtəs/",
    "difficulty": "C1",
    "morphology": None,
    "core_meaning": {
        "definition": "found in very many places; seen almost everywhere",
        "is_visualizable": False,
        "image_prompt": None,
    },
    "examples": [
        {
            "sentence": "Phones are ubiquitous these days.",
            "highlights": ["ubiquitous"],
        }
    ],
    "collocations": ["ubiquitous presence"],
    "confusions": ["common: normal and usual, not about being in many places"],
    "etymology_or_memory": "Think of something you see on every street.",
}

BORROW: dict[str, Any] = {
    "lemma": "borrow",
    "part_of_speech": "verb",
    "pronunciation": "/ˈbɒrəʊ/",
    "difficulty": "A2",
    "morphology": "borrowed, borrowing",
    "core_meaning": {
        "definition": "to take something from someone and give it back later",
        "is_visualizable": True,
        "image_prompt": "A girl handing a red umbrella to her friend at a door",
    },
    "examples": [
        {"sentence": "Can I borrow your pen?", "highlights": ["borrow"]},
        {"sentence": "She borrowed money from her brother.", "highlights": []},
    ],
    "collocations": ["borrow money", "borrow from someone"],
    "confusions": [],
    "etymology_or_memory": None,
}

COME_ACROSS: dict[str, Any] = {
    "phrase": "come across",
    "difficulty": "B1",
    "core_meaning": {"definition": "to find or meet something by chance"},
    "supporting_meanings": [{"definition": "to seem a certain way to other people"}],
    "examples": [
        {
            "sentence": "I came across an old photo in a drawer.",
            "highlights": ["came across"],
        }
    ],
    "usage_pattern": "come across + something / someone",
    "production_hint": "find by chance, without looking for it",
    "confusions": [],
    "etymology_or_memory": None,
    "associations": ["run into", "stumble upon"],
}

# What the bilingual prompts answer, for checking they're left alone.
MOON: dict[str, Any] = {
    "lemma": "moon",
    "part_of_speech": "noun",
    "pronunciation": "/muːn/",
    "difficulty": "A1",
    "core_meaning": {"target_text": "the natural satellite", "native_text": "月亮"},
    "examples": [
        {
            "sentence": "The moon is bright.",
            "translation": "月亮很亮。",
            "highlights": [],
        }
    ],
}

# The bilingual output contract; a monolingual prompt never asks for it.
BILINGUAL_KEYS = ('"native_text"', '"translation"')


class FakeText:
    """Answer every request with ``answer``; keep the messages sent."""

    def __init__(self, answer: object) -> None:
        self.answer = answer if isinstance(answer, str) else json.dumps(answer)
        self.calls: list[Sequence[TextMessage]] = []

    async def generate_text(
        self,
        *,
        model: str,
        messages: Sequence[TextMessage],
        temperature: float | None = None,
        reasoning_effort: str | None = None,
    ) -> str:
        self.calls.append(messages)
        return self.answer

    @property
    def system(self) -> str:
        return str(self.calls[-1][0]["content"])

    @property
    def user(self) -> str:
        return str(self.calls[-1][-1]["content"])


class FakeSpeech:
    def __init__(self) -> None:
        self.spoken: list[str] = []

    async def synthesize(self, text: str) -> bytes:
        self.spoken.append(text)
        return f"mp3:{text}".encode()

    async def warmup(self) -> None: ...

    def clear_cache(self) -> None: ...


def _png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), (200, 30, 30)).save(buffer, format="PNG")
    return buffer.getvalue()


_PNG = _png()


class FakeImages:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    async def generate_image(self, *, prompt: str) -> bytes:
        self.prompts.append(prompt)
        return _PNG


class RecordingNotes:
    def __init__(self) -> None:
        self.added: list[dict[str, Any]] = []

    async def find(
        self,
        deck_name: str,
        unique_fields: dict[str, str],
        *,
        model_name: str | None = None,
    ) -> int | None:
        return None

    async def add(
        self,
        deck_name: str,
        model_name: str,
        fields: dict[str, str],
        tags: list[str] | None = None,
        allow_duplicate: bool = False,
    ) -> int:
        self.added.append(
            {"deck": deck_name, "model": model_name, "fields": fields, "tags": tags}
        )
        return 42


class StoredMedia:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    async def store_file(self, filename: str, data: bytes) -> str:
        self.files[filename] = data
        return filename


def _client(notes: RecordingNotes, media: StoredMedia) -> AnkiCollectionClient:
    return cast(AnkiCollectionClient, SimpleNamespace(notes=notes, media=media))


def _words(
    answer: object,
    *,
    native: Language = EN,
    target: Language = EN,
    speech: FakeSpeech | None = None,
    images: FakeImages | None = None,
    client: AnkiCollectionClient | None = None,
) -> tuple[WordCollection, FakeText]:
    text = FakeText(answer)
    collection = WordCollection(
        client,
        native_language=native,
        target_language=target,
        text_model="text-model",
        text_service=cast(TextGenerationService, text),
        image_service=cast(ImageGenerationService, images) if images else None,
        tts_service=speech,
    )
    return collection, text


def _phrases(
    answer: object,
    *,
    native: Language = EN,
    target: Language = EN,
    speech: FakeSpeech | None = None,
    client: AnkiCollectionClient | None = None,
) -> tuple[PhraseCollection, FakeText]:
    text = FakeText(answer)
    collection = PhraseCollection(
        client,
        native_language=native,
        target_language=target,
        text_model="text-model",
        text_service=cast(TextGenerationService, text),
        tts_service=speech,
    )
    return collection, text


def _class_texts(html: str, css_class: str) -> list[str]:
    """The text of each element with ``css_class`` that holds only text."""
    pattern = rf"class=['\"]{css_class}['\"][^>]*>([^<]*)<"
    return re.findall(pattern, html)


def _card(collection: Any, name: str, fields: dict[str, str]) -> dict[str, str]:
    """Both sides of the template ``name`` (English labels)."""
    [template] = [
        t for t in collection.card_templates(Language.ENGLISH) if t["Name"] == name
    ]
    front = render_card(template["Front"], fields, media_url=lambda n: n)
    back = render_card(
        template["Back"], fields, front_side=front, answer=True, media_url=lambda n: n
    )
    return {"front": front, "back": back}


# ---- words: generation ------------------------------------------------------


async def test_monolingual_word_uses_its_own_model() -> None:
    collection, _ = _words([UBIQUITOUS])

    [card] = await collection.generate_cards("ubiquitous")

    assert isinstance(card.model, word_models.MonolingualWordModel)
    assert card.model.lemma == "ubiquitous"
    assert card.model.core_meaning.definition == (
        "found in very many places; seen almost everywhere"
    )
    assert card.model.examples[0].sentence == "Phones are ubiquitous these days."


async def test_a_bare_word_record_is_accepted_like_bilingual() -> None:
    collection, _ = _words(UBIQUITOUS)

    [card] = await collection.generate_cards("ubiquitous")

    assert isinstance(card.model, word_models.MonolingualWordModel)


async def test_fenced_json_is_accepted() -> None:
    collection, _ = _words(f"```json\n{json.dumps([UBIQUITOUS])}\n```")

    [card] = await collection.generate_cards("ubiquitous")

    assert card.model.lemma == "ubiquitous"


async def test_monolingual_word_prompt_asks_for_simple_definitions() -> None:
    collection, text = _words([UBIQUITOUS])
    bilingual, bilingual_text = _words([MOON], native=Language.CHINESE_S)

    await collection.generate_cards("ubiquitous")
    await bilingual.generate_cards("moon")

    assert text.user.startswith("Word: ubiquitous\n")
    assert "B1" in text.system
    assert '"definition"' in text.system
    for key in BILINGUAL_KEYS:
        assert key not in text.system
    # The bilingual prompt is untouched and still asks for translations.
    assert text.system != bilingual_text.system
    assert '"native_text"' in bilingual_text.system


async def test_monolingual_word_with_context_still_asks_for_no_translation() -> None:
    collection, text = _words([UBIQUITOUS])

    await collection.generate_cards(
        "ubiquitous", context="Phones are ubiquitous these days."
    )

    assert text.user.rstrip().endswith("Context: Phones are ubiquitous these days.")
    for key in BILINGUAL_KEYS:
        assert key not in text.system


async def test_monolingual_word_reports_input_issues() -> None:
    answer = copy.deepcopy(UBIQUITOUS)
    answer["input_issues"] = [
        {"kind": "corrected", "note": "Spelled ubiquitus.", "correction": "ubiquitous"}
    ]
    notes, media = RecordingNotes(), StoredMedia()
    collection, text = _words([answer], client=_client(notes, media))

    saved = await collection.generate_and_add_note("ubiquitus")

    assert "input_issues" in text.system
    assert [(i.kind, i.correction) for i in saved.issues] == [
        ("corrected", "ubiquitous")
    ]


async def test_bilingual_words_are_unchanged() -> None:
    collection, _ = _words([MOON], native=Language.CHINESE_S)

    [card] = await collection.generate_cards("moon")

    assert isinstance(card.model, word_models.WordModel)


def test_monolingual_word_model_keeps_the_example_limits() -> None:
    for examples in ([], [UBIQUITOUS["examples"][0]] * 3):
        with pytest.raises(ValidationError):
            word_models.MonolingualWordModel.model_validate(
                {**UBIQUITOUS, "examples": examples}
            )


def test_monolingual_word_model_has_no_translation_fields() -> None:
    model = word_models.MonolingualWordModel.model_validate(UBIQUITOUS)
    dumped = json.dumps(model.model_dump())

    assert "native_text" not in dumped
    assert "translation" not in dumped


# ---- words: note fields and cards ----------------------------------------


async def test_monolingual_word_fills_the_existing_note_fields() -> None:
    collection, _ = _words([UBIQUITOUS])
    [card] = await collection.generate_cards("ubiquitous")

    fields = collection.note_fields(card)

    assert set(fields) == {f.name for f in dataclasses.fields(word_models.WordNoteType)}
    assert fields["lemma"] == "ubiquitous"
    assert fields["part_of_speech"] == "adjective"
    assert fields["difficulty"] == "C1"
    assert fields["target_language"] == "English"
    assert fields["user_notes"] == ""


async def test_definitions_show_where_recall_shows_the_meaning() -> None:
    """Recall and Spelling fronts show `.meaning-native` and hide `.meaning-target`."""
    collection, _ = _words([UBIQUITOUS])
    [card] = await collection.generate_cards("ubiquitous")

    core = collection.note_fields(card)["core_meaning"]

    assert _class_texts(core, "meaning-native") == [
        "found in very many places",
        "seen almost everywhere",
    ]
    assert "meaning-target" not in core
    assert core.count("meaning-row") == 2


async def test_definitions_are_escaped_as_target_text() -> None:
    answer = copy.deepcopy(UBIQUITOUS)
    answer["core_meaning"]["definition"] = "a <b> & c"
    collection, _ = _words([answer])
    [card] = await collection.generate_cards("ubiquitous")

    core = collection.note_fields(card)["core_meaning"]

    assert "a &lt;b&gt; &amp; c" in core
    assert "<b>" not in core


async def test_monolingual_examples_have_no_translation() -> None:
    collection, _ = _words([UBIQUITOUS])
    [card] = await collection.generate_cards("ubiquitous")

    examples = collection.note_fields(card)["examples"]

    assert "example-translation" not in examples
    assert "Phones are" in examples and "these days." in examples
    assert _class_texts(examples, "example-highlight") == ["ubiquitous"]


async def test_monolingual_word_cards_render_with_the_unchanged_templates() -> None:
    collection, _ = _words([UBIQUITOUS])
    [card] = await collection.generate_cards("ubiquitous")
    fields = collection.note_fields(card)

    recall = _card(collection, "Recall", fields)
    spelling = _card(collection, "Spelling", fields)
    recognition = _card(collection, "Recognition", fields)

    for front in (recall["front"], spelling["front"]):
        assert "found in very many places" in front
        assert "ubiquitous" not in front
    assert "seen almost everywhere" in recognition["back"]
    assert "Think of something you see on every street." in recognition["back"]


async def test_ruby_languages_get_ruby_definitions(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Definitions render like other target-language text, ruby included."""
    monkeypatch.setattr(
        consts, "MONOLINGUAL_TARGETS", frozenset({EN, Language.JAPANESE})
    )
    collection, _ = _words([], native=Language.JAPANESE, target=Language.JAPANESE)
    model = word_models.MonolingualWordModel.model_validate(
        {
            "lemma": "食べる",
            "part_of_speech": "動詞",
            "difficulty": "N5",
            "core_meaning": {"definition": "<口:くち>に<入:い>れる"},
            "examples": [{"sentence": "<朝:あさ>ごはんを<食:た>べる。"}],
        }
    )
    card = WordCardData(model=model, media=WordMediaFiles(headword_audio=None))

    fields = collection.note_fields(card)

    assert "<ruby>口<rt>くち</rt></ruby>" in fields["core_meaning"]
    assert "meaning-native" in fields["core_meaning"]
    assert "<ruby>朝<rt>あさ</rt></ruby>" in fields["examples"]


# ---- words: media, edits, saving ------------------------------------------


async def test_monolingual_word_gets_audio_and_a_picture() -> None:
    speech, images = FakeSpeech(), FakeImages()
    collection, _ = _words([BORROW], speech=speech, images=images)

    [card] = await collection.generate_cards("borrow")

    assert card.media.headword_audio == b"mp3:borrow"
    assert card.media.example_audios == [
        b"mp3:Can I borrow your pen?",
        b"mp3:She borrowed money from her brother.",
    ]
    assert card.media.images == {0: _PNG}
    assert card.media.gaps == []
    [prompt] = images.prompts
    assert prompt.startswith("A girl handing a red umbrella to her friend at a door")
    assert "borrow" not in prompt.lower()

    fields = collection.note_fields(card)
    files = collection.media_files(card)
    for name in files:
        assert name in "".join(fields.values())
    assert set(files.values()) == {
        b"mp3:borrow",
        b"mp3:Can I borrow your pen?",
        b"mp3:She borrowed money from her brother.",
        to_jpeg(_PNG),
    }


async def test_no_picture_when_the_sense_isnt_visual() -> None:
    images = FakeImages()
    collection, _ = _words([UBIQUITOUS], images=images)

    [card] = await collection.generate_cards("ubiquitous")

    assert images.prompts == []
    assert card.media.images == {}


def test_monolingual_word_edit_form() -> None:
    model = word_models.MonolingualWordModel.model_validate(UBIQUITOUS)

    form = describe(model, word_models.MONOLINGUAL_EDIT_FORM)

    assert [f["key"] for f in form] == [
        "pronunciation",
        "difficulty",
        "core_meaning.definition",
        "morphology",
        "examples",
        "collocations",
        "confusions",
        "etymology_or_memory",
    ]
    examples = next(f for f in form if f["key"] == "examples")
    assert examples["columns"] == ["sentence"]
    assert (examples["min"], examples["max"]) == (1, 2)


async def test_an_edited_example_gets_new_audio_and_nothing_else() -> None:
    speech = FakeSpeech()
    collection, _ = _words([BORROW], speech=speech)
    [card] = await collection.generate_cards("borrow")
    speech.spoken.clear()

    edited = revise(
        card.model,
        word_models.MONOLINGUAL_EDIT_FORM,
        {
            "core_meaning.definition": "to use something that you will give back",
            "examples": [
                {"id": 0, "cells": {"sentence": "Can I borrow your pen?"}},
                {"id": 1, "cells": {"sentence": "May I borrow this book?"}},
            ],
        },
    )
    revised = await collection.revise_card(card, edited)

    assert speech.spoken == ["May I borrow this book?"]
    assert revised.media.example_audios == [
        b"mp3:Can I borrow your pen?",
        b"mp3:May I borrow this book?",
    ]
    core = collection.note_fields(revised)["core_meaning"]
    assert _class_texts(core, "meaning-native") == [
        "to use something that you will give back"
    ]


async def test_saving_a_monolingual_word_adds_a_word_note() -> None:
    notes, media = RecordingNotes(), StoredMedia()
    collection, _ = _words([BORROW], speech=FakeSpeech(), client=_client(notes, media))

    saved = await collection.generate_and_add_note("borrow")

    assert saved.note_ids == [42]
    [note] = notes.added
    assert (note["deck"], note["model"]) == ("AnkiNote::Words", "AINote Word V2")
    assert set(note["fields"]) == {
        f.name for f in dataclasses.fields(word_models.WordNoteType)
    }
    assert "to take something from someone" in note["fields"]["core_meaning"]
    assert b"mp3:borrow" in media.files.values()


# ---- phrases ----------------------------------------------------------------


async def test_monolingual_phrase_uses_its_own_model_and_prompt() -> None:
    collection, text = _phrases(COME_ACROSS)
    bilingual, bilingual_text = _phrases(
        {
            "phrase": "come across",
            "difficulty": "B1",
            "core_meaning": {"target_text": "find by chance", "native_text": "偶遇"},
            "examples": [
                {"sentence": "I came across it.", "translation": "我碰到了。"}
            ],
        },
        native=Language.CHINESE_S,
    )

    [card] = await collection.generate_cards("come across")
    await bilingual.generate_cards("come across")

    assert isinstance(card.model, phrase_models.MonolingualPhraseModel)
    assert card.model.core_meaning.definition == "to find or meet something by chance"
    assert text.user.startswith("Phrase: come across\n")
    assert "B1" in text.system
    assert '"definition"' in text.system
    for key in BILINGUAL_KEYS:
        assert key not in text.system
    assert text.system != bilingual_text.system


async def test_monolingual_phrase_with_context_still_asks_for_no_translation() -> None:
    collection, text = _phrases(COME_ACROSS)

    await collection.generate_cards(
        "come across", context="I came across an old photo in a drawer."
    )

    assert text.user.rstrip().endswith(
        "Context: I came across an old photo in a drawer."
    )
    for key in BILINGUAL_KEYS:
        assert key not in text.system


async def test_monolingual_phrase_fills_the_existing_note_fields() -> None:
    collection, _ = _phrases(COME_ACROSS, speech=FakeSpeech())
    [card] = await collection.generate_cards("come across")

    fields = collection.note_fields(card)

    assert set(fields) == {
        f.name for f in dataclasses.fields(phrase_models.PhraseNoteType)
    }
    assert fields["phrase"] == "come across"
    assert fields["translations"] == ""
    assert _class_texts(fields["core_meaning"], "meaning-native") == [
        "to find or meet something by chance"
    ]
    assert "meaning-target" not in fields["core_meaning"]
    assert "to seem a certain way to other people" in fields["sense_notes"]
    assert "example-translation" not in fields["examples"]
    assert _class_texts(fields["examples"], "example-highlight") == ["came across"]
    assert "find by chance, without looking for it" in fields["production_hint"]
    assert fields["target_language"] == "English"
    assert (
        fields["pron_audio"] == f"[sound:{collection.media_names(card).phrase_audio}]"
    )


async def test_monolingual_phrase_recall_front_shows_the_definition() -> None:
    collection, _ = _phrases(COME_ACROSS)
    [card] = await collection.generate_cards("come across")
    fields = collection.note_fields(card)

    recall = _card(collection, "Recall", fields)

    assert "to find or meet something by chance" in recall["front"]
    assert "find by chance, without looking for it" in recall["front"]
    assert "come across" not in recall["front"]


def test_monolingual_phrase_model_rejects_a_repeated_core_meaning() -> None:
    with pytest.raises(ValidationError):
        phrase_models.MonolingualPhraseModel.model_validate(
            {**COME_ACROSS, "supporting_meanings": [COME_ACROSS["core_meaning"]]}
        )


def test_monolingual_phrase_edit_form() -> None:
    model = phrase_models.MonolingualPhraseModel.model_validate(COME_ACROSS)

    form = describe(model, phrase_models.MONOLINGUAL_EDIT_FORM)

    assert [f["key"] for f in form] == [
        "difficulty",
        "core_meaning.definition",
        "usage_pattern",
        "examples",
        "supporting_meanings",
        "confusions",
        "etymology_or_memory",
        "associations",
        "production_hint",
    ]
    rows = {f["key"]: f for f in form if f["type"] == "rows"}
    assert rows["examples"]["columns"] == ["sentence"]
    assert rows["supporting_meanings"]["columns"] == ["definition"]


async def test_an_edited_phrase_example_gets_new_audio() -> None:
    speech = FakeSpeech()
    collection, _ = _phrases(COME_ACROSS, speech=speech)
    [card] = await collection.generate_cards("come across")
    speech.spoken.clear()

    edited = revise(
        card.model,
        phrase_models.MONOLINGUAL_EDIT_FORM,
        {"examples": [{"id": 0, "cells": {"sentence": "I came across a cat."}}]},
    )
    revised = await collection.revise_card(card, edited)

    assert speech.spoken == ["I came across a cat."]
    assert revised.media.example_audios == [b"mp3:I came across a cat."]


async def test_saving_a_monolingual_phrase_adds_a_phrase_note() -> None:
    notes, media = RecordingNotes(), StoredMedia()
    collection, _ = _phrases(
        COME_ACROSS, speech=FakeSpeech(), client=_client(notes, media)
    )

    saved = await collection.generate_and_add_note("come across")

    assert saved.note_ids == [42]
    [note] = notes.added
    assert (note["deck"], note["model"]) == ("AnkiNote::Phrases", "AINote Phrase V2")
    assert "to find or meet something by chance" in note["fields"]["core_meaning"]


# ---- every monolingual target -----------------------------------------------


@pytest.mark.parametrize("target", sorted(MONOLINGUAL_TARGETS))
async def test_every_monolingual_target_has_word_and_phrase_prompts(
    target: Language,
) -> None:
    words, word_text = _words([UBIQUITOUS], native=target, target=target)
    phrases, phrase_text = _phrases(COME_ACROSS, native=target, target=target)

    await words.generate_cards("ubiquitous")
    await phrases.generate_cards("come across")

    for text in (word_text, phrase_text):
        assert text.system.strip()
        for key in BILINGUAL_KEYS:
            assert key not in text.system
