"""Choosing the top-level deck from Settings → Anki."""

from pathlib import Path
from typing import Any

import httpx
import pytest

from ankinote.config import envs
from ankinote.services.anki_direct import DirectCollectionClient
from ankinote.services.anki_factory import get_shared_runtime
from ankinote.services.collection_runtime import CollectionRuntime
from ankinote.settings import load_settings, save_settings
from tests.services.fake_anki_connect_server import fake_anki_connect_server
from tests.web.anki_fakes import builtin, login


def _keep_root(root: str) -> None:
    settings = load_settings()
    settings.deck_root = root
    save_settings(settings)


async def _decks(runtime: CollectionRuntime | None = None) -> set[str]:
    runtime = runtime or get_shared_runtime()
    assert runtime is not None
    return set(
        await runtime.submit(
            lambda col: [d.name for d in col.decks.all_names_and_ids()]
        )
    )


async def _builtin_with_ainote_decks(api: httpx.AsyncClient) -> None:
    _keep_root("AINote")
    await builtin(api)
    await login(api)
    response = await api.post("/api/anki/note-types")
    assert response.status_code == 200, response.text


async def test_the_status_says_where_cards_go(api: httpx.AsyncClient) -> None:
    assert (await api.get("/api/anki")).json()["deck_root"] == "AnkiNote"


async def test_built_in_anki_moves_the_whole_namespace(
    api: httpx.AsyncClient, ankiweb: dict[str, Any]
) -> None:
    await _builtin_with_ainote_decks(api)

    response = await api.put("/api/anki/deck-root", json={"name": " AnkiNote "})

    assert response.status_code == 200, response.text
    assert response.json() == {
        "deck_root": "AnkiNote",
        "moved": True,
        "rename_in_anki": None,
    }
    decks = await _decks()
    assert {"AnkiNote::Words", "AnkiNote::Phrases", "AnkiNote::Knowledge"} <= decks
    assert not any(d.startswith("AINote") for d in decks)
    assert load_settings().deck_root == "AnkiNote"
    types = (await api.get("/api/anki/note-types")).json()
    assert {t["deck"] for t in types} >= {"AnkiNote::Words", "AnkiNote::Knowledge"}
    assert all(t["deck_exists"] for t in types)


async def test_a_name_another_deck_has_is_refused(
    api: httpx.AsyncClient, ankiweb: dict[str, Any]
) -> None:
    await _builtin_with_ainote_decks(api)
    runtime = get_shared_runtime()
    assert runtime is not None
    await runtime.submit_write(lambda col: col.decks.id("Mine"))

    response = await api.put("/api/anki/deck-root", json={"name": "Mine"})

    assert response.status_code == 409
    # The detail is how many cards that deck holds, for the merge question.
    assert response.json()["detail"] == {"code": "taken", "detail": "0"}
    assert load_settings().deck_root == "AINote"
    assert "AINote::Words" in await _decks()


async def test_a_name_another_deck_has_can_be_merged_into(
    api: httpx.AsyncClient, ankiweb: dict[str, Any]
) -> None:
    await _builtin_with_ainote_decks(api)
    await _add_note("AINote::Words", "AINote Word V2")
    runtime = get_shared_runtime()
    assert runtime is not None
    await runtime.submit_write(lambda col: col.decks.id("Mine::Words"))

    response = await api.put(
        "/api/anki/deck-root", json={"name": "Mine", "merge": True}
    )

    assert response.status_code == 200, response.text
    assert response.json() == {
        "deck_root": "Mine",
        "moved": True,
        "rename_in_anki": None,
    }
    assert load_settings().deck_root == "Mine"
    assert set((await _deck_of_each_note()).values()) == {"Mine::Words"}
    assert not any(d.startswith("AINote") for d in await _decks())


@pytest.mark.parametrize(
    ("name", "code"), [("  ", "empty"), ("English::AnkiNote", "nested")]
)
async def test_only_one_named_level_is_accepted(
    api: httpx.AsyncClient, name: str, code: str
) -> None:
    response = await api.put("/api/anki/deck-root", json={"name": name})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == code
    assert load_settings().deck_root == "AnkiNote"


async def test_the_same_name_changes_nothing(api: httpx.AsyncClient) -> None:
    response = await api.put("/api/anki/deck-root", json={"name": "AnkiNote"})

    assert response.json() == {
        "deck_root": "AnkiNote",
        "moved": False,
        "rename_in_anki": None,
    }


async def test_anki_desktop_saves_the_name_and_asks_for_a_rename(
    api: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _keep_root("AINote")
    desktop = CollectionRuntime(str(tmp_path / "desktop.anki2"))
    await desktop.open()
    try:
        await desktop.submit(lambda col: col.decks.id("AINote::Words"))
        async with fake_anki_connect_server(desktop) as url:
            monkeypatch.setattr(envs, "ANKI_CONNECT_URL", url)
            await api.put("/api/anki/backend", json={"backend": "connect"})

            response = await api.put("/api/anki/deck-root", json={"name": "AnkiNote"})
            decks = await _decks(desktop)
    finally:
        await desktop.close()

    assert response.status_code == 200, response.text
    assert response.json() == {
        "deck_root": "AnkiNote",
        "moved": False,
        "rename_in_anki": "AINote",
    }
    assert "AINote::Words" in decks
    assert load_settings().deck_root == "AnkiNote"


async def test_anki_desktop_closed_still_saves_and_asks_for_a_rename(
    api: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    _keep_root("AINote")
    monkeypatch.setattr(envs, "ANKI_CONNECT_URL", "http://127.0.0.1:9")
    await api.put("/api/anki/backend", json={"backend": "connect"})

    response = await api.put("/api/anki/deck-root", json={"name": "AnkiNote"})

    assert response.status_code == 200, response.text
    assert response.json()["rename_in_anki"] == "AINote"
    assert load_settings().deck_root == "AnkiNote"


async def test_anki_desktop_without_the_old_deck_asks_for_nothing(
    api: httpx.AsyncClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    desktop = CollectionRuntime(str(tmp_path / "desktop.anki2"))
    await desktop.open()
    try:
        async with fake_anki_connect_server(desktop) as url:
            monkeypatch.setattr(envs, "ANKI_CONNECT_URL", url)
            await api.put("/api/anki/backend", json={"backend": "connect"})
            response = await api.put("/api/anki/deck-root", json={"name": "Vocab"})
    finally:
        await desktop.close()

    assert response.json()["rename_in_anki"] is None
    assert load_settings().deck_root == "Vocab"


async def _add_note(deck: str, note_type: str) -> None:
    """A note in ``deck``, as an older CLI (which only knows ``AINote``) adds it."""
    runtime = get_shared_runtime()
    assert runtime is not None

    def add(col: Any) -> None:
        note = col.new_note(col.models.by_name(note_type))
        note.fields[0] = f"{note_type} in {deck}"
        col.add_note(note, col.decks.id(deck))

    await runtime.submit_write(add)


async def _deck_of_each_note() -> dict[str, str]:
    runtime = get_shared_runtime()
    assert runtime is not None
    return await runtime.submit(
        lambda col: {
            col.get_note(col.get_card(cid).nid).fields[0]: col.decks.name(
                col.get_card(cid).did
            )
            for cid in col.find_cards("")
            if col.get_card(cid).ord == 0
        }
    )


async def test_cards_an_older_cli_adds_after_a_rename_are_moved_back(
    api: httpx.AsyncClient, ankiweb: dict[str, Any]
) -> None:
    """An older CLI still adds into ``AINote::Words`` after the rename; the
    next save session here moves them into the current root and drops the
    emptied ``AINote`` decks."""
    await _builtin_with_ainote_decks(api)
    await api.put("/api/anki/deck-root", json={"name": "Vocab"})
    await _add_note("AINote::Words", "AINote Word V2")
    await _add_note("AINote::STEM", "AINote STEM Concept")

    runtime = get_shared_runtime()
    assert runtime is not None
    client = DirectCollectionClient(runtime)
    await client.decks.create("Vocab::Words")
    await client.decks.create("Vocab::Knowledge")

    assert set((await _deck_of_each_note()).values()) == {
        "Vocab::Words",
        "Vocab::Knowledge",
    }
    assert not any(d.startswith("AINote") for d in await _decks())


async def test_a_rename_moves_back_what_an_older_cli_added_before(
    api: httpx.AsyncClient, ankiweb: dict[str, Any]
) -> None:
    await _builtin_with_ainote_decks(api)
    await api.put("/api/anki/deck-root", json={"name": "Vocab"})
    await _add_note("AINote::Phrases", "AINote Phrase V2")

    response = await api.put("/api/anki/deck-root", json={"name": "Cards"})

    assert response.status_code == 200, response.text
    assert set((await _deck_of_each_note()).values()) == {"Cards::Phrases"}
    assert not any(d.startswith("AINote") for d in await _decks())


async def test_only_our_note_types_are_moved_back(
    api: httpx.AsyncClient, ankiweb: dict[str, Any]
) -> None:
    """The learner's own notes in an ``AINote`` deck stay, and so does the deck."""
    await _builtin_with_ainote_decks(api)
    await api.put("/api/anki/deck-root", json={"name": "Vocab"})
    await _add_note("AINote::Words", "AINote Word V2")
    await _add_note("AINote::Words", "Basic")

    runtime = get_shared_runtime()
    assert runtime is not None
    await DirectCollectionClient(runtime).decks.create("Vocab::Words")

    decks = await _deck_of_each_note()
    assert decks["AINote Word V2 in AINote::Words"] == "Vocab::Words"
    assert decks["Basic in AINote::Words"] == "AINote::Words"


async def test_the_ainote_root_itself_is_left_alone(
    api: httpx.AsyncClient, ankiweb: dict[str, Any]
) -> None:
    await _builtin_with_ainote_decks(api)
    await _add_note("AINote::Words", "AINote Word V2")

    runtime = get_shared_runtime()
    assert runtime is not None
    await DirectCollectionClient(runtime).decks.create("ainote::Words")

    assert set((await _deck_of_each_note()).values()) == {"AINote::Words"}
