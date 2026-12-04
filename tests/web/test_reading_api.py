"""Sorting the words marked in a text into items, with a fake main model."""

import json
from typing import Any

import httpx
import pytest

from ankinote.model_presets import PRESETS
from ankinote.web import reading_api
from tests.web.test_cards_api import _completion

GEMINI = PRESETS["gemini"]
TEXT = "The manager tried to talk them into staying."


@pytest.fixture
def model(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    state: dict[str, Any] = {"answer": "", "messages": []}

    async def acompletion(**kwargs: Any) -> Any:
        state["messages"].append(kwargs["messages"])
        if isinstance(state["answer"], Exception):
            raise state["answer"]
        return _completion(state["answer"])

    monkeypatch.setattr("ankinote.services.ai.acompletion", acompletion)
    return state


async def _text_model(api: httpx.AsyncClient) -> None:
    route = {"provider": "gemini", "api_key": "AIza-test-key-1234"}
    response = await api.put(
        "/api/models", json={"text": {**route, "model": GEMINI.models["text"]}}
    )
    assert response.status_code == 200, response.text


def _body(*marks: tuple[int, int]) -> dict[str, Any]:
    return {
        "sentences": [
            {"text": TEXT, "marks": [{"start": s, "end": e} for s, e in marks]}
        ]
    }


async def test_sort_returns_the_items_to_learn(
    api: httpx.AsyncClient, model: dict[str, Any]
) -> None:
    await _text_model(api)
    model["answer"] = json.dumps(
        {
            "marks": [
                {
                    "id": mark,
                    "word": word,
                    "base": word,
                    "item": "talk someone into something",
                    "gloss": "说服某人做某事",
                }
                for mark, word in ((1, "talk"), (2, "into"))
            ]
        }
    )

    response = await api.post("/api/reading/sort", json=_body((31, 35), (21, 25)))

    assert response.status_code == 200, response.text
    assert response.json() == {
        "items": [
            {
                "text": "talk someone into something",
                "kind": "phrase",
                "marks": [1, 2],
                "sentence": 0,
                "gloss": "说服某人做某事",
            }
        ]
    }
    system, user = model["messages"][0]
    assert "⟦id:word⟧" in system["content"]
    assert user["content"] == (
        "Target language: English (US)\n"
        "Gloss language: Chinese(Simplified)\n\n"
        "1: The manager tried to ⟦1:talk⟧ them ⟦2:into⟧ staying."
    )


async def test_an_unreadable_answer_is_bad_output(
    api: httpx.AsyncClient, model: dict[str, Any]
) -> None:
    await _text_model(api)
    model["answer"] = "not json"

    response = await api.post("/api/reading/sort", json=_body((21, 25)))

    assert response.status_code == 502
    assert response.json()["detail"]["code"] == "bad_output"


@pytest.mark.parametrize("marks", [[(21, 25), (23, 30)], [(21, 99)], [(25, 26)]])
async def test_marks_must_be_words_inside_the_sentence(
    api: httpx.AsyncClient, model: dict[str, Any], marks: list[tuple[int, int]]
) -> None:
    await _text_model(api)

    response = await api.post("/api/reading/sort", json=_body(*marks))

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "bad_marks"
    assert model["messages"] == []


async def test_sort_needs_a_text_model(
    api: httpx.AsyncClient, model: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(reading_api, "active_profile", lambda *_: None)

    response = await api.post("/api/reading/sort", json=_body((21, 25)))

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "no_text_model"
    assert model["messages"] == []


async def test_sort_refuses_a_target_its_prompt_wasnt_checked_for(
    api: httpx.AsyncClient, model: dict[str, Any]
) -> None:
    """Picking words from a text is checked for English and Spanish only."""
    await _text_model(api)
    response = await api.patch(
        "/api/settings",
        json={"native_language": "English", "target_language": "Japanese"},
    )
    assert response.status_code == 200, response.text

    response = await api.post("/api/reading/sort", json=_body((21, 25)))

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "reading_target"
    assert model["messages"] == []
