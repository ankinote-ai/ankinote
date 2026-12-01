"""Choosing the top-level deck from Settings → Anki."""

from pathlib import Path
from typing import Any

import httpx
import pytest

from ankinote.config import envs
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
    assert {"AnkiNote::Words", "AnkiNote::Phrases", "AnkiNote::STEM"} <= decks
    assert not any(d.startswith("AINote") for d in decks)
    assert load_settings().deck_root == "AnkiNote"
    types = (await api.get("/api/anki/note-types")).json()
    assert {t["deck"] for t in types} >= {"AnkiNote::Words", "AnkiNote::STEM"}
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
    assert response.json()["detail"]["code"] == "taken"
    assert load_settings().deck_root == "AINote"
    assert "AINote::Words" in await _decks()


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
