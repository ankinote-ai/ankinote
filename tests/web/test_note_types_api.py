"""The Note types page: what each type is, a sample of it, its state in Anki."""

from typing import Any

import httpx
import pytest

from ankinote.services.anki_factory import create_anki_client
from tests.web.anki_fakes import builtin, login

KEYS = [
    "word",
    "phrase",
    "sentence",
    "stem_concept",
    "stem_formula",
    "stem_procedure",
    "stem_example",
]


@pytest.mark.usefixtures("english_cards")
async def test_note_types_are_listed_without_anki(api: httpx.AsyncClient) -> None:
    listed = (await api.get("/api/note-types")).json()
    assert [item["key"] for item in listed] == KEYS
    word = listed[0]
    assert word["kind"] == "word" and word["stem_type"] is None
    assert word["templates"] == ["Recognition", "Recall", "Spelling"]
    assert "lemma" in word["fields"]
    formula = listed[4]
    assert (formula["kind"], formula["stem_type"]) == ("stem", "formula")
    assert formula["name"] == "AINote STEM Formula"


@pytest.mark.parametrize("key", KEYS)
async def test_each_type_has_a_sample(api: httpx.AsyncClient, key: str) -> None:
    response = await api.get(f"/api/note-types/{key}/sample")
    assert response.status_code == 200, response.text
    note = response.json()
    listed = {item["key"]: item for item in (await api.get("/api/note-types")).json()}
    assert note["note_type"] == listed[key]["name"]
    assert [card["name"] for card in note["cards"]] == listed[key]["templates"]
    assert note["css"]
    for card in note["cards"]:
        assert card["front"].strip() and card["back"].strip()
        # Every field the templates name exists in the sample's note.
        assert "preview-error" not in card["front"] + card["back"]


async def test_samples_show_their_content(api: httpx.AsyncClient) -> None:
    word = (await api.get("/api/note-types/word/sample")).json()
    assert word["headword"] == "lantern"
    assert "灯笼" in word["cards"][0]["back"]
    formula = (await api.get("/api/note-types/stem_formula/sample")).json()
    assert formula["kind"] == "stem" and formula["variant"] == "formula"
    assert "frac{1}{2}" in formula["cards"][0]["back"]


async def test_unknown_type_is_404(api: httpx.AsyncClient) -> None:
    assert (await api.get("/api/note-types/nope/sample")).status_code == 404
    assert (await api.post("/api/anki/note-types/nope")).status_code == 404


async def test_one_type_is_set_up_on_its_own(
    api: httpx.AsyncClient, ankiweb: dict[str, Any]
) -> None:
    await builtin(api)
    await login(api)

    created = (await api.post("/api/anki/note-types/phrase")).json()
    assert created["result"] == "created"
    assert created["state"] == "synced" and created["deck_exists"]

    listed = {i["key"]: i for i in (await api.get("/api/anki/note-types")).json()}
    assert listed["phrase"]["state"] == "synced"
    assert listed["word"]["state"] == "missing"

    again = (await api.post("/api/anki/note-types/phrase")).json()
    assert again["result"] == "unchanged"


async def test_changed_styling_shows_and_is_updated(
    api: httpx.AsyncClient, ankiweb: dict[str, Any]
) -> None:
    await builtin(api)
    await login(api)
    await api.post("/api/anki/note-types/word")
    await create_anki_client().models.update_styling("AINote Word V2", ".card {}")

    listed = {i["key"]: i for i in (await api.get("/api/anki/note-types")).json()}
    word = listed["word"]
    assert word["state"] == "update"
    assert word["css_differs"] is True
    assert word["missing_fields"] == [] and word["missing_templates"] == []

    updated = (await api.post("/api/anki/note-types/word")).json()
    assert updated["result"] == "updated"
    assert updated["state"] == "synced" and updated["css_differs"] is False


async def test_one_type_waits_for_the_first_sync(api: httpx.AsyncClient) -> None:
    await builtin(api)
    response = await api.post("/api/anki/note-types/word")
    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "write_blocked"


async def _drop_field(name: str, field: str) -> None:
    """Make an older copy of the note type: one field it gained later is gone."""
    from ankinote.services.anki_factory import get_shared_runtime

    def drop(col: Any) -> None:
        model = col.models.by_name(name)
        col.models.remove_field(
            model, next(f for f in model["flds"] if f["name"] == field)
        )
        col.models.update_dict(model)

    runtime = get_shared_runtime()
    assert runtime is not None
    await runtime.submit(drop)


@pytest.fixture
def events(ankiweb: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """AnkiWeb syncs and field additions, in the order they happen."""
    from anki.collection import Collection
    from anki.models import ModelManager

    seen: list[str] = []
    sync_collection = Collection.sync_collection
    add_field = ModelManager.add_field

    def syncing(self: Any, *args: Any, **kwargs: Any) -> Any:
        seen.append("sync")
        return sync_collection(self, *args, **kwargs)

    def adding(self: Any, *args: Any, **kwargs: Any) -> Any:
        seen.append("field")
        return add_field(self, *args, **kwargs)

    monkeypatch.setattr(Collection, "sync_collection", syncing)
    monkeypatch.setattr(ModelManager, "add_field", adding)
    return seen


# A field the word type gained after its first release.
LATER_FIELD = "target_language"


async def _older_word_type(api: httpx.AsyncClient, events: list[str]) -> str:
    """Logged in, with a word type from before LATER_FIELD; events start empty."""
    await builtin(api)
    await login(api)
    await api.post("/api/anki/note-types/word")
    await _drop_field("AINote Word V2", LATER_FIELD)
    events.clear()
    return LATER_FIELD


async def test_adding_fields_pulls_ankiweb_first(
    api: httpx.AsyncClient, ankiweb: dict[str, Any], events: list[str]
) -> None:
    """Adding a field forces an upload over AnkiWeb, so AnkiWeb's latest
    reviews must be in built-in Anki before the field changes."""
    field = await _older_word_type(api, events)
    listed = {i["key"]: i for i in (await api.get("/api/anki/note-types")).json()}
    assert listed["word"]["missing_fields"] == [field]

    updated = (await api.post("/api/anki/note-types/word")).json()
    assert updated["result"] == "updated" and updated["missing_fields"] == []
    assert "field" in events
    assert events.index("sync") < events.index("field")


async def test_fields_wait_when_ankiweb_cannot_be_pulled(
    api: httpx.AsyncClient, ankiweb: dict[str, Any], events: list[str]
) -> None:
    field = await _older_word_type(api, events)
    ankiweb["network_down"] = True

    response = await api.post("/api/anki/note-types")
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "stale"
    assert "field" not in events
    listed = {i["key"]: i for i in (await api.get("/api/anki/note-types")).json()}
    assert listed["word"]["missing_fields"] == [field]


async def test_styling_alone_needs_no_pull(
    api: httpx.AsyncClient, ankiweb: dict[str, Any], events: list[str]
) -> None:
    """Styling syncs normally, so it still updates while AnkiWeb is away."""
    await builtin(api)
    await login(api)
    await api.post("/api/anki/note-types/word")
    await create_anki_client().models.update_styling("AINote Word V2", ".card {}")
    ankiweb["network_down"] = True

    response = await api.post("/api/anki/note-types/word")
    assert response.status_code == 200, response.text
    assert response.json()["css_differs"] is False


def _word_spec() -> Any:
    from ankinote.note_types import build_specs

    return next(s for s in build_specs() if s.key == "word")


async def test_init_pulls_ankiweb_before_adding_fields(
    api: httpx.AsyncClient, ankiweb: dict[str, Any], events: list[str]
) -> None:
    """`ankinote word init` runs ensure_in_anki on its own, outside the page's batch."""
    await _older_word_type(api, events)
    await _word_spec().sync(create_anki_client())
    assert "field" in events
    assert events.index("sync") < events.index("field")


async def test_init_changes_nothing_when_ankiweb_cannot_be_pulled(
    api: httpx.AsyncClient, ankiweb: dict[str, Any], events: list[str]
) -> None:
    from ankinote.services.anki_sync import SyncStale

    field = await _older_word_type(api, events)
    ankiweb["network_down"] = True
    with pytest.raises(SyncStale):
        await _word_spec().sync(create_anki_client())
    assert "field" not in events
    listed = {i["key"]: i for i in (await api.get("/api/anki/note-types")).json()}
    assert listed["word"]["missing_fields"] == [field]
