"""Generate → preview → save, on a real temp collection with fake models."""

import base64
import copy
import io
import json
import os
import re
from typing import Any

import httpx
import litellm
import pytest
from PIL import Image

from ankinote.config import envs
from ankinote.model_presets import PRESETS
from ankinote.services import provider_factory
from ankinote.services.anki_factory import create_anki_client, get_shared_runtime
from ankinote.services.tts import GoogleTTSService
from ankinote.utils.img import to_jpeg
from ankinote.web import cards_api, drafts
from ankinote.web.samples import STEM
from tests.web.anki_fakes import builtin, login

GEMINI = PRESETS["gemini"]

MOON = {
    "lemma": "moon",
    "part_of_speech": "noun",
    "pronunciation": "/muːn/",
    "difficulty": "A1",
    "core_meaning": {
        "target_text": "the natural satellite of the Earth",
        "native_text": "月亮",
        "image_prompt": "A full moon over a quiet lake at night",
        "is_visualizable": True,
    },
    "examples": [
        {
            "sentence": "The moon is bright tonight.",
            "translation": "今晚月亮很亮。",
            "highlights": ["moon"],
        }
    ],
    "collocations": ["full moon"],
}


TAKE_OFF = {
    "phrase": "take off",
    "difficulty": "B1",
    "core_meaning": {"target_text": "to leave the ground", "native_text": "起飞"},
    "supporting_meanings": [],
    "examples": [
        {
            "sentence": "The plane takes off at six.",
            "translation": "飞机六点起飞。",
            "highlights": ["takes off"],
        }
    ],
    "usage_pattern": None,
    "production_hint": "飞机离开地面",
    "confusions": [],
    "etymology_or_memory": None,
    "associations": ["land"],
}

OVERSLEPT = {
    "target_sentence": "I overslept this morning.",
    "native_sentence": "我今天早上睡过头了。",
    "notes": ["oversleep: 睡过头"],
    "phrases": [],
}


def _completion(text: str) -> Any:
    message = type("M", (), {"content": text})
    choice = type("C", (), {"message": message})
    return type("R", (), {"choices": [choice]})


def _png() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), (200, 30, 30)).save(buffer, format="PNG")
    return buffer.getvalue()


_PNG = _png()
# Word illustrations are stored as JPEG; STEM diagrams stay PNG.
_JPEG = to_jpeg(_PNG)


class FakeSpeech:
    async def synthesize(self, text: str) -> bytes:
        return f"mp3:{text}".encode()

    async def warmup(self) -> None: ...

    def clear_cache(self) -> None: ...


class FakeImages:
    async def generate_image(self, *, prompt: str) -> bytes:
        return _PNG


@pytest.fixture
def english_labels(english_cards: None, monkeypatch: pytest.MonkeyPatch) -> None:
    """English card labels on a bilingual pair.

    English is the card language and the default target, and English →
    English makes monolingual cards; these tests' answers are bilingual.
    English → French isn't offered, so the test offers it.
    """
    from ankinote import consts
    from ankinote.settings import load_settings, save_settings

    english, french = consts.Language.ENGLISH, consts.Language.FRENCH
    monkeypatch.setitem(consts.LANGUAGE_PAIRS, english, (english, french))
    settings = load_settings()
    settings.defaults.target_language = "French"
    save_settings(settings)


@pytest.fixture
def models(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Fake text answers; speech and images on unless a test turns them off."""
    state: dict[str, Any] = {
        "answer": json.dumps([MOON]),
        "prompts": [],
        "calls": [],
        "efforts": [],
    }

    async def acompletion(**kwargs: Any) -> Any:
        state["calls"].append(kwargs["messages"])
        state["efforts"].append(kwargs.get("reasoning_effort"))
        state["prompts"].append(kwargs["messages"][-1]["content"])
        answer = state["answer"]
        if isinstance(answer, Exception):
            raise answer
        return _completion(answer)

    monkeypatch.setattr("ankinote.services.ai.acompletion", acompletion)
    monkeypatch.setattr(cards_api, "configured_speech_service", lambda *_: FakeSpeech())
    monkeypatch.setattr(cards_api, "build_image_service", lambda *_, **__: FakeImages())
    return state


async def _gemini(api: httpx.AsyncClient, *, image: bool = True) -> None:
    route = {"provider": "gemini", "api_key": "AIza-test-key-1234"}
    routes: dict[str, Any] = {"text": {**route, "model": GEMINI.models["text"]}}
    if image:
        routes["image"] = {**route, "model": GEMINI.models["image"]}
    response = await api.put("/api/models", json=routes)
    assert response.status_code == 200, response.text


@pytest.mark.usefixtures("english_labels")
async def test_generate_returns_a_preview_of_every_card(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    response = await api.post("/api/cards/word", json={"text": " moon "})

    assert response.status_code == 200, response.text
    [note] = response.json()["notes"]
    assert models["prompts"][0].startswith("Word: moon\n")
    assert (note["kind"], note["headword"], note["variant"]) == ("word", "moon", "noun")
    assert note["deck"] == "AnkiNote::Words"
    assert note["gaps"] == []
    assert [c["name"] for c in note["cards"]] == ["Recognition", "Recall", "Spelling"]
    recognition = note["cards"][0]
    assert "moon" in recognition["front"] and "replay-button" in recognition["front"]
    assert "月亮" in recognition["back"]
    assert ".stage-card" in note["css"]


async def test_preview_media_is_served_from_the_draft(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]
    back = note["cards"][0]["back"]
    prefix = f"/api/cards/drafts/{note['id']}/media/"
    names = [part.split('"')[0].split("'")[0] for part in back.split(prefix)[1:]]

    bodies = {(await api.get(prefix + name)).content for name in names}

    assert bodies == {b"mp3:moon", b"mp3:The moon is bright tonight.", _JPEG}
    assert (await api.get(prefix + "other.mp3")).status_code == 404


async def test_a_route_turned_off_makes_a_card_without_that_media_or_a_gap(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """Pictures and audio follow Settings → Models: off there is off on purpose."""
    await _gemini(api, image=False)
    monkeypatch.setattr(cards_api, "configured_speech_service", lambda *_: None)

    response = await api.post("/api/cards/word", json={"text": "moon"})

    [note] = response.json()["notes"]
    assert note["gaps"] == []
    assert "replay-button" not in note["cards"][0]["front"]
    assert "<img" not in note["cards"][0]["back"]


async def test_audio_needs_a_speech_route_even_with_a_tts_key_in_the_environment(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The web app uses only the keys set up on its pages."""
    await _gemini(api, image=False)
    monkeypatch.setattr(envs, "GOOGLE_TTS_KEY", "key-from-env")
    monkeypatch.setattr(GoogleTTSService, "synthesize", FakeSpeech.synthesize)
    monkeypatch.setattr(
        cards_api,
        "configured_speech_service",
        provider_factory.configured_speech_service,
    )

    response = await api.post("/api/cards/word", json={"text": "moon"})

    [note] = response.json()["notes"]
    assert note["gaps"] == []
    assert "replay-button" not in note["cards"][0]["front"]


async def test_media_turned_off_is_left_out_without_a_gap(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    response = await api.post(
        "/api/cards/word", json={"text": "moon", "image": False, "audio": False}
    )

    [note] = response.json()["notes"]
    assert note["gaps"] == []
    assert "replay-button" not in note["cards"][0]["front"]
    assert "<img" not in note["cards"][0]["back"]


async def test_unreadable_model_answer_is_bad_output(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = "Sorry, I can't help with that."

    response = await api.post("/api/cards/word", json={"text": "moon"})

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "bad_output"


async def test_rejected_key_is_auth(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = RuntimeError("API key not valid. Please pass a valid API key.")

    response = await api.post("/api/cards/word", json={"text": "moon"})

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "auth"


async def test_save_writes_the_note_and_saving_again_updates_it(
    api: httpx.AsyncClient, models: dict[str, Any], ankiweb: dict[str, Any]
) -> None:
    await builtin(api)
    await login(api)
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]

    first = await api.post(f"/api/cards/drafts/{note['id']}/save")
    again = await api.post(f"/api/cards/drafts/{note['id']}/save")

    assert first.status_code == 200, first.text
    saved = first.json()
    assert saved["deck"] == "AnkiNote::Words"
    assert saved["sync"]["state"] == "idle"
    assert again.json()["note_id"] == saved["note_id"]
    client = create_anki_client()
    found = await client.notes.find(
        deck_name="AnkiNote::Words",
        unique_fields={"lemma": "moon", "part_of_speech": "noun"},
    )
    assert found == saved["note_id"]


async def test_save_waits_for_the_first_sync(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await builtin(api)
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]

    response = await api.post(f"/api/cards/drafts/{note['id']}/save")

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "write_blocked"
    # The draft is still there to save once AnkiWeb is sorted out.
    assert (await api.post(f"/api/cards/drafts/{note['id']}/save")).status_code == 409


async def test_unknown_draft_is_gone(api: httpx.AsyncClient) -> None:
    response = await api.post("/api/cards/drafts/nope/save")
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "draft_gone"


@pytest.mark.parametrize(
    ("kind", "answer", "text", "deck", "templates", "first_audio"),
    [
        (
            "phrase",
            TAKE_OFF,
            "take off",
            "AnkiNote::Phrases",
            ["Recognition", "Recall"],
            b"mp3:take off",
        ),
        (
            "sentence",
            OVERSLEPT,
            "I overslept this morning.",
            "AnkiNote::Sentences",
            ["Production"],
            b"mp3:I overslept this morning.",
        ),
    ],
)
@pytest.mark.usefixtures("english_labels")
async def test_phrase_and_sentence_preview_then_save(
    api: httpx.AsyncClient,
    models: dict[str, Any],
    ankiweb: dict[str, Any],
    kind: str,
    answer: dict,
    text: str,
    deck: str,
    templates: list[str],
    first_audio: bytes,
) -> None:
    await builtin(api)
    await login(api)
    await _gemini(api)
    models["answer"] = json.dumps(answer)

    response = await api.post(f"/api/cards/{kind}", json={"text": text})

    assert response.status_code == 200, response.text
    [note] = response.json()["notes"]
    assert (note["kind"], note["headword"], note["variant"]) == (kind, text, "")
    assert note["deck"] == deck
    assert note["gaps"] == []
    assert [c["name"] for c in note["cards"]] == templates
    sides = note["cards"][0]["front"] + note["cards"][0]["back"]
    prefix = f"/api/cards/drafts/{note['id']}/media/"
    first = sides.split(prefix)[1].split('"')[0]
    assert (await api.get(prefix + first)).content == first_audio

    saved = await api.post(f"/api/cards/drafts/{note['id']}/save")

    assert saved.status_code == 200, saved.text
    assert saved.json()["deck"] == deck
    field = "phrase" if kind == "phrase" else "target_sentence"
    found = await create_anki_client().notes.find(
        deck_name=deck, unique_fields={field: text}
    )
    assert found == saved.json()["note_id"]


async def test_sentence_without_speech_has_no_audio_and_never_asks_for_images(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    await _gemini(api, image=False)
    monkeypatch.setattr(cards_api, "configured_speech_service", lambda *_: None)
    models["answer"] = json.dumps(OVERSLEPT)

    response = await api.post(
        "/api/cards/sentence", json={"text": "I overslept this morning.", "image": True}
    )

    [note] = response.json()["notes"]
    assert note["gaps"] == []
    assert "replay-button" not in note["cards"][0]["back"]


async def test_problems_with_the_input_come_with_the_notes(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    """One line, one card: the problems the model saw are shown, not fixed."""
    await _gemini(api, image=False)
    text = "I overslept. The bus was late."
    models["answer"] = json.dumps(
        {
            **OVERSLEPT,
            "target_sentence": text,
            "input_issues": [
                {
                    "kind": "several",
                    "note": "这一行有两个句子。",
                    "parts": ["I overslept.", "The bus was late."],
                }
            ],
        }
    )

    response = await api.post("/api/cards/sentence", json={"text": text})

    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["notes"]) == 1
    assert body["issues"] == [
        {
            "kind": "several",
            "note": "这一行有两个句子。",
            "correction": None,
            "parts": ["I overslept.", "The bus was late."],
        }
    ]


async def test_an_input_without_problems_has_none(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api, image=False)

    response = await api.post("/api/cards/word", json={"text": "moon"})

    assert response.json()["issues"] == []


async def test_as_typed_keeps_a_word_the_model_would_correct(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api, image=False)

    plain = await api.post("/api/cards/word", json={"text": "moon"})
    typed = await api.post("/api/cards/word", json={"text": "moon", "as_typed": True})

    assert (plain.status_code, typed.status_code) == (200, 200), typed.text
    first, second = models["prompts"]
    assert "Spelling: as typed" not in first
    assert second.startswith(first + "\nSpelling: as typed")


async def test_thinking_is_only_for_stem(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    """A word card always runs with thinking off here; accepting the level
    would tell the caller it took effect."""
    await _gemini(api, image=False)

    response = await api.post(
        "/api/cards/word", json={"text": "bank", "thinking": "high"}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "thinking_not_supported"


async def test_as_typed_is_only_for_words_and_phrases(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api, image=False)

    response = await api.post(
        "/api/cards/sentence", json={"text": "I overslept.", "as_typed": True}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "as_typed_not_supported"


def _form(note: dict, key: str) -> dict:
    return next(f for f in note["form"] if f["key"] == key)


def _edit(note: dict, **cells: str) -> dict:
    """Form values that change the first example's cells."""
    rows = copy.deepcopy(_form(note, "examples")["value"])
    rows[0]["cells"].update(cells)
    return {"values": {"examples": rows}}


async def _media_bodies(api: httpx.AsyncClient, note: dict) -> set[bytes]:
    back = note["cards"][0]["back"]
    prefix = f"/api/cards/drafts/{note['id']}/media/"
    paths = [part.split('"')[0].split("'")[0] for part in back.split(prefix)[1:]]
    return {(await api.get(prefix + path)).content for path in paths}


async def test_a_draft_comes_with_its_editable_form(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]

    assert _form(note, "core_meaning.native_text")["value"] == "月亮"
    assert _form(note, "examples")["value"] == [
        {
            "id": 0,
            "cells": {
                "sentence": "The moon is bright tonight.",
                "translation": "今晚月亮很亮。",
            },
        }
    ]
    assert "lemma" not in {f["key"] for f in note["form"]}


async def test_edited_fields_show_in_the_preview(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]

    response = await api.put(
        f"/api/cards/drafts/{note['id']}/fields",
        json={
            "values": {
                "core_meaning.native_text": "月球",
                "collocations": ["new moon", "half moon"],
            }
        },
    )

    assert response.status_code == 200, response.text
    edited = response.json()
    assert (edited["id"], edited["headword"]) == (note["id"], "moon")
    back = edited["cards"][0]["back"]
    assert "<div class='meaning-native'>月球</div>" in back
    assert "<div class='meaning-native'>月亮</div>" not in back
    assert "new moon" in back and "full moon" not in back
    assert _form(edited, "collocations")["value"] == ["new moon", "half moon"]
    # Nothing that has audio changed, so no audio was made again.
    assert await _media_bodies(api, edited) == {
        b"mp3:moon",
        b"mp3:The moon is bright tonight.",
        _JPEG,
    }


async def test_a_changed_example_gets_new_audio(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    await _gemini(api)
    spoken: list[str] = []

    class Speech(FakeSpeech):
        async def synthesize(self, text: str) -> bytes:
            spoken.append(text)
            return await super().synthesize(text)

    monkeypatch.setattr(cards_api, "configured_speech_service", lambda *_: Speech())
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]
    before = note["cards"][0]["back"]
    spoken.clear()

    response = await api.put(
        f"/api/cards/drafts/{note['id']}/fields",
        json=_edit(note, sentence="The moon rose late."),
    )

    assert response.status_code == 200, response.text
    edited = response.json()
    assert spoken == ["The moon rose late."]
    assert await _media_bodies(api, edited) == {
        b"mp3:moon",
        b"mp3:The moon rose late.",
        _JPEG,
    }
    # The clip keeps its name, so its address must change for the browser.
    prefix = f"/api/cards/drafts/{note['id']}/media/"
    assert set(edited["cards"][0]["back"].split(prefix)[1:]).isdisjoint(
        before.split(prefix)[1:]
    )


async def test_an_edit_never_costs_the_audio_a_card_has(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]

    class Broken(FakeSpeech):
        async def synthesize(self, text: str) -> bytes:
            raise RuntimeError("quota exceeded")

    monkeypatch.setattr(cards_api, "configured_speech_service", lambda *_: Broken())
    failed = await api.put(
        f"/api/cards/drafts/{note['id']}/fields",
        json=_edit(note, sentence="The moon rose late."),
    )
    monkeypatch.setattr(cards_api, "configured_speech_service", lambda *_: None)
    unset = await api.put(
        f"/api/cards/drafts/{note['id']}/fields",
        json=_edit(note, sentence="The moon rose late."),
    )

    assert failed.status_code == 502
    assert failed.json()["detail"] == {
        "code": "audio_failed",
        "detail": "quota exceeded",
    }
    assert unset.status_code == 502
    assert unset.json()["detail"]["code"] == "audio_not_set_up"
    # The draft is as it was; other fields can still be edited without speech.
    other = await api.put(
        f"/api/cards/drafts/{note['id']}/fields",
        json=_edit(note, translation="今晚的月亮很亮。"),
    )
    assert other.status_code == 200, other.text
    assert "is bright tonight." in other.json()["cards"][0]["back"]
    assert b"mp3:The moon is bright tonight." in await _media_bodies(api, other.json())


async def test_a_card_without_audio_is_edited_without_making_any(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    await _gemini(api)
    note = (
        await api.post("/api/cards/word", json={"text": "moon", "audio": False})
    ).json()["notes"][0]

    response = await api.put(
        f"/api/cards/drafts/{note['id']}/fields",
        json=_edit(note, sentence="The moon rose late."),
    )

    assert response.status_code == 200, response.text
    # "moon" is highlighted, so look for the rest of the sentence.
    assert "rose late." in response.json()["cards"][0]["back"]
    assert await _media_bodies(api, response.json()) == {_JPEG}


async def test_an_edit_the_card_cannot_hold_is_refused(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]
    url = f"/api/cards/drafts/{note['id']}/fields"

    blank = await api.put(url, json={"values": {"difficulty": " "}})
    none = await api.put(url, json={"values": {"examples": []}})
    gone = await api.put(
        "/api/cards/drafts/nope/fields", json={"values": {"difficulty": "A2"}}
    )

    assert blank.status_code == 422
    assert blank.json()["detail"] == {"code": "blank", "detail": "difficulty"}
    assert none.json()["detail"] == {"code": "too_few", "detail": "examples"}
    assert (gone.status_code, gone.json()["detail"]["code"]) == (404, "draft_gone")


async def test_phrase_and_sentence_drafts_are_edited_too(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps(TAKE_OFF)
    [phrase] = (await api.post("/api/cards/phrase", json={"text": "take off"})).json()[
        "notes"
    ]
    models["answer"] = json.dumps(OVERSLEPT)
    [sentence] = (
        await api.post(
            "/api/cards/sentence", json={"text": "I overslept this morning."}
        )
    ).json()["notes"]

    phrase_edit = await api.put(
        f"/api/cards/drafts/{phrase['id']}/fields",
        json={
            "values": {
                "associations": ["land", "touch down"],
                **_edit(phrase, sentence="Our flight took off late.")["values"],
            }
        },
    )
    sentence_edit = await api.put(
        f"/api/cards/drafts/{sentence['id']}/fields",
        json={"values": {"native_sentence": "我今早睡过头了。", "notes": []}},
    )

    assert phrase_edit.status_code == 200, phrase_edit.text
    back = phrase_edit.json()["cards"][0]["back"]
    assert "touch down" in back and "Our flight took off late." in back
    assert await _media_bodies(api, phrase_edit.json()) == {
        b"mp3:take off",
        b"mp3:Our flight took off late.",
    }
    assert sentence_edit.status_code == 200, sentence_edit.text
    card = sentence_edit.json()["cards"][0]
    assert "我今早睡过头了。" in card["front"]
    assert "oversleep" not in card["back"]


async def test_saving_an_edited_note_again_replaces_its_audio_in_anki(
    api: httpx.AsyncClient, models: dict[str, Any], ankiweb: dict[str, Any]
) -> None:
    await builtin(api)
    await login(api)
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]
    first = (await api.post(f"/api/cards/drafts/{note['id']}/save")).json()

    edited = await api.put(
        f"/api/cards/drafts/{note['id']}/fields",
        json=_edit(note, sentence="The moon rose late.", translation="月亮升得很晚。"),
    )
    again = await api.post(f"/api/cards/drafts/{note['id']}/save")

    assert edited.status_code == 200, edited.text
    assert edited.json()["note_id"] == first["note_id"]
    assert again.json()["note_id"] == first["note_id"]
    runtime = get_shared_runtime()
    assert runtime is not None

    def stored(col: Any) -> tuple[str, bytes]:
        examples = col.get_note(first["note_id"])["examples"]
        name = examples.split("[sound:")[1].split("]")[0]
        with open(os.path.join(col.media.dir(), name), "rb") as file:
            return examples, file.read()

    examples, audio = await runtime.submit(stored)
    assert "rose late." in examples and "月亮升得很晚。" in examples
    assert audio == b"mp3:The moon rose late."


# -- STEM -------------------------------------------------------------------

NEWTON = {
    "card_type": "formula",
    "front": "Newton's second law?",
    "latex": "F = ma",
    "meaning": "Net force equals mass times acceleration.",
    "variables": [{"symbol": "F", "description": "net force"}],
    "conditions": "Inertial frame.",
    "derivation": "",
    "tags": ["Physics", "Classical Mechanics"],
    "image_description": "A block pushed by an arrow labelled F",
}

ENTROPY = {
    "card_type": "concept",
    "front": "What is entropy?",
    "back_brief": "A measure of disorder.",
    "back_detail": "",
    "tags": ["Physics"],
    "image_description": None,
}


def _unversioned(note: dict) -> str:
    """The note's cards without media revisions (each change bumps them)."""
    return re.sub(r"\?v=\d+", "", json.dumps(note["cards"]))


async def _stem(api: httpx.AsyncClient, models: dict[str, Any], **body: Any) -> dict:
    models["answer"] = json.dumps(body.pop("answer", NEWTON))
    response = await api.post("/api/cards/stem", json={"text": "F=ma", **body})
    assert response.status_code == 200, response.text
    [note] = response.json()["notes"]
    return note


@pytest.mark.usefixtures("english_cards")
async def test_a_stem_card_previews_its_type_with_math_tags_and_diagram(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    note = await _stem(api, models)

    # Auto: one call to classify, one to write the card.
    assert len(models["prompts"]) == 2
    assert (note["kind"], note["headword"], note["variant"]) == (
        "stem",
        "Newton's second law?",
        "formula",
    )
    assert (note["note_type"], note["deck"]) == (
        "AINote STEM Formula",
        "AnkiNote::Knowledge",
    )
    assert note["gaps"] == [] and note["can_undo"] is False
    [card] = note["cards"]
    assert card["name"] == "Card 1"
    assert "Newton's second law?" in card["front"]
    assert r"\[F = ma\]" in card["back"]
    assert "Physics Classical_Mechanics AI-generated" in card["back"]
    assert ".stage-card" in note["css"]
    assert [f["key"] for f in note["form"]][:2] == ["front", "latex"]
    assert await _media_bodies(api, note) == {_PNG}


async def test_a_chosen_stem_type_skips_classifying(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    note = await _stem(api, models, card_type="formula")

    assert len(models["prompts"]) == 1
    assert note["variant"] == "formula"


async def test_a_word_asked_about_as_knowledge_offers_its_word_card(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    await _gemini(api)
    item = {"kind": "word", "text": "serendipity"}
    answers = iter(
        [{"card_type": "concept", "language_item": item}, {**ENTROPY, "front": "?"}]
    )
    systems: list[str] = []

    async def acompletion(**kwargs: Any) -> Any:
        systems.append(kwargs["messages"][0]["content"])
        return _completion(json.dumps(next(answers)))

    monkeypatch.setattr("ankinote.services.ai.acompletion", acompletion)

    response = await api.post("/api/cards/stem", json={"text": "serendipity"})

    assert response.status_code == 200, response.text
    # The classifier knows the language being learned; the card is still made.
    assert "The learner is learning" in systems[0]
    assert len(response.json()["notes"]) == 1
    assert response.json()["issues"] == [
        {"kind": "word_card", "note": "", "correction": "serendipity", "parts": []}
    ]


async def test_stem_thinks_at_medium_unless_another_level_is_chosen(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    await _stem(api, models, card_type="formula")
    high = await _stem(api, models, card_type="formula", thinking="high")
    off = await _stem(api, models, card_type="formula", thinking="off")

    assert models["efforts"] == ["medium", "high", "none"]
    # A rewrite thinks as hard as the card it rewrites.
    rewritten = await api.post(
        f"/api/cards/drafts/{high['id']}/rewrite", json={"instruction": "simpler"}
    )
    assert rewritten.status_code == 200, rewritten.text
    assert models["efforts"][-1] == "high"
    # So does a LaTeX fix, and a card made with thinking off stays off.
    fixed = await api.post(
        f"/api/cards/drafts/{off['id']}/fix-latex",
        json={"errors": [{"tex": r"\[F = ma", "message": ""}]},
    )
    assert fixed.status_code == 200, fixed.text
    assert models["efforts"][-1] == "none"


async def test_stem_on_a_custom_endpoint_keeps_the_model_default(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    route = {"provider": "custom", "model": "m", "base_url": "http://local.test/v1"}
    response = await api.put("/api/models", json={"text": route})
    assert response.status_code == 200, response.text

    await _stem(api, models, card_type="formula", image=False)
    await _stem(api, models, card_type="formula", image=False, thinking="low")

    assert models["efforts"] == [None, "low"]


async def test_thinking_is_one_of_the_known_levels(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    response = await api.post(
        "/api/cards/stem", json={"text": "F=ma", "thinking": "max"}
    )

    assert response.status_code == 422


async def test_a_stem_card_without_an_image_model_has_no_diagram_or_gap(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api, image=False)

    note = await _stem(api, models)

    assert note["gaps"] == []
    assert "<img" not in note["cards"][0]["back"]


async def test_a_stem_question_may_be_longer_than_a_word(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    problem = "A block of mass 2 kg is pushed. " * 15

    word = await api.post("/api/cards/word", json={"text": problem})
    stem = await _stem(api, models, text=problem)

    assert word.status_code == 422
    assert word.json()["detail"] == {"code": "too_long", "detail": "300"}
    assert stem["kind"] == "stem"


@pytest.mark.parametrize(
    ("kind", "answer", "text", "context"),
    [
        ("word", [MOON], "moon", "The moon is bright tonight."),
        ("phrase", TAKE_OFF, "takes … off", "The plane takes off at six."),
    ],
)
async def test_a_context_sentence_reaches_the_model(
    api: httpx.AsyncClient,
    models: dict[str, Any],
    kind: str,
    answer: Any,
    text: str,
    context: str,
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps(answer)

    response = await api.post(
        f"/api/cards/{kind}", json={"text": text, "context": f"  {context} "}
    )

    assert response.status_code == 200, response.text
    prompt = models["prompts"][0]
    assert prompt.startswith(f"{kind.capitalize()}: {text}\n")
    assert prompt.endswith(f"\nContext: {context}")
    assert "## Context sentence" in models["calls"][0][0]["content"]


async def test_a_blank_context_is_no_context(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    await api.post("/api/cards/word", json={"text": "moon"})
    await api.post("/api/cards/word", json={"text": "moon", "context": " "})

    assert models["prompts"][0] == models["prompts"][1]
    assert "Context:" not in models["prompts"][1]
    assert models["calls"][0][0] == models["calls"][1][0]


@pytest.mark.parametrize("kind", ["sentence", "stem"])
async def test_only_words_and_phrases_take_a_context(
    api: httpx.AsyncClient, models: dict[str, Any], kind: str
) -> None:
    await _gemini(api)

    response = await api.post(
        f"/api/cards/{kind}", json={"text": "F=ma", "context": "Newton: F=ma."}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "context_not_supported"
    assert models["prompts"] == []


async def test_a_context_has_its_own_length_limit(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    sentence = "We sat on the bank of the river. " * 40

    response = await api.post(
        "/api/cards/word", json={"text": "bank", "context": sentence}
    )

    assert response.status_code == 422
    assert response.json()["detail"] == {"code": "context_too_long", "detail": "1000"}


async def test_a_live_preview_shows_unapplied_edits_and_keeps_the_draft(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = await _stem(api, models)
    url = f"/api/cards/drafts/{note['id']}"

    live = await api.post(f"{url}/preview", json={"values": {"latex": "E = mc^2"}})
    blank = await api.post(f"{url}/preview", json={"values": {"latex": " "}})
    unchanged = await api.post(f"{url}/preview", json={"values": {}})

    assert live.status_code == 200, live.text
    [card] = live.json()["cards"]
    assert r"\[E = mc^2\]" in card["back"]
    assert "<img" in card["back"]  # the diagram stays
    assert blank.status_code == 422
    assert blank.json()["detail"] == {"code": "blank", "detail": "latex"}
    assert unchanged.json()["cards"] == note["cards"]


async def test_only_stem_drafts_have_a_live_preview_and_rewrite(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]
    url = f"/api/cards/drafts/{note['id']}"

    preview = await api.post(f"{url}/preview", json={"values": {}})
    rewrite = await api.post(f"{url}/rewrite", json={"instruction": "shorter"})

    assert preview.status_code == rewrite.status_code == 409
    assert preview.json()["detail"]["code"] == "not_supported"


async def test_a_rewrite_replaces_the_card_and_undo_brings_it_back(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = await _stem(api, models)
    url = f"/api/cards/drafts/{note['id']}"
    models["answer"] = json.dumps(ENTROPY)

    rewritten = await api.post(
        f"{url}/rewrite", json={"instruction": "讲概念", "card_type": "concept"}
    )

    assert rewritten.status_code == 200, rewritten.text
    out = rewritten.json()
    assert (out["id"], out["variant"], out["note_type"]) == (
        note["id"],
        "concept",
        "AINote STEM Concept",
    )
    assert out["can_undo"] is True
    assert "Instruction: 讲概念" in models["prompts"][-1]
    assert '"latex": "F = ma"' in models["prompts"][-1]
    assert "<img" not in out["cards"][0]["back"]

    undone = await api.post(f"{url}/undo")
    again = await api.post(f"{url}/undo")

    assert undone.json()["variant"] == "formula"
    assert _unversioned(undone.json()) == _unversioned(note)
    assert undone.json()["can_undo"] is False
    assert again.status_code == 409
    assert again.json()["detail"]["code"] == "nothing_to_undo"


async def test_a_rewrite_needs_an_instruction_or_another_type(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = await _stem(api, models)
    url = f"/api/cards/drafts/{note['id']}/rewrite"

    blank = await api.post(url, json={"instruction": "  "})
    same = await api.post(url, json={"card_type": "formula"})

    assert blank.status_code == same.status_code == 422
    assert blank.json()["detail"] == {"code": "blank", "detail": "instruction"}


async def test_a_failed_rewrite_leaves_the_draft_as_it_was(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = await _stem(api, models)
    models["answer"] = "not json"

    response = await api.post(
        f"/api/cards/drafts/{note['id']}/rewrite", json={"instruction": "x"}
    )
    undo = await api.post(f"/api/cards/drafts/{note['id']}/undo")

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "bad_output"
    assert undo.status_code == 409


async def test_fix_latex_sends_the_preview_errors_and_can_be_undone(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = await _stem(api, models, answer={**NEWTON, "latex": r"F = m\frac{dv}{dt"})
    url = f"/api/cards/drafts/{note['id']}"
    models["answer"] = json.dumps({**NEWTON, "latex": r"F = m\frac{dv}{dt}"})

    fixed = await api.post(
        f"{url}/fix-latex",
        json={"errors": [{"tex": r"\[F = m\frac{dv}{dt", "message": ""}]},
    )

    assert fixed.status_code == 200, fixed.text
    out = fixed.json()
    assert out["id"] == note["id"] and out["variant"] == "formula"
    assert r"\[F = m\frac{dv}{dt}\]" in out["cards"][0]["back"]
    assert "<img" in out["cards"][0]["back"]  # the diagram stays
    assert "- `\\[F = m\\frac{dv}{dt` (not closed" in models["prompts"][-1]
    assert out["can_undo"] is True
    undone = await api.post(f"{url}/undo")
    assert _unversioned(undone.json()) == _unversioned(note)


async def test_fix_latex_needs_errors_and_a_stem_draft(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    word = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]
    stem = await _stem(api, models)
    errors = {"errors": [{"tex": "x", "message": "m"}]}

    none = await api.post(
        f"/api/cards/drafts/{stem['id']}/fix-latex", json={"errors": []}
    )
    other = await api.post(f"/api/cards/drafts/{word['id']}/fix-latex", json=errors)

    assert none.status_code == 422
    assert other.status_code == 409
    assert other.json()["detail"]["code"] == "not_supported"


async def test_an_edit_can_be_undone_for_every_kind(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]
    url = f"/api/cards/drafts/{note['id']}"

    edited = await api.put(f"{url}/fields", json={"values": {"difficulty": "A2"}})
    undone = await api.post(f"{url}/undo")

    assert edited.json()["can_undo"] is True
    assert _unversioned(undone.json()) == _unversioned(note)


async def test_a_saved_stem_card_with_a_new_front_updates_the_same_note(
    api: httpx.AsyncClient, models: dict[str, Any], ankiweb: dict[str, Any]
) -> None:
    await builtin(api)
    await login(api)
    await _gemini(api, image=False)
    note = await _stem(api, models)
    url = f"/api/cards/drafts/{note['id']}"
    first = (await api.post(f"{url}/save")).json()

    edited = await api.put(
        f"{url}/fields", json={"values": {"front": "State Newton's second law."}}
    )
    again = await api.post(f"{url}/save")

    assert edited.status_code == 200, edited.text
    assert first["deck"] == "AnkiNote::Knowledge"
    assert again.json()["note_id"] == first["note_id"]
    runtime = get_shared_runtime()
    assert runtime is not None
    stored = await runtime.submit(lambda col: col.get_note(first["note_id"]))
    assert stored["front"] == "State Newton's second law."
    assert sorted(stored.tags) == ["AI-generated", "Classical_Mechanics", "Physics"]


async def test_a_saved_stem_card_made_again_updates_the_same_note(
    api: httpx.AsyncClient, models: dict[str, Any], ankiweb: dict[str, Any]
) -> None:
    """Regenerate on a saved row: the new card replaces the saved note, even
    with a new front, and keeps its type rather than being sorted again."""
    await builtin(api)
    await login(api)
    await _gemini(api, image=False)
    note = await _stem(api, models)
    first = (await api.post(f"/api/cards/drafts/{note['id']}/save")).json()
    models["prompts"].clear()

    again = await _stem(
        api,
        models,
        answer={**NEWTON, "front": "State Newton's second law."},
        replaces=note["id"],
    )
    saved = (await api.post(f"/api/cards/drafts/{again['id']}/save")).json()

    assert len(models["prompts"]) == 1  # the saved card's type, no classifying
    assert saved["note_id"] == first["note_id"]
    runtime = get_shared_runtime()
    assert runtime is not None
    stored = await runtime.submit(lambda col: col.get_note(first["note_id"]))
    assert stored["front"] == "State Newton's second law."


async def test_only_a_stem_card_replaces_a_draft(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api, image=False)

    response = await api.post(
        "/api/cards/word", json={"text": "bank", "replaces": "abc"}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "replaces_not_supported"


# -- STEM from a picture ----------------------------------------------------

PICTURE = b"\x89PNG-a-photographed-problem"
PICTURE_B64 = base64.b64encode(PICTURE).decode()
REFERENCE = {"data": PICTURE_B64, "mime": "image/png"}


def _attached(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The picture parts of the last user message."""
    content = messages[-1]["content"]
    return [
        part for part in content if isinstance(content, list) and "image_url" in part
    ]


async def _post_picture(api: httpx.AsyncClient, **body: Any) -> httpx.Response:
    return await api.post(
        "/api/cards/stem", json={"reference_image": REFERENCE, **body}
    )


async def test_a_stem_card_can_be_made_from_a_picture_alone(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps(NEWTON)

    response = await _post_picture(api, card_type="formula")

    assert response.status_code == 200, response.text
    [part] = _attached(models["calls"][-1])
    assert part["image_url"]["url"] == f"data:image/png;base64,{PICTURE_B64}"
    assert "attached picture" in models["prompts"][-1][0]["text"]


async def test_a_picture_goes_with_the_text_that_came_with_it(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps(NEWTON)

    response = await _post_picture(api, text="Solve part (b)", card_type="formula")

    assert response.status_code == 200, response.text
    assert "Solve part (b)" in models["prompts"][-1][0]["text"]


async def test_a_stem_request_needs_text_or_a_picture(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    response = await api.post("/api/cards/stem", json={"text": "   "})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "empty"
    assert models["calls"] == []


async def test_a_picture_is_only_for_stem(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    response = await api.post(
        "/api/cards/word", json={"text": "moon", "reference_image": REFERENCE}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "image_not_supported"
    assert models["calls"] == []


@pytest.mark.parametrize(
    "reference",
    [
        {"data": "not base64 !!", "mime": "image/png"},
        {"data": "", "mime": "image/png"},
        {"data": PICTURE_B64, "mime": "image/gif"},
    ],
)
async def test_an_unreadable_picture_is_refused(
    api: httpx.AsyncClient, models: dict[str, Any], reference: dict[str, str]
) -> None:
    await _gemini(api)

    response = await api.post(
        "/api/cards/stem", json={"text": "x", "reference_image": reference}
    )

    assert response.status_code == 422
    assert models["calls"] == []


async def test_a_picture_over_the_limit_is_refused(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    await _gemini(api)
    monkeypatch.setattr(cards_api, "_PICTURE_LIMIT", 10)

    response = await _post_picture(api)

    assert response.status_code == 422
    assert response.json()["detail"] == {"code": "image_too_big", "detail": "10"}


async def test_a_stem_question_may_run_to_four_thousand_characters(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    ok = await _stem(api, models, text="x" * 4000)
    over = await api.post("/api/cards/stem", json={"text": "x" * 4001})

    assert ok["kind"] == "stem"
    assert over.status_code == 422


async def test_a_model_that_cannot_read_pictures_is_not_asked_to(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    await _gemini(api)
    monkeypatch.setattr(cards_api, "vision_support", lambda _profile: "no")

    refused = await _post_picture(api)
    typed = await _stem(api, models)

    assert refused.status_code == 409
    assert refused.json()["detail"]["code"] == "no_vision"
    assert typed["kind"] == "stem"  # text alone still works


async def test_a_provider_that_rejects_the_picture_says_so(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = litellm.BadRequestError(
        "image input is not supported", model="m", llm_provider="openai"
    )

    with_picture = await _post_picture(api)
    without = await api.post("/api/cards/stem", json={"text": "F=ma"})

    assert with_picture.status_code == 502
    assert with_picture.json()["detail"]["code"] == "no_vision"
    assert without.json()["detail"]["code"] == "error"


async def test_a_rewrite_reads_the_original_picture_again(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps(NEWTON)
    note = (await _post_picture(api, card_type="formula")).json()["notes"][0]
    url = f"/api/cards/drafts/{note['id']}"

    await api.post(f"{url}/rewrite", json={"instruction": "shorter"})
    rewrite_call = models["calls"][-1]
    await api.post(
        f"{url}/fix-latex", json={"errors": [{"tex": "F = ma", "message": ""}]}
    )
    fix_call = models["calls"][-1]

    for call in (rewrite_call, fix_call):
        [part] = _attached(call)
        assert PICTURE_B64 in part["image_url"]["url"]


async def test_a_rewrite_leaves_the_picture_out_once_the_model_cannot_read_it(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps(NEWTON)
    note = (await _post_picture(api, card_type="formula")).json()["notes"][0]
    monkeypatch.setattr(cards_api, "vision_support", lambda _profile: "no")

    response = await api.post(
        f"/api/cards/drafts/{note['id']}/rewrite", json={"instruction": "shorter"}
    )

    assert response.status_code == 200, response.text
    assert _attached(models["calls"][-1]) == []


@pytest.mark.parametrize("reason", ["unreadable", "no_question", "several"])
async def test_a_photo_the_model_cannot_use_is_refused_with_the_reason(
    api: httpx.AsyncClient, models: dict[str, Any], reason: str
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps({"picture_problem": reason})

    response = await _post_picture(api, card_type="example")

    assert response.status_code == 422
    assert response.json()["detail"] == {"code": "picture_unusable", "detail": reason}
    assert (await api.get("/api/cards/drafts")).json()["rows"] == []


async def test_auto_refuses_the_photo_before_making_the_card(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps({"picture_problem": "several"})

    response = await _post_picture(api)

    assert response.json()["detail"] == {
        "code": "picture_unusable",
        "detail": "several",
    }
    assert len(models["calls"]) == 1  # the classification; no card asked for


async def test_only_a_new_card_from_a_photo_may_be_refused(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps(NEWTON)
    note = (await _post_picture(api, card_type="formula")).json()["notes"][0]
    await api.post(
        f"/api/cards/drafts/{note['id']}/rewrite", json={"instruction": "shorter"}
    )
    await _stem(api, models, card_type="formula")

    first, rewrite, typed = (_text_of(prompt) for prompt in models["prompts"])
    assert "picture_problem" in first
    assert "picture_problem" not in rewrite
    assert "picture_problem" not in typed


async def test_a_refusal_without_a_photo_is_a_bad_answer(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps({"picture_problem": "unreadable"})

    response = await api.post(
        "/api/cards/stem", json={"text": "F=ma", "card_type": "formula"}
    )

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "bad_output"


def _text_of(prompt: str | list[dict[str, Any]]) -> str:
    """A user message's text, with or without a picture beside it."""
    if isinstance(prompt, str):
        return prompt
    return "".join(part.get("text", "") for part in prompt)


# -- Drafts kept across reloads and restarts ---------------------------------


def _restart() -> None:
    """Forget the drafts in memory, as a new server process would."""
    drafts.store_at.cache_clear()


async def _kept(api: httpx.AsyncClient) -> list[dict[str, Any]]:
    response = await api.get("/api/cards/drafts")
    assert response.status_code == 200, response.text
    return response.json()["rows"]


async def test_an_unsaved_word_comes_back_after_a_restart(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    sent = {"text": " moon ", "context": "The moon rose.", "as_typed": True}
    note = (await api.post("/api/cards/word", json=sent)).json()["notes"][0]
    _restart()

    [row] = await _kept(api)

    assert (row["kind"], row["text"]) == ("word", "moon")
    assert (row["context"], row["as_typed"]) == ("The moon rose.", True)
    assert row["picture"] is None and row["issues"] == []
    [kept] = row["notes"]
    assert kept == note
    assert await _media_bodies(api, kept) == {
        b"mp3:moon",
        b"mp3:The moon is bright tonight.",
        _JPEG,
    }


async def test_rows_come_back_in_the_order_they_were_made(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api, image=False)
    word = (await api.post("/api/cards/word", json={"text": "moon"})).json()
    models["answer"] = json.dumps(TAKE_OFF)
    phrase = (await api.post("/api/cards/phrase", json={"text": "take off"})).json()
    models["answer"] = json.dumps(OVERSLEPT)
    sentence = await api.post("/api/cards/sentence", json={"text": "I overslept."})
    _restart()

    rows = await _kept(api)

    assert [r["text"] for r in rows] == ["moon", "take off", "I overslept."]
    made = [word["notes"], phrase["notes"], sentence.json()["notes"]]
    assert [r["notes"] for r in rows] == made


async def test_the_problems_seen_in_a_line_come_back_with_it(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api, image=False)
    text = "I overslept. The bus was late."
    issue = {"kind": "several", "note": "两个句子。", "parts": ["a.", "b."]}
    models["answer"] = json.dumps(
        {**OVERSLEPT, "target_sentence": text, "input_issues": [issue]}
    )
    made = (await api.post("/api/cards/sentence", json={"text": text})).json()
    _restart()

    [row] = await _kept(api)

    assert row["issues"] == made["issues"] != []


async def test_an_edit_and_its_undo_survive_a_restart(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]
    url = f"/api/cards/drafts/{note['id']}"
    edited = (
        await api.put(f"{url}/fields", json={"values": {"difficulty": "A2"}})
    ).json()
    _restart()

    [row] = await _kept(api)
    undone = await api.post(f"{url}/undo")

    assert row["notes"] == [edited] and edited["can_undo"] is True
    assert undone.status_code == 200, undone.text
    assert _unversioned(undone.json()) == _unversioned(note)
    assert undone.json()["can_undo"] is False
    assert await _media_bodies(api, undone.json()) == await _media_bodies(api, note)


async def test_a_discarded_draft_is_gone_for_good(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]
    url = f"/api/cards/drafts/{note['id']}"

    response = await api.delete(url)
    again = await api.delete(url)
    _restart()

    assert response.status_code == 200, response.text
    assert again.status_code == 200
    assert await _kept(api) == []
    assert (await api.post(f"{url}/undo")).json()["detail"]["code"] == "draft_gone"
    assert not list((drafts.store().path).iterdir())


async def test_a_saved_draft_stays_out_until_it_changes_again(
    api: httpx.AsyncClient, models: dict[str, Any], ankiweb: dict[str, Any]
) -> None:
    await builtin(api)
    await login(api)
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]
    url = f"/api/cards/drafts/{note['id']}"

    saved = (await api.post(f"{url}/save")).json()
    _restart()
    after_save = await _kept(api)
    await api.put(f"{url}/fields", json={"values": {"difficulty": "A2"}})
    _restart()
    [row] = await _kept(api)
    again = (await api.post(f"{url}/save")).json()

    assert after_save == []
    assert row["notes"][0]["note_id"] == saved["note_id"]
    assert again["note_id"] == saved["note_id"]
    assert await _kept(api) == []


async def test_a_draft_whose_save_failed_comes_back(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await builtin(api)
    await _gemini(api)
    note = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"][0]

    response = await api.post(f"/api/cards/drafts/{note['id']}/save")
    _restart()

    assert response.json()["detail"]["code"] == "write_blocked"
    assert [r["notes"] for r in await _kept(api)] == [[note]]


async def test_a_stem_draft_keeps_its_picture_type_and_diagram(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps(NEWTON)
    response = await _post_picture(api, card_type="formula", thinking="high")
    note = response.json()["notes"][0]
    _restart()

    [row] = await _kept(api)
    await api.post(
        f"/api/cards/drafts/{note['id']}/rewrite", json={"instruction": "shorter"}
    )

    assert row["picture"] == REFERENCE
    assert (row["card_type"], row["thinking"], row["text"]) == ("formula", "high", "")
    assert row["notes"] == [note]
    assert await _media_bodies(api, note) == {_PNG}
    [part] = _attached(models["calls"][-1])
    assert PICTURE_B64 in part["image_url"]["url"]
    assert models["efforts"][-1] == models["efforts"][0]


async def test_a_saved_stem_card_made_again_after_a_restart_updates_its_note(
    api: httpx.AsyncClient, models: dict[str, Any], ankiweb: dict[str, Any]
) -> None:
    await builtin(api)
    await login(api)
    await _gemini(api, image=False)
    note = await _stem(api, models)
    first = (await api.post(f"/api/cards/drafts/{note['id']}/save")).json()
    _restart()

    again = await _stem(
        api,
        models,
        answer={**NEWTON, "front": "State Newton's second law."},
        replaces=note["id"],
    )
    saved = (await api.post(f"/api/cards/drafts/{again['id']}/save")).json()

    assert saved["note_id"] == first["note_id"]


async def test_a_draft_that_cannot_be_read_is_left_out(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    """A damaged file, or one a newer release wrote, doesn't hide the rest."""
    await _gemini(api)
    await api.post("/api/cards/word", json={"text": "moon"})
    folder = drafts.store().path
    for name, text in (("damaged", "{not json"), ("newer", '{"version": 99}')):
        (folder / name).mkdir()
        (folder / name / "draft.json").write_text(text)
    _restart()

    rows = await _kept(api)

    assert [r["text"] for r in rows] == ["moon"]
    assert (folder / "newer" / "draft.json").exists()


async def test_only_the_newest_drafts_are_kept(
    api: httpx.AsyncClient, models: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(drafts, "DRAFT_LIMIT", 2)
    await _gemini(api, image=False)
    for _ in range(3):
        await api.post("/api/cards/word", json={"text": "moon"})
    _restart()

    rows = await _kept(api)

    assert len(rows) == 2
    assert len(list(drafts.store().path.iterdir())) == 2


@pytest.mark.parametrize("card_type", ["concept", "formula", "procedure", "example"])
async def test_every_stem_type_comes_back_after_a_restart(
    api: httpx.AsyncClient, models: dict[str, Any], card_type: str
) -> None:
    await _gemini(api)
    note = await _stem(api, models, answer=STEM[card_type], card_type=card_type)
    _restart()

    [row] = await _kept(api)

    assert row["notes"] == [note]


DREAM_SENSES = {
    "lemma": "dream",
    "senses": [
        {"part_of_speech": "noun", "gloss": "梦", "pick": True},
        {"part_of_speech": "verb", "gloss": "做梦", "pick": False},
        {"part_of_speech": "noun", "gloss": "梦想", "pick": True},
    ],
}


async def test_a_words_senses_are_listed_before_its_card(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = json.dumps(DREAM_SENSES)

    response = await api.post("/api/cards/word/senses", json={"text": " dream "})

    assert response.status_code == 200, response.text
    assert response.json() == {
        "lemma": "dream",
        "senses": [
            {"gloss": "梦", "part_of_speech": "noun", "pick": True},
            {"gloss": "梦想", "part_of_speech": "noun", "pick": True},
            {"gloss": "做梦", "part_of_speech": "verb", "pick": False},
        ],
    }
    assert models["prompts"][0].startswith("Word: dream\n")
    assert "# Senses of a word" in models["calls"][0][0]["content"]


@pytest.mark.parametrize("kind", ["sentence", "stem"])
async def test_only_words_and_phrases_list_senses(
    api: httpx.AsyncClient, models: dict[str, Any], kind: str
) -> None:
    await _gemini(api)

    response = await api.post(f"/api/cards/{kind}/senses", json={"text": "F=ma"})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "senses_not_supported"
    assert models["prompts"] == []


async def test_a_senses_answer_that_is_not_a_list_is_bad_output(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    models["answer"] = "no list here"

    response = await api.post("/api/cards/phrase/senses", json={"text": "set off"})

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "bad_output"


async def test_chosen_senses_reach_the_model_and_come_back_after_a_restart(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    senses = [
        {"gloss": "月亮", "part_of_speech": "noun"},
        {"gloss": " 月份 ", "part_of_speech": None},
    ]

    response = await api.post(
        "/api/cards/word", json={"text": "moon", "senses": senses}
    )

    assert response.status_code == 200, response.text
    assert models["prompts"][0].endswith("\nSenses:\n- noun: 月亮\n- 月份")
    assert "## Chosen senses" in models["calls"][0][0]["content"]
    _restart()
    [row] = await _kept(api)
    assert row["senses"] == [
        {"gloss": "月亮", "part_of_speech": "noun"},
        {"gloss": "月份", "part_of_speech": None},
    ]


async def test_no_senses_is_the_models_own(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)

    await api.post("/api/cards/word", json={"text": "moon"})
    await api.post("/api/cards/word", json={"text": "moon", "senses": []})

    assert models["prompts"][0] == models["prompts"][1]
    assert models["calls"][0][0] == models["calls"][1][0]
    assert all(row["senses"] == [] for row in await _kept(api))


async def test_senses_and_a_context_sentence_dont_go_together(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _gemini(api)
    body = {"text": "moon", "context": "The moon rose.", "senses": [{"gloss": "月亮"}]}

    response = await api.post("/api/cards/word", json=body)
    sentence = await api.post(
        "/api/cards/sentence", json={"text": "Hi.", "senses": [{"gloss": "你好"}]}
    )

    assert response.json()["detail"]["code"] == "senses_with_context"
    assert sentence.json()["detail"]["code"] == "senses_not_supported"
    assert models["prompts"] == []
