"""Knowledge cards moved from ``<root>::STEM`` to ``<root>::Knowledge``.

Built-in Anki renames the old deck (cards, scheduling and options stay);
AnkiConnect can't rename a deck, so with Anki Desktop the cards keep going
into the old one until the learner renames it in Anki.
"""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import cast

import pytest

from ankinote.collections.stem.collection import knowledge_deck
from ankinote.services.anki import AnkiCollectionClient
from ankinote.services.anki_direct import DirectCollectionClient
from ankinote.services.collection_runtime import CollectionRuntime


@pytest.fixture
async def builtin(tmp_path: Path) -> AsyncIterator[DirectCollectionClient]:
    runtime = CollectionRuntime(str(tmp_path / "collection.anki2"))
    await runtime.open()
    try:
        yield DirectCollectionClient(runtime)
    finally:
        await runtime.close()


class _Decks:
    def __init__(self, names: set[str]) -> None:
        self.names = names

    async def exists(self, deck_name: str) -> bool:
        return deck_name in self.names

    async def create(self, deck_name: str) -> int:
        self.names.add(deck_name)
        return 1


class _AnkiConnect:
    """Only decks, as AnkiConnect has them: no rename."""

    def __init__(self, *names: str) -> None:
        self.decks = _Decks(set(names))


def _connect(*names: str) -> tuple[AnkiCollectionClient, set[str]]:
    client = _AnkiConnect(*names)
    return cast(AnkiCollectionClient, client), client.decks.names


async def test_builtin_anki_renames_the_old_deck(builtin: DirectCollectionClient):
    old_id = await builtin.decks.create("AnkiNote::STEM")

    assert await knowledge_deck(builtin, "AnkiNote::Knowledge") == "AnkiNote::Knowledge"

    assert not await builtin.decks.exists("AnkiNote::STEM")
    assert await builtin.decks.create("AnkiNote::Knowledge") == old_id


async def test_anki_desktop_keeps_adding_into_the_old_deck():
    client, names = _connect("AnkiNote::STEM")

    assert await knowledge_deck(client, "AnkiNote::Knowledge") == "AnkiNote::STEM"
    assert names == {"AnkiNote::STEM"}


async def test_a_deck_renamed_in_anki_desktop_is_followed():
    client, _ = _connect("AnkiNote::STEM", "AnkiNote::Knowledge")

    assert await knowledge_deck(client, "AnkiNote::Knowledge") == "AnkiNote::Knowledge"


async def test_a_new_collection_gets_the_knowledge_deck():
    client, _ = _connect()

    assert await knowledge_deck(client, "AnkiNote::Knowledge") == "AnkiNote::Knowledge"


async def test_both_decks_on_builtin_anki_are_left_as_they_are(
    builtin: DirectCollectionClient,
):
    await builtin.decks.create("AnkiNote::STEM")
    await builtin.decks.create("AnkiNote::Knowledge")

    assert await knowledge_deck(builtin, "AnkiNote::Knowledge") == "AnkiNote::Knowledge"
    assert await builtin.decks.exists("AnkiNote::STEM")


async def test_a_deck_not_ours_has_no_old_name():
    client, _ = _connect("Mine::STEM")

    assert await knowledge_deck(client, "Mine") == "Mine"
