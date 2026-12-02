"""Monolingual cards through the web API (#4): English → English.

Contract: docs/plans/monolingual-cards.md.
"""

import json
from typing import Any

import httpx
import pytest

from ankinote import consts
from ankinote.consts import Language
from ankinote.model_presets import PRESETS
from ankinote.services.anki_factory import create_anki_client
from ankinote.web import cards_api, drafts
from tests.web.anki_fakes import builtin, login

GEMINI = PRESETS["gemini"]

RELUCTANT = {
    "lemma": "reluctant",
    "part_of_speech": "adjective",
    "pronunciation": "/rɪˈlʌktənt/",
    "difficulty": "B2",
    "core_meaning": {
        "definition": "not wanting to do something",
        "is_visualizable": False,
        "image_prompt": None,
    },
    "examples": [
        {
            "sentence": "He was reluctant to leave the party.",
            "highlights": ["reluctant"],
        }
    ],
    "collocations": ["reluctant to admit"],
    "confusions": [],
    "etymology_or_memory": None,
}

RUN_OUT_OF = {
    "phrase": "run out of",
    "difficulty": "B1",
    "core_meaning": {"definition": "to have none left"},
    "supporting_meanings": [],
    "examples": [
        {"sentence": "We ran out of milk.", "highlights": ["ran out of"]},
    ],
    "usage_pattern": "run out of + something",
    "production_hint": "use all of something so that none is left",
    "confusions": [],
    "etymology_or_memory": None,
    "associations": ["use up"],
}

WORD_FORM = [
    "pronunciation",
    "difficulty",
    "core_meaning.definition",
    "morphology",
    "examples",
    "collocations",
    "confusions",
    "etymology_or_memory",
]

PHRASE_FORM = [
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


def _completion(text: str) -> Any:
    message = type("M", (), {"content": text})
    choice = type("C", (), {"message": message})
    return type("R", (), {"choices": [choice]})


class FakeSpeech:
    async def synthesize(self, text: str) -> bytes:
        return f"mp3:{text}".encode()

    async def warmup(self) -> None: ...

    def clear_cache(self) -> None: ...


@pytest.fixture
def models(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Fake text answers (``answer``) and speech; the messages sent in ``calls``."""
    state: dict[str, Any] = {"answer": json.dumps([RELUCTANT]), "calls": []}

    async def acompletion(**kwargs: Any) -> Any:
        state["calls"].append(kwargs["messages"])
        return _completion(state["answer"])

    monkeypatch.setattr("ankinote.services.ai.acompletion", acompletion)
    monkeypatch.setattr(cards_api, "configured_speech_service", lambda *_: FakeSpeech())
    return state


async def _setup(api: httpx.AsyncClient, native: str = "English") -> None:
    route = {"provider": "gemini", "api_key": "AIza-test-key-1234"}
    response = await api.put(
        "/api/models", json={"text": {**route, "model": GEMINI.models["text"]}}
    )
    assert response.status_code == 200, response.text
    response = await api.patch(
        "/api/settings",
        json={"native_language": native, "target_language": "English"},
    )
    assert response.status_code == 200, response.text


def _card(note: dict, name: str) -> dict[str, str]:
    return next(card for card in note["cards"] if card["name"] == name)


# ---- languages ----------------------------------------------------------------


async def test_languages_mark_the_monolingual_targets(api: httpx.AsyncClient) -> None:
    body = (await api.get("/api/languages")).json()

    flags = {t["id"]: t["monolingual"] for t in body["targets"]}
    assert flags["English"] is True
    assert [lang for lang, on in flags.items() if on] == ["English"]


async def test_languages_follow_the_server_list(
    api: httpx.AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The web app reads the list from the server; adding a language is one entry."""
    monkeypatch.setattr(
        consts, "MONOLINGUAL_TARGETS", frozenset({Language.ENGLISH, Language.FRENCH})
    )
    monkeypatch.setitem(consts.LANGUAGE_PAIRS, Language.FRENCH, (Language.FRENCH,))

    body = (await api.get("/api/languages")).json()

    flags = {t["id"]: t["monolingual"] for t in body["targets"]}
    assert [lang for lang, on in flags.items() if on] == ["English", "French"]


async def test_english_can_be_the_card_language_for_english(
    api: httpx.AsyncClient,
) -> None:
    response = await api.patch(
        "/api/settings",
        json={"native_language": "English", "target_language": "English"},
    )

    assert response.status_code == 200, response.text
    body = (await api.get("/api/languages")).json()
    assert (body["native"], body["target"]) == ("English", "English")


async def test_other_languages_still_cant_be_learned_in_themselves(
    api: httpx.AsyncClient,
) -> None:
    response = await api.patch(
        "/api/settings",
        json={"native_language": "Japanese", "target_language": "Japanese"},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "same_language"


# ---- words --------------------------------------------------------------------


async def test_monolingual_word_draft(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _setup(api)

    response = await api.post("/api/cards/word", json={"text": "reluctant"})

    assert response.status_code == 200, response.text
    [note] = response.json()["notes"]
    assert (note["headword"], note["variant"]) == ("reluctant", "adjective")
    assert (note["note_type"], note["deck"]) == ("AINote Word V2", "AnkiNote::Words")
    assert [f["key"] for f in note["form"]] == WORD_FORM
    system = models["calls"][0][0]["content"]
    assert '"native_text"' not in system and '"translation"' not in system
    recall = _card(note, "Recall")
    assert "not wanting to do something" in recall["front"]
    assert "reluctant" not in recall["front"]
    recognition = _card(note, "Recognition")
    assert "He was" in recognition["back"]
    assert "example-translation" not in recognition["back"]


async def test_a_monolingual_word_draft_is_edited_and_saved(
    api: httpx.AsyncClient, models: dict[str, Any], ankiweb: dict[str, Any]
) -> None:
    await builtin(api)
    await login(api)
    await _setup(api)
    [note] = (await api.post("/api/cards/word", json={"text": "reluctant"})).json()[
        "notes"
    ]

    edited = await api.put(
        f"/api/cards/drafts/{note['id']}/fields",
        json={"values": {"core_meaning.definition": "not happy to do something"}},
    )
    saved = await api.post(f"/api/cards/drafts/{note['id']}/save")

    assert edited.status_code == 200, edited.text
    assert "not happy to do something" in _card(edited.json(), "Recall")["front"]
    assert saved.status_code == 200, saved.text
    found = await create_anki_client().notes.find(
        deck_name="AnkiNote::Words",
        unique_fields={"lemma": "reluctant", "part_of_speech": "adjective"},
    )
    assert found == saved.json()["note_id"]


async def test_a_monolingual_draft_has_no_translation_to_edit(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _setup(api)
    [note] = (await api.post("/api/cards/word", json={"text": "reluctant"})).json()[
        "notes"
    ]

    response = await api.put(
        f"/api/cards/drafts/{note['id']}/fields",
        json={"values": {"core_meaning.native_text": "不情愿的"}},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid"


async def test_bilingual_word_drafts_keep_their_form(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _setup(api, native="Chinese(Simplified)")
    models["answer"] = json.dumps(
        [
            {
                "lemma": "moon",
                "part_of_speech": "noun",
                "difficulty": "A1",
                "core_meaning": {"target_text": "the satellite", "native_text": "月亮"},
                "examples": [
                    {"sentence": "The moon is bright.", "translation": "月亮很亮。"}
                ],
            }
        ]
    )

    [note] = (await api.post("/api/cards/word", json={"text": "moon"})).json()["notes"]

    assert "core_meaning.native_text" in [f["key"] for f in note["form"]]


# ---- phrases and sentences ----------------------------------------------------


async def test_monolingual_phrase_draft(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _setup(api)
    models["answer"] = json.dumps(RUN_OUT_OF)

    response = await api.post("/api/cards/phrase", json={"text": "run out of"})

    assert response.status_code == 200, response.text
    [note] = response.json()["notes"]
    assert note["headword"] == "run out of"
    assert note["note_type"] == "AINote Phrase V2"
    assert [f["key"] for f in note["form"]] == PHRASE_FORM
    recall = _card(note, "Recall")
    assert "to have none left" in recall["front"]
    assert "run out of" not in recall["front"]


async def test_monolingual_drafts_come_back_after_a_restart(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _setup(api)
    word = (await api.post("/api/cards/word", json={"text": "reluctant"})).json()
    models["answer"] = json.dumps(RUN_OUT_OF)
    phrase = (await api.post("/api/cards/phrase", json={"text": "run out of"})).json()
    drafts.store_at.cache_clear()

    rows = (await api.get("/api/cards/drafts")).json()["rows"]

    assert [r["notes"] for r in rows] == [word["notes"], phrase["notes"]]
    assert [f["key"] for f in rows[0]["notes"][0]["form"]] == WORD_FORM


async def test_sentence_cards_refuse_a_monolingual_pair(
    api: httpx.AsyncClient, models: dict[str, Any]
) -> None:
    await _setup(api)

    response = await api.post(
        "/api/cards/sentence", json={"text": "I ran out of milk."}
    )

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "monolingual_sentence"
    assert models["calls"] == []


# ---- pairs no longer offered --------------------------------------------------


@pytest.mark.parametrize("kind", ["word", "phrase", "sentence"])
async def test_a_saved_pair_no_longer_offered_makes_no_cards(
    api: httpx.AsyncClient, models: dict[str, Any], kind: str
) -> None:
    """German, French and Korean were taken out (2026-12-01): a pair saved
    before then is refused until the user chooses again in Settings."""
    from ankinote.settings import load_settings, save_settings

    await _setup(api)
    settings = load_settings()
    settings.defaults.native_language = "German"
    save_settings(settings)

    response = await api.post(f"/api/cards/{kind}", json={"text": "moon"})

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "language_pair"
    assert models["calls"] == []
