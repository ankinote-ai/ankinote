"""Settings, model routes and connection-check endpoints."""

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import litellm
import pytest
from fastapi.testclient import TestClient

from ankinote import settings as settings_module
from ankinote.model_presets import PRESETS
from ankinote.services import model_check
from ankinote.settings import (
    DefaultsConfig,
    ProviderProfile,
    Settings,
    load_settings,
    save_settings,
)
from ankinote.web.app import create_app

GEMINI = PRESETS["gemini"]

GEMINI_LIST = {
    "models": [
        {"name": f"models/{name}", "supportedGenerationMethods": methods}
        for name, methods in [
            ("gemini-3.8-flash", ["generateContent"]),
            ("gemini-3.5-flash-lite", ["generateContent"]),
            ("gemini-3.1-flash-lite-image", ["generateContent"]),
            ("gemini-3.8-flash-tts", ["generateContent"]),
            # Speech models are served by the Interactions API.
            ("gemini-3.8-flash-lite-tts", ["createInteraction"]),
            ("text-embedding-005", ["embedContent"]),
        ]
    ]
}


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    return TestClient(create_app(tmp_path / "no-dist"), base_url="http://localhost")


@pytest.fixture
def provider(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """A fake provider: completions and model lists, with recorded calls."""
    state: dict[str, Any] = {
        "completion": lambda **_: _completion("OK"),
        "list": GEMINI_LIST,
        "list_status": 200,
        # "host/path" -> (status, json), for providers other than the default.
        "routes": {},
        "requests": [],
        "completions": [],
    }

    async def acompletion(**kwargs: Any) -> Any:
        state["completions"].append(kwargs)
        return state["completion"](**kwargs)

    def handle(request: httpx.Request) -> httpx.Response:
        state["requests"].append(request)
        override = state["routes"].get(f"{request.url.host}{request.url.path}")
        if isinstance(override, tuple) and isinstance(override[1], str):
            return httpx.Response(override[0], text=override[1])
        if override is not None:
            return httpx.Response(override[0], json=override[1])
        return httpx.Response(state["list_status"], json=state["list"])

    real_client = httpx.AsyncClient

    def make_client(**kwargs: Any) -> httpx.AsyncClient:
        return real_client(transport=httpx.MockTransport(handle), **kwargs)

    monkeypatch.setattr("ankinote.services.ai.acompletion", acompletion)
    monkeypatch.setattr(model_check.httpx, "AsyncClient", make_client)
    return state


def _completion(text: str) -> Any:
    message = type("M", (), {"content": text})
    choice = type("C", (), {"message": message})
    return type("R", (), {"choices": [choice]})


def _raise(exc: Exception) -> Callable[..., Any]:
    def fail(**_: Any) -> Any:
        raise exc

    return fail


def _gemini_routes(key: str | None = "AIza-test-key-1234") -> dict:
    route = {"provider": "gemini", "api_key": key}
    return {
        "text": {**route, "model": GEMINI.models["text"]},
        "image": {**route, "model": GEMINI.models["image"]},
        "speech": {**route, "model": GEMINI.models["speech"]},
    }


# ---- settings read / write ------------------------------------------------


def test_fresh_install_needs_setup(client: TestClient) -> None:
    body = client.get("/api/settings").json()

    assert body["needs_setup"] is True
    assert body["models"]["speech"] is None


def test_patch_settings_saves_languages(client: TestClient) -> None:
    response = client.patch(
        "/api/settings",
        json={"native_language": "Japanese", "target_language": "English"},
    )

    assert response.status_code == 200
    saved = load_settings().defaults
    assert (saved.native_language, saved.target_language) == ("Japanese", "English")


def test_patch_settings_rejects_unsupported_target(client: TestClient) -> None:
    response = client.patch("/api/settings", json={"target_language": "other"})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "not_target"


@pytest.mark.parametrize(
    ("patch", "code"),
    [
        # Taken out on 2026-12-01 until their cards are checked.
        ({"native_language": "German"}, "not_native"),
        ({"native_language": "French"}, "not_native"),
        # French and German are learned by English and Chinese speakers only.
        ({"native_language": "Spanish", "target_language": "French"}, "not_target"),
        ({"native_language": "Spanish", "target_language": "German"}, "not_target"),
        # Japanese is learned by English and Chinese speakers only.
        ({"native_language": "Korean", "target_language": "Japanese"}, "not_target"),
        # Chinese is learned by English and Korean speakers, in Simplified only.
        (
            {"native_language": "Spanish", "target_language": "Chinese(Simplified)"},
            "not_target",
        ),
        (
            {"native_language": "English", "target_language": "Chinese(Traditional)"},
            "not_target",
        ),
    ],
)
def test_patch_settings_rejects_pairs_not_offered(
    client: TestClient, patch: dict[str, str], code: str
) -> None:
    response = client.patch("/api/settings", json=patch)

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == code
    saved = load_settings().defaults
    assert (saved.native_language, saved.target_language) == (
        "Chinese(Simplified)",
        "English",
    )


def test_patch_settings_rejects_learning_your_own_language(client: TestClient) -> None:
    response = client.patch(
        "/api/settings",
        json={"native_language": "Japanese", "target_language": "Japanese"},
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "same_language"


def test_patch_checks_the_pair_against_the_saved_half(client: TestClient) -> None:
    # The saved native is Simplified Chinese; making Traditional the target
    # would pair Chinese with itself even though the patch names only one side.
    response = client.patch(
        "/api/settings", json={"target_language": "Chinese(Traditional)"}
    )

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "same_language"
    assert load_settings().defaults.target_language == "English"


def test_patch_settings_rejects_other_as_native(client: TestClient) -> None:
    response = client.patch("/api/settings", json={"native_language": "other"})

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "not_native"


def test_languages_lists_choices_and_the_saved_pair(client: TestClient) -> None:
    body = client.get("/api/languages").json()

    assert body["native"] == "Chinese(Simplified)"
    assert body["target"] == "English"
    assert body["natives"] == [
        "English",
        "Chinese(Simplified)",
        "Chinese(Traditional)",
        "Japanese",
        "Korean",
        "Spanish",
    ]
    assert [t["id"] for t in body["targets"]] == [
        "English",
        "French",
        "Spanish",
        "German",
        "Japanese",
        "Chinese(Simplified)",
        "Korean",
    ]
    assert [t["id"] for t in body["targets"] if t["beta"]] == []
    # Picking words from a text is checked for English and Spanish only.
    assert [t["id"] for t in body["targets"] if t["reading"]] == ["English", "Spanish"]
    both = ["English", "Spanish"]
    every = ["English", "French", "German", "Spanish", "Japanese", "Korean"]
    assert body["pairs"] == {
        "English": [*every[:5], "Chinese(Simplified)", "Korean"],
        "Chinese(Simplified)": every,
        "Chinese(Traditional)": every,
        "Japanese": both,
        "Korean": [*both, "Chinese(Simplified)"],
        "Spanish": ["English"],
    }


def test_languages_name_a_better_text_model_for_japanese(client: TestClient) -> None:
    """Gemini flash-lite leaves Japanese kanji without readings; the page
    suggests gemini-3.8-flash on the same key (a note, nothing switched)."""
    client.put("/api/models", json=_gemini_routes())

    body = client.get("/api/languages").json()

    assert body["text_model"] == PRESETS["gemini"].models["text"]
    better = {t["id"]: t["better_text_models"] for t in body["targets"]}
    assert better["Japanese"] == {
        "gemini/gemini-3.5-flash-lite": "gemini/gemini-3.8-flash"
    }
    assert better["English"] == {}


def test_settings_name_better_text_models_for_the_saved_target(
    client: TestClient,
) -> None:
    assert client.get("/api/settings").json()["better_text_models"] == {}

    client.patch(
        "/api/settings",
        json={"native_language": "English", "target_language": "Japanese"},
    )

    assert client.get("/api/settings").json()["better_text_models"] == {
        "gemini/gemini-3.5-flash-lite": "gemini/gemini-3.8-flash"
    }


def test_languages_still_show_a_saved_pair_no_longer_offered(
    client: TestClient,
) -> None:
    """The web app then asks for the languages again."""
    save_settings(
        Settings(
            defaults=DefaultsConfig(native_language="German", target_language="French")
        )
    )

    body = client.get("/api/languages").json()

    assert (body["native"], body["target"]) == ("German", "French")
    assert "German" not in body["natives"]
    assert "German" not in body["pairs"]


def test_providers_lists_presets_with_recommended_first(client: TestClient) -> None:
    body = client.get("/api/models/providers").json()

    assert body[0]["id"] == "gemini"
    assert body[0]["recommended"] is True
    deepseek = next(p for p in body if p["id"] == "deepseek")
    assert set(deepseek["models"]) == {"text"}


def test_providers_recommend_bailian_in_simplified_chinese(client: TestClient) -> None:
    # Gemini can't be reached from mainland China; the page picks by its locale.
    body = client.get("/api/models/providers").json()

    bailian = next(p for p in body if p["id"] == "bailian")
    assert bailian["recommended"] is False
    assert bailian["recommended_locales"] == ["zh-CN"]
    assert set(bailian["models"]) == {"text", "image", "speech"}
    assert body[0]["recommended_locales"] == []


# ---- saving routes --------------------------------------------------------


def test_put_models_saves_one_key_for_every_route(client: TestClient) -> None:
    response = client.put("/api/models", json=_gemini_routes())

    assert response.status_code == 200
    body = response.json()
    assert body["needs_setup"] is False
    for route in ("text", "image", "speech"):
        view = body["models"][route]
        assert view["provider"] == "gemini"
        assert view["model"] == GEMINI.models[route]
        assert view["follows_preset"] is True
        assert view["key_hint"] == "…1234"
    saved = load_settings()
    assert saved.text_providers["Gemini"].api_key == "AIza-test-key-1234"
    assert saved.speech_providers["Gemini"].preset == "gemini"


def _bare_gemini_routes() -> dict:
    """Model ids as Google lists them, without LiteLLM's ``gemini/`` prefix."""
    routes = _gemini_routes()
    for draft in routes.values():
        draft["model"] = draft["model"].removeprefix(GEMINI.model_prefix)
    return routes


def test_put_models_adds_the_provider_prefix_to_a_bare_id(client: TestClient) -> None:
    body = client.put("/api/models", json=_bare_gemini_routes()).json()

    for route in ("text", "image", "speech"):
        assert body["models"][route]["model"] == GEMINI.models[route]
        assert body["models"][route]["follows_preset"] is True


def test_connection_check_adds_the_provider_prefix_to_a_bare_id(
    client: TestClient, provider: dict[str, Any]
) -> None:
    """A bare ``gemini-…`` id made LiteLLM go to Vertex AI, not AI Studio."""
    body = client.post("/api/models/test", json=_bare_gemini_routes()).json()

    assert provider["completions"][0]["model"] == GEMINI.models["text"]
    assert body["text"]["model"] == GEMINI.models["text"]


def test_put_models_never_returns_the_key(client: TestClient) -> None:
    response = client.put("/api/models", json=_gemini_routes())

    assert "AIza-test-key-1234" not in response.text


def test_put_models_drops_keyless_default_profiles(client: TestClient) -> None:
    # A fresh install ships an "OpenAI" text profile with no key.
    assert "OpenAI" in load_settings().text_providers

    client.put("/api/models", json=_gemini_routes())

    assert set(load_settings().text_providers) == {"Gemini"}


def test_put_models_turns_routes_off(client: TestClient) -> None:
    routes = {
        "text": {"provider": "deepseek", "model": "deepseek-flash", "api_key": "sk-ds"},
        "image": None,
        "speech": None,
    }

    body = client.put("/api/models", json=routes).json()

    assert body["models"]["image"] is None
    assert body["models"]["speech"] is None
    saved = load_settings()
    assert saved.text_providers["DeepSeek"].base_url == "https://api.deepseek.com"


def test_image_route_turned_off_stays_off_after_reload(client: TestClient) -> None:
    """Turning images off kept the Gemini image profile, which loading revived."""
    client.put("/api/models", json=_gemini_routes())
    routes = _gemini_routes(key=None)
    routes["image"] = None

    client.put("/api/models", json=routes)

    assert "Gemini" in load_settings().image_providers
    assert client.get("/api/settings").json()["models"]["image"] is None


def _deepseek_text_gemini_image(
    image_key: str | None = "AIza-img-5678", enabled: bool = True
) -> dict:
    return {
        "text": {"provider": "deepseek", "model": "deepseek-flash", "api_key": "sk-ds"},
        "image": {
            "provider": "gemini",
            "model": "gemini/gemini-3.8-flash",
            "api_key": image_key,
            "enabled": enabled,
        },
        "speech": None,
    }


def test_switched_off_route_keeps_its_model(client: TestClient) -> None:
    client.put("/api/models", json=_deepseek_text_gemini_image())

    body = client.put(
        "/api/models", json=_deepseek_text_gemini_image(image_key=None, enabled=False)
    ).json()

    image = body["models"]["image"]
    assert image["enabled"] is False
    assert image["model"] == "gemini/gemini-3.8-flash"
    assert image["key_hint"] == "…5678"
    assert client.get("/api/settings").json()["models"]["image"] == image
    # Older releases read the route as off.
    assert load_settings().active_image_provider == ""


def test_switched_off_route_goes_back_on_with_its_saved_key(
    client: TestClient,
) -> None:
    client.put("/api/models", json=_deepseek_text_gemini_image())
    client.put(
        "/api/models", json=_deepseek_text_gemini_image(image_key=None, enabled=False)
    )

    response = client.put(
        "/api/models", json=_deepseek_text_gemini_image(image_key=None)
    )

    assert response.status_code == 200
    assert response.json()["models"]["image"]["enabled"] is True
    assert load_settings().image_providers["Gemini"].api_key == "AIza-img-5678"


def test_text_route_cant_be_switched_off(client: TestClient) -> None:
    routes = _gemini_routes()
    routes["text"]["enabled"] = False

    response = client.put("/api/models", json=routes)

    assert response.status_code == 422
    assert response.json()["detail"]["route"] == "text"


def test_route_from_a_text_only_provider_is_rejected(client: TestClient) -> None:
    routes = {
        "text": {"provider": "deepseek", "model": "deepseek-flash", "api_key": "sk"},
        "image": {"provider": "deepseek", "model": "x", "api_key": "sk"},
    }

    response = client.put("/api/models", json=routes)

    assert response.status_code == 422
    assert response.json()["detail"]["route"] == "image"


def test_missing_key_without_a_saved_one_is_422(client: TestClient) -> None:
    response = client.put("/api/models", json=_gemini_routes(key=None))

    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "key_missing"


def test_omitted_key_reuses_the_saved_key(client: TestClient) -> None:
    client.put("/api/models", json=_gemini_routes())
    routes = _gemini_routes(key=None)
    routes["text"]["model"] = "gemini/gemini-3.5-flash-lite"

    client.put("/api/models", json=routes)

    text = load_settings().text_providers["Gemini"]
    assert text.api_key == "AIza-test-key-1234"
    assert text.model == "gemini/gemini-3.5-flash-lite"


def test_edited_model_stops_following_the_preset(client: TestClient) -> None:
    routes = _gemini_routes()
    routes["text"]["model"] = "gemini/gemini-3.5-flash-lite"

    body = client.put("/api/models", json=routes).json()

    assert body["models"]["text"]["follows_preset"] is False
    assert body["models"]["image"]["follows_preset"] is True


def test_route_can_use_a_second_provider(client: TestClient) -> None:
    routes = {
        "text": {"provider": "deepseek", "model": "deepseek-flash", "api_key": "sk-ds"},
        "image": {
            "provider": "gemini",
            "model": GEMINI.models["image"],
            "api_key": "AIza-image-key",
        },
    }

    client.put("/api/models", json=routes)

    saved = load_settings()
    assert saved.active_image_provider == "Gemini"
    assert saved.image_providers["Gemini"].api_key == "AIza-image-key"


def test_custom_endpoint_without_key_is_allowed(client: TestClient) -> None:
    routes = {
        "text": {
            "provider": "custom",
            "model": "qwen3",
            "base_url": "http://localhost:11434/v1",
        }
    }

    body = client.put("/api/models", json=routes).json()

    assert body["needs_setup"] is False
    assert body["models"]["text"]["profile"] == "localhost"


# ---- preset-following on upgrade ------------------------------------------


def test_untouched_route_moves_to_new_preset_model(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    client.put("/api/models", json=_gemini_routes())
    routes = _gemini_routes(key=None)
    routes["image"]["model"] = "gemini/gemini-3-pro-image"
    client.put("/api/models", json=routes)

    newer = {**GEMINI.models, "text": "gemini/gemini-9-flash", "image": "gemini/x"}
    monkeypatch.setitem(
        settings_module.PRESETS,
        "gemini",
        type(GEMINI)(**{**_preset_fields(GEMINI), "models": newer}),
    )

    saved = load_settings()
    assert saved.text_providers["Gemini"].model == "gemini/gemini-9-flash"
    assert saved.image_providers["Gemini"].model == "gemini/gemini-3-pro-image"


def _preset_fields(preset: Any) -> dict[str, Any]:
    return {name: getattr(preset, name) for name in preset.__slots__}


# ---- 0.x settings.json ----------------------------------------------------


def test_0x_google_tts_key_shows_as_speech_route(tmp_path: Path) -> None:
    path = tmp_path / "ankinote" / "settings.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        json.dumps(
            {
                "text_providers": {
                    "DeepSeek": {
                        "vendor": "Custom / Other",
                        "model": "deepseek-chat",
                        "base_url": "https://api.deepseek.com",
                        "api_key": "sk-old-deepseek",
                    }
                },
                "active_text_provider": "DeepSeek",
                "image_providers": {},
                "api_keys": {"GOOGLE_TTS_KEY": "google-tts-key-9876"},
            }
        )
    )
    client = TestClient(create_app(tmp_path / "no-dist"), base_url="http://localhost")

    body = client.get("/api/settings").json()

    assert body["needs_setup"] is False
    text = body["models"]["text"]
    assert (text["provider"], text["model"]) == ("deepseek", "deepseek-chat")
    assert text["follows_preset"] is False
    assert body["models"]["speech"]["model"] == "Chirp3-HD"
    assert load_settings().api_keys["GOOGLE_TTS_KEY"] == "google-tts-key-9876"


def test_saved_settings_round_trip_speech_routes() -> None:
    settings = Settings()
    settings.speech_providers = {
        "OpenAI": ProviderProfile("OpenAI", "gpt-4o-mini-tts", "", "sk", "openai")
    }
    settings.active_speech_provider = "OpenAI"

    save_settings(settings)

    loaded = load_settings()
    assert loaded.active_speech_provider == "OpenAI"
    assert loaded.speech_providers["OpenAI"].base_url == PRESETS["openai"].base_url


# ---- test connection ------------------------------------------------------


def test_connection_check_reports_every_route(
    client: TestClient, provider: dict[str, Any]
) -> None:
    body = client.post("/api/models/test", json=_gemini_routes()).json()

    assert body["text"] == {
        "status": "ok",
        "model": GEMINI.models["text"],
        "checked": "generated",
        "code": "",
        "detail": "",
    }
    assert body["image"]["status"] == "ok"
    assert body["image"]["checked"] == "listed"
    assert body["speech"]["status"] == "ok"
    # Testing never saves.
    assert "Gemini" not in load_settings().text_providers


def test_connection_check_speaks_a_word_for_bailian_speech(
    client: TestClient, provider: dict[str, Any]
) -> None:
    # Bailian's model list leaves its speech models out.
    bailian = PRESETS["bailian"]
    provider["routes"] |= {
        "dashscope.aliyuncs.com/compatible-mode/v1/models": (
            200,
            {"data": [{"id": "qwen3.8-flash"}, {"id": "qwen-image-3.0"}]},
        ),
        "dashscope.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer": (
            200,
            {"output": {"audio": {"url": "https://oss.test/a.mp3"}}},
        ),
        "oss.test/a.mp3": (200, "ID3"),
    }
    route = {"provider": "bailian", "api_key": "sk-test-key-1234"}
    routes = {
        r: {**route, "model": bailian.models[r]} for r in ("text", "image", "speech")
    }

    body = client.post("/api/models/test", json=routes).json()

    assert body["text"]["status"] == "ok"
    assert provider["completions"][0]["model"] == "dashscope/qwen3.8-flash"
    assert body["image"]["checked"] == "listed"
    assert body["speech"]["status"] == "ok"
    assert body["speech"]["checked"] == "generated"
    spoken = next(
        r for r in provider["requests"] if r.url.path.endswith("SpeechSynthesizer")
    )
    assert json.loads(spoken.content)["input"]["text"] == "OK"
    assert spoken.headers["Authorization"] == "Bearer sk-test-key-1234"


def test_connection_check_uses_the_pasted_key(
    client: TestClient, provider: dict[str, Any]
) -> None:
    client.post("/api/models/test", json=_gemini_routes())

    assert provider["completions"][0]["api_key"] == "AIza-test-key-1234"
    assert provider["completions"][0]["model"] == GEMINI.models["text"]
    listed = provider["requests"][0]
    assert listed.url.path == "/v1beta/models"
    # In the URL the key would end up in proxy and HTTP client logs.
    assert "key" not in listed.url.params
    assert listed.headers["x-goog-api-key"] == "AIza-test-key-1234"


def test_switched_off_routes_are_reported_off_not_checked(
    client: TestClient, provider: dict[str, Any]
) -> None:
    routes = _gemini_routes()
    routes["image"]["enabled"] = False

    body = client.post("/api/models/test", json=routes).json()

    assert body["text"]["status"] == "ok"
    assert body["image"]["status"] == "off"
    assert body["speech"]["status"] == "ok"


def test_off_routes_are_reported_off(
    client: TestClient, provider: dict[str, Any]
) -> None:
    routes = {
        "text": {"provider": "deepseek", "model": "deepseek-flash", "api_key": "k"}
    }

    body = client.post("/api/models/test", json=routes).json()

    assert body["text"]["status"] == "ok"
    assert body["image"] == {
        "status": "off",
        "model": "",
        "checked": "",
        "code": "",
        "detail": "",
    }


@pytest.mark.parametrize(
    ("error", "code"),
    [
        (litellm.AuthenticationError("bad key", "gemini", "m"), "auth"),
        (
            litellm.BadRequestError(
                "API key not valid. Please pass a valid API key.", "m", "gemini"
            ),
            "auth",
        ),
        (litellm.NotFoundError("no such model", "gemini", "m"), "model_not_found"),
        (litellm.RateLimitError("quota", "gemini", "m"), "quota"),
        (
            litellm.RateLimitError(
                "Quota exceeded for metric: generate_content_free_tier_requests,"
                " limit: 0",
                "gemini",
                "m",
            ),
            "billing",
        ),
        (TimeoutError(), "timeout"),
    ],
)
def test_text_failures_are_classified(
    client: TestClient, provider: dict[str, Any], error: Exception, code: str
) -> None:
    provider["completion"] = _raise(error)

    body = client.post("/api/models/test", json=_gemini_routes()).json()

    assert body["text"]["status"] == "failed"
    assert body["text"]["code"] == code


def test_unlisted_image_model_fails_by_name(
    client: TestClient, provider: dict[str, Any]
) -> None:
    routes = _gemini_routes()
    routes["image"]["model"] = "gemini/retired-image-model"

    body = client.post("/api/models/test", json=routes).json()

    assert body["image"]["status"] == "failed"
    assert body["image"]["code"] == "model_not_found"
    assert body["image"]["model"] == "gemini/retired-image-model"


def test_gemini_bad_key_on_list_is_auth(
    client: TestClient, provider: dict[str, Any]
) -> None:
    provider["list_status"] = 400
    provider["list"] = {
        "error": {"message": "API key not valid.", "status": "INVALID_ARGUMENT"}
    }

    body = client.post("/api/models/test", json=_gemini_routes()).json()

    assert body["image"]["code"] == "auth"


def test_custom_endpoint_without_model_list_is_unverified(
    client: TestClient, provider: dict[str, Any]
) -> None:
    provider["list_status"] = 404
    custom = {"provider": "custom", "model": "m", "base_url": "http://local.test/v1"}

    body = client.post(
        "/api/models/test", json={"text": custom, "image": custom}
    ).json()

    assert body["image"]["status"] == "unverified"


# ---- model lists ----------------------------------------------------------


@pytest.mark.parametrize(
    ("route", "expected"),
    [
        # The preset's recommended model comes first.
        ("text", ["gemini/gemini-3.8-flash", "gemini/gemini-3.5-flash-lite"]),
        ("image", ["gemini/gemini-3.1-flash-lite-image"]),
        (
            "speech",
            ["gemini/gemini-3.8-flash-lite-tts", "gemini/gemini-3.8-flash-tts"],
        ),
    ],
)
def test_list_models_filters_by_route(
    client: TestClient, provider: dict[str, Any], route: str, expected: list[str]
) -> None:
    body = client.post(
        "/api/models/list",
        json={"route": route, "target": {"provider": "gemini", "api_key": "k"}},
    ).json()

    assert body["models"] == expected


def test_list_models_reports_auth_failure(
    client: TestClient, provider: dict[str, Any]
) -> None:
    provider["list_status"] = 401
    provider["list"] = {"error": "invalid key"}

    body = client.post(
        "/api/models/list",
        json={"route": "text", "target": {"provider": "openai", "api_key": "k"}},
    ).json()

    assert body == {"models": [], "code": "auth", "detail": "invalid key"}


def test_list_models_does_not_relay_raw_response_bodies(
    client: TestClient, provider: dict[str, Any]
) -> None:
    # A custom base URL can point at anything the server reaches, such as a
    # cloud metadata service; what that answers must not come back.
    provider["routes"]["internal.test/latest/models"] = (404, "iam-secret-token")

    body = client.post(
        "/api/models/list",
        json={
            "route": "text",
            "target": {
                "provider": "custom",
                "base_url": "http://internal.test/latest",
                "api_key": "k",
            },
        },
    ).json()

    assert body == {"models": [], "code": "error", "detail": "HTTP 404"}


# ---- single-route providers ----------------------------------------------

VOICES = {
    "voices": [
        {"name": "en-US-Chirp3-HD-Aoede"},
        {"name": "ja-JP-Chirp3-HD-Kore"},
        {"name": "en-US-Neural2-A"},
        {"name": "Kore"},
    ]
}
GOOGLE_TTS = {"provider": "google_tts", "model": "Chirp3-HD", "api_key": "gc-key"}
FAL = {"provider": "fal", "model": "fal_ai/fal-ai/z-image/turbo", "api_key": "fal-key"}


def _with_text(**routes: dict) -> dict:
    return {"text": _gemini_routes()["text"], "image": None, "speech": None, **routes}


def test_providers_include_fal_and_google_cloud_tts(client: TestClient) -> None:
    providers = {p["id"]: p for p in client.get("/api/models/providers").json()}

    assert providers["fal"]["models"] == {"image": "fal_ai/fal-ai/z-image/turbo"}
    assert providers["google_tts"]["models"] == {"speech": "Chirp3-HD"}
    assert providers["openai"]["models"]["text"] == "gpt-6-luna"


def test_google_cloud_tts_checks_the_voice_family(
    client: TestClient, provider: dict[str, Any]
) -> None:
    provider["routes"]["texttospeech.googleapis.com/v1/voices"] = (200, VOICES)

    body = client.post("/api/models/test", json=_with_text(speech=GOOGLE_TTS)).json()

    assert body["speech"]["status"] == "ok"
    assert body["speech"]["checked"] == "listed"
    voices = next(r for r in provider["requests"] if r.url.path == "/v1/voices")
    assert "key" not in voices.url.params
    assert voices.headers["x-goog-api-key"] == "gc-key"


def test_google_cloud_tts_with_the_api_disabled(
    client: TestClient, provider: dict[str, Any]
) -> None:
    disabled = {
        "error": {
            "code": 403,
            "message": "Cloud Text-to-Speech API has not been used in project 1 "
            "before or it is disabled.",
            "status": "PERMISSION_DENIED",
            "details": [{"reason": "SERVICE_DISABLED"}],
        }
    }
    provider["routes"]["texttospeech.googleapis.com/v1/voices"] = (403, disabled)

    body = client.post("/api/models/test", json=_with_text(speech=GOOGLE_TTS)).json()

    assert body["speech"]["code"] == "api_disabled"


def _google_403(message: str, reason: str) -> dict:
    return {
        "error": {
            "code": 403,
            "message": message,
            "status": "PERMISSION_DENIED",
            "details": [
                {"@type": "type.googleapis.com/google.rpc.ErrorInfo", "reason": reason}
            ],
        }
    }


def test_google_cloud_tts_without_billing(
    client: TestClient, provider: dict[str, Any]
) -> None:
    # Cloud TTS needs billing on its project even inside the free quota.
    no_billing = _google_403(
        "This API method requires billing to be enabled. Please enable billing "
        "on project #1 then retry.",
        "BILLING_DISABLED",
    )
    provider["routes"]["texttospeech.googleapis.com/v1/voices"] = (403, no_billing)

    body = client.post("/api/models/test", json=_with_text(speech=GOOGLE_TTS)).json()

    assert body["speech"]["code"] == "billing"


def test_google_cloud_tts_with_a_key_restricted_to_another_api(
    client: TestClient, provider: dict[str, Any]
) -> None:
    # An AI Studio key is restricted to the Gemini API; Cloud TTS blocks it.
    blocked = _google_403(
        "Requests to this API texttospeech.googleapis.com method "
        "google.cloud.texttospeech.v1.TextToSpeech.ListVoices are blocked.",
        "API_KEY_SERVICE_BLOCKED",
    )
    provider["routes"]["texttospeech.googleapis.com/v1/voices"] = (403, blocked)

    body = client.post("/api/models/test", json=_with_text(speech=GOOGLE_TTS)).json()

    assert body["speech"]["code"] == "key_restricted"


def test_google_cloud_tts_lists_voice_families(
    client: TestClient, provider: dict[str, Any]
) -> None:
    provider["routes"]["texttospeech.googleapis.com/v1/voices"] = (200, VOICES)

    body = client.post(
        "/api/models/list", json={"route": "speech", "target": GOOGLE_TTS}
    ).json()

    assert body["models"] == ["Chirp3-HD", "Neural2"]


def test_fal_image_model_is_checked_against_its_list(
    client: TestClient, provider: dict[str, Any]
) -> None:
    fal_models = {"models": [{"endpoint_id": "fal-ai/z-image/turbo"}]}
    provider["routes"]["api.fal.ai/v1/models"] = (200, fal_models)

    body = client.post("/api/models/test", json=_with_text(image=FAL)).json()

    assert body["image"]["status"] == "ok"
    listed = next(r for r in provider["requests"] if r.url.host == "api.fal.ai")
    assert listed.headers["authorization"] == "Key fal-key"


def test_fal_is_saved_with_its_own_key(client: TestClient) -> None:
    response = client.put("/api/models", json=_with_text(image=FAL))

    assert response.status_code == 200
    saved = load_settings()
    fal = saved.image_providers[saved.active_image_provider]
    assert (fal.vendor, fal.api_key, fal.base_url) == (
        "Fal",
        "fal-key",
        "https://fal.run",
    )
    assert fal.preset == "fal"


def test_fal_cannot_serve_text(client: TestClient) -> None:
    response = client.put("/api/models", json={"text": {**FAL, "model": "m"}})

    assert response.status_code == 422


def test_the_text_route_says_whether_the_model_can_read_pictures(
    client: TestClient,
) -> None:
    client.put(
        "/api/models",
        json={
            "text": {
                "provider": "gemini",
                "model": GEMINI.models["text"],
                "api_key": "AIza-test-key-1234",
            }
        },
    )

    models = client.get("/api/settings").json()["models"]

    assert models["text"]["vision"] == "yes"


def test_providers_offer_ark_for_cards_and_doubao_for_speech_only(
    client: TestClient,
) -> None:
    body = {p["id"]: p for p in client.get("/api/models/providers").json()}

    # One Ark key makes cards and pictures; speech is Doubao's, with its own key.
    assert set(body["volcengine"]["models"]) == {"text", "image"}
    assert set(body["doubao_speech"]["models"]) == {"speech"}
    # Agent Plan keys serve pictures and speech through the API, never text.
    assert set(body["volcengine_plan"]["models"]) == {"image", "speech"}


ARK_LIST = {
    "data": [
        {"id": "deepseek-v4-1-flash-261017", "domain": "VLM"},
        {"id": "deepseek-v4-flash-ga-260731", "domain": "LLM"},
        {"id": "doubao-seedream-5-0-flash-260915", "domain": "ImageGeneration"},
        {"id": "doubao-seedance-2-0-260128", "domain": "VideoGeneration"},
        {"id": "doubao-embedding-vision-250615", "domain": "Embedding"},
    ]
}


def test_connection_check_for_ark_and_doubao_speech(
    client: TestClient, provider: dict[str, Any]
) -> None:
    done = {"code": 20000000, "message": "OK"}
    audio = {"code": 0, "data": "SUQz"}  # "ID3"
    provider["routes"] |= {
        "ark.cn-beijing.volces.com/api/v3/models": (200, ARK_LIST),
        "openspeech.bytedance.com/api/v3/tts/unidirectional": (
            200,
            f"{json.dumps(audio)}\n{json.dumps(done)}",
        ),
    }
    ark = {"provider": "volcengine", "api_key": "ark-test-key-1234"}
    routes = {
        "text": {**ark, "model": PRESETS["volcengine"].models["text"]},
        "image": {**ark, "model": PRESETS["volcengine"].models["image"]},
        "speech": {
            "provider": "doubao_speech",
            "api_key": "speech-test-key-5678",
            "model": "seed-tts-2.0",
        },
    }

    body = client.post("/api/models/test", json=routes).json()

    assert body["text"]["status"] == "ok"
    assert provider["completions"][0]["model"] == (
        "volcengine/deepseek-v4-1-flash-261017"
    )
    assert body["image"]["checked"] == "listed"
    assert body["speech"]["status"] == "ok"
    assert body["speech"]["checked"] == "generated"
    spoken = next(
        r for r in provider["requests"] if r.url.host.startswith("openspeech")
    )
    assert json.loads(spoken.content)["req_params"]["text"] == "OK"
    assert spoken.headers["X-Api-Key"] == "speech-test-key-5678"


@pytest.mark.parametrize(
    ("route", "expected"),
    [
        ("text", ["deepseek-v4-1-flash-261017", "deepseek-v4-flash-ga-260731"]),
        ("image", ["doubao-seedream-5-0-flash-260915"]),
    ],
)
def test_ark_lists_models_by_their_kind(
    client: TestClient, provider: dict[str, Any], route: str, expected: list[str]
) -> None:
    provider["routes"]["ark.cn-beijing.volces.com/api/v3/models"] = (200, ARK_LIST)

    body = client.post(
        "/api/models/list",
        json={"route": route, "target": {"provider": "volcengine", "api_key": "k"}},
    ).json()

    assert body["models"] == expected


def test_doubao_speech_offers_its_one_model(
    client: TestClient, provider: dict[str, Any]
) -> None:
    body = client.post(
        "/api/models/list",
        json={
            "route": "speech",
            "target": {"provider": "doubao_speech", "api_key": "k"},
        },
    ).json()

    assert body["models"] == ["seed-tts-2.0"]
    assert provider["requests"] == []


PLAN_IMAGES = "ark.cn-beijing.volces.com/api/plan/v3/images/generations"
PLAN_SPEECH = "openspeech.bytedance.com/api/v3/plan/tts/unidirectional"
PLAN = {"provider": "volcengine_plan", "api_key": "plan-test-key-1234"}


def _plan_routes() -> dict:
    return _with_text(
        image={**PLAN, "model": PRESETS["volcengine_plan"].models["image"]},
        speech={**PLAN, "model": "seed-tts-2.0"},
    )


def test_agent_plan_sends_pictures_and_speech_to_its_own_hosts(
    client: TestClient,
) -> None:
    response = client.put("/api/models", json=_plan_routes())

    assert response.status_code == 200
    saved = load_settings()
    image = saved.image_providers[saved.active_image_provider]
    speech = saved.speech_providers[saved.active_speech_provider]
    assert image.base_url == "https://ark.cn-beijing.volces.com/api/plan/v3"
    assert speech.base_url == "https://openspeech.bytedance.com/api/v3/plan"
    assert image.api_key == speech.api_key == "plan-test-key-1234"
    assert image.preset == speech.preset == "volcengine_plan"


def test_agent_plan_check_asks_for_a_picture_with_no_prompt(
    client: TestClient, provider: dict[str, Any]
) -> None:
    # The plan key can't list models, and drawing one would spend the plan:
    # an empty prompt is refused only after the key and model are accepted.
    missing = {"error": {"code": "MissingParameter", "param": "prompt"}}
    done = {"code": 20000000, "message": "OK"}
    audio = {"code": 0, "data": "SUQz"}
    provider["routes"] |= {
        PLAN_IMAGES: (400, missing),
        PLAN_SPEECH: (200, f"{json.dumps(audio)}\n{json.dumps(done)}"),
    }

    body = client.post("/api/models/test", json=_plan_routes()).json()

    assert body["image"]["status"] == "ok"
    assert body["speech"]["status"] == "ok"
    asked = next(r for r in provider["requests"] if r.url.path.endswith("generations"))
    assert json.loads(asked.content)["prompt"] == ""
    assert asked.headers["authorization"] == "Bearer plan-test-key-1234"


@pytest.mark.parametrize(
    ("status", "error", "code"),
    [
        (400, {"code": "UnsupportedModel"}, "model_not_found"),
        (401, {"code": "AuthenticationError"}, "auth"),
    ],
)
def test_agent_plan_check_reports_a_bad_model_or_key(
    client: TestClient,
    provider: dict[str, Any],
    status: int,
    error: dict,
    code: str,
) -> None:
    provider["routes"][PLAN_IMAGES] = (status, {"error": error})

    body = client.post(
        "/api/models/test", json=_with_text(image=_plan_routes()["image"])
    ).json()

    assert body["image"]["status"] == "failed"
    assert body["image"]["code"] == code


@pytest.mark.parametrize("route", ["image", "speech"])
def test_agent_plan_offers_its_one_model_per_route(
    client: TestClient, provider: dict[str, Any], route: str
) -> None:
    body = client.post(
        "/api/models/list",
        json={
            "route": route,
            "target": {"provider": "volcengine_plan", "api_key": "k"},
        },
    ).json()

    assert body["models"] == [PRESETS["volcengine_plan"].models[route]]
    assert provider["requests"] == []
