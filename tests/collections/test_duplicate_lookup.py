"""A card saved again updates its note wherever the note's cards are.

The top-level deck can be renamed and learners move cards into decks of
their own, so a note is found by its note type and unique fields, not by the
deck the collection would add it to.
"""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import cast

import pytest

from ankinote.collections.phrase.collection import PhraseCollection
from ankinote.collections.sentence.collection import (
    SentenceCardData,
    SentenceCollection,
)
from ankinote.collections.sentence.generator import SentenceMediaFiles
from ankinote.collections.word.collection import WordCollection
from ankinote.consts import Language
from ankinote.services.ai import TextGenerationService
from ankinote.services.anki_direct import DirectCollectionClient
from ankinote.services.collection_runtime import CollectionRuntime
from tests.collections.test_monolingual_cards import (
    BORROW,
    COME_ACROSS,
    EN,
    FakeSpeech,
    FakeText,
)
from tests.collections.test_sentence_collection import DummyTextService, _build_model

pytestmark = pytest.mark.usefixtures("english_cards")


@pytest.fixture
async def client(tmp_path: Path) -> AsyncIterator[DirectCollectionClient]:
    runtime = CollectionRuntime(str(tmp_path / "collection.anki2"))
    await runtime.open()
    try:
        yield DirectCollectionClient(runtime)
    finally:
        await runtime.close()


async def test_a_word_in_another_deck_is_updated_not_added_again(
    client: DirectCollectionClient,
) -> None:
    ids = []
    for deck in ("AINote::Words", "AnkiNote::Words"):
        collection = WordCollection(
            client,
            native_language=EN,
            target_language=EN,
            deck_name=deck,
            text_model="m",
            text_service=cast(TextGenerationService, FakeText([BORROW])),
            image_service=None,
            tts_service=FakeSpeech(),
        )
        async with collection:
            saved = await collection.generate_and_add_note("borrow")
        ids += saved.note_ids

    assert ids[0] == ids[1]


async def test_a_phrase_in_another_deck_is_updated_not_added_again(
    client: DirectCollectionClient,
) -> None:
    ids = []
    for deck in ("AINote::Phrases", "AnkiNote::Phrases"):
        collection = PhraseCollection(
            client,
            native_language=EN,
            target_language=EN,
            deck_name=deck,
            text_model="m",
            text_service=cast(TextGenerationService, FakeText(COME_ACROSS)),
            tts_service=FakeSpeech(),
        )
        async with collection:
            saved = await collection.generate_and_add_note("come across")
        ids += saved.note_ids

    assert ids[0] == ids[1]


async def test_a_sentence_in_another_deck_is_updated_not_added_again(
    client: DirectCollectionClient,
) -> None:
    card = SentenceCardData(model=_build_model(), media=SentenceMediaFiles(None))
    ids = []
    for deck in ("AINote::Sentences", "AnkiNote::Sentences"):
        collection = SentenceCollection(
            client,
            native_language=Language.CHINESE_S,
            target_language=Language.ENGLISH,
            deck_name=deck,
            text_model="m",
            text_service=cast(TextGenerationService, DummyTextService()),
        )
        async with collection:
            ids.append(await collection.save_card(card))

    assert ids[0] == ids[1]
