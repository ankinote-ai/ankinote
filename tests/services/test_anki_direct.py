"""Run the collection-client contract against the direct (local) backend."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
from collection_client_contract import CollectionClientContract

from ankinote.services.anki import TemplateUpsert
from ankinote.services.anki_direct import DeckNameTaken, DirectCollectionClient
from ankinote.services.collection_runtime import CollectionRuntime

pytestmark = pytest.mark.asyncio


class TestDirectCollectionClient(CollectionClientContract):
    @pytest.fixture
    async def client(self, tmp_path: Path) -> AsyncIterator[DirectCollectionClient]:
        runtime = CollectionRuntime(str(tmp_path / "collection.anki2"))
        await runtime.open()
        try:
            yield DirectCollectionClient(runtime)
        finally:
            await runtime.close()


async def test_preserves_existing_notes_and_extra_field_across_sync(
    tmp_path: Path,
) -> None:
    """A note type refresh keeps user notes, review history, and extra fields."""
    runtime = CollectionRuntime(str(tmp_path / "collection.anki2"))
    await runtime.open()
    try:
        client = DirectCollectionClient(runtime)
        await client.models.create(
            "T",
            ["Front", "Back"],
            [{"Name": "Card 1", "Front": "{{Front}}", "Back": "{{Back}}"}],
        )
        await client.decks.create("D")
        note_id = await client.notes.add("D", "T", {"Front": "keep", "Back": "me"})

        # A user adds their own field and a review-log entry outside ankinote.
        def _user_edits(col: Any) -> None:
            mm = col.models
            model = mm.by_name("T")
            mm.add_field(model, mm.new_field("UserField"))
            mm.update_dict(model)
            card_id = col.get_note(note_id).card_ids()[0]
            col.db.execute(
                "insert into revlog values (?,?,?,?,?,?,?,?,?)",
                1,
                card_id,
                -1,
                3,
                1,
                250,
                2500,
                0,
                0,
            )

        await runtime.submit(_user_edits)

        # ankinote re-syncs the note type.
        await client.models.ensure_fields("T", ["Front", "Back"])
        await client.models.update_templates(
            "T", [TemplateUpsert("Card 1", "{{Front}}!", "{{Back}}")]
        )

        refreshed = await client.models.get("T")
        assert refreshed is not None
        assert "UserField" in [f.name for f in refreshed.fields]

        def _check(col: Any) -> tuple[str, int]:
            note = col.get_note(note_id)
            revlog_count = col.db.scalar("select count() from revlog")
            return note["Front"], revlog_count

        front, revlog_count = await runtime.submit(_check)
        assert front == "keep"
        assert revlog_count == 1
    finally:
        await runtime.close()


async def test_restyling_a_note_type_does_not_force_a_full_sync(
    tmp_path: Path,
) -> None:
    """A card theme change edits CSS only, which AnkiWeb syncs normally.

    Anki asks for a one-way full sync when the schema modification time
    moves; a CSS edit must leave it where it was.
    """
    runtime = CollectionRuntime(str(tmp_path / "collection.anki2"))
    await runtime.open()
    try:
        client = DirectCollectionClient(runtime)
        await client.models.create(
            "T",
            ["Front", "Back"],
            [{"Name": "Card 1", "Front": "{{Front}}", "Back": "{{Back}}"}],
            css=".card { color: red; }",
        )

        def _schema(col: Any) -> int:
            return col.db.scalar("select scm from col")

        before = await runtime.submit(_schema)
        await client.models.update_styling("T", ".card { color: blue; }")
        model = await client.models.get("T")
        assert model is not None and model.css == ".card { color: blue; }"
        assert await runtime.submit(_schema) == before
    finally:
        await runtime.close()


# ---- renaming the top-level deck -----------------------------------------------

_CARD = [{"Name": "Card 1", "Front": "{{Front}}", "Back": "{{Back}}"}]


@pytest.fixture
async def runtime(tmp_path: Path) -> AsyncIterator[CollectionRuntime]:
    runtime = CollectionRuntime(str(tmp_path / "collection.anki2"))
    await runtime.open()
    try:
        yield runtime
    finally:
        await runtime.close()


async def _deck_names(runtime: CollectionRuntime) -> set[str]:
    return set(
        await runtime.submit(
            lambda col: [d.name for d in col.decks.all_names_and_ids()]
        )
    )


async def test_renaming_a_deck_takes_its_subdecks_and_cards(
    runtime: CollectionRuntime,
) -> None:
    client = DirectCollectionClient(runtime)
    await client.models.create("T", ["Front", "Back"], _CARD)
    note_id = await client.notes.add("AINote::Words", "T", {"Front": "a"})
    await client.decks.create("AINote::Mine")

    assert await client.rename_deck("AINote", "AnkiNote") is True

    names = await _deck_names(runtime)
    assert {"AnkiNote", "AnkiNote::Words", "AnkiNote::Mine"} <= names
    assert not any(n.startswith("AINote") for n in names)
    deck = await runtime.submit(
        lambda col: col.decks.name(col.get_note(note_id).cards()[0].did)
    )
    assert deck == "AnkiNote::Words"


async def test_renaming_a_missing_deck_moves_nothing(
    runtime: CollectionRuntime,
) -> None:
    client = DirectCollectionClient(runtime)

    assert await client.rename_deck("AINote", "AnkiNote") is False
    assert "AnkiNote" not in await _deck_names(runtime)


async def test_renaming_onto_another_deck_is_refused(
    runtime: CollectionRuntime,
) -> None:
    client = DirectCollectionClient(runtime)
    await client.decks.create("AINote::Words")
    await client.decks.create("Taken")

    with pytest.raises(DeckNameTaken) as refused:
        await client.rename_deck("AINote", "taken")

    names = await _deck_names(runtime)
    assert "AINote::Words" in names
    assert not any("+" in n for n in names)
    assert refused.value.cards == 0


async def test_a_refusal_says_how_many_cards_the_other_deck_holds(
    runtime: CollectionRuntime,
) -> None:
    client = DirectCollectionClient(runtime)
    await client.models.create("T", ["Front", "Back"], _CARD)
    await client.decks.create("AINote::Words")
    await client.notes.add("AnkiNote", "T", {"Front": "a"})
    await client.notes.add("AnkiNote::Words", "T", {"Front": "b"})

    with pytest.raises(DeckNameTaken) as refused:
        await client.rename_deck("AINote", "AnkiNote")

    assert refused.value.cards == 2


async def _deck_of(runtime: CollectionRuntime, note_id: int) -> str:
    return await runtime.submit(
        lambda col: col.decks.name(col.get_note(note_id).cards()[0].did)
    )


async def test_merging_moves_everything_into_the_other_deck(
    runtime: CollectionRuntime,
) -> None:
    client = DirectCollectionClient(runtime)
    await client.models.create("T", ["Front", "Back"], _CARD)
    words = await client.notes.add("AINote::Words", "T", {"Front": "a"})
    mine = await client.notes.add("AINote::Mine::Deep", "T", {"Front": "b"})
    top = await client.notes.add("AINote", "T", {"Front": "c"})
    there = await client.notes.add("AnkiNote::Words", "T", {"Front": "d"})
    await client.decks.create("AnkiNote::Other")

    assert await client.rename_deck("AINote", "ankinote", merge=True) is True

    assert await _deck_of(runtime, words) == "AnkiNote::Words"
    assert await _deck_of(runtime, mine) == "AnkiNote::Mine::Deep"
    assert await _deck_of(runtime, top) == "AnkiNote"
    assert await _deck_of(runtime, there) == "AnkiNote::Words"
    names = await _deck_names(runtime)
    assert "AnkiNote::Other" in names
    assert not any(n.casefold().startswith("ainote") for n in names)


async def test_a_deck_can_change_only_its_case(runtime: CollectionRuntime) -> None:
    client = DirectCollectionClient(runtime)
    await client.decks.create("AINote::Words")

    assert await client.rename_deck("AINote", "ainote") is True
    assert "ainote::Words" in await _deck_names(runtime)
