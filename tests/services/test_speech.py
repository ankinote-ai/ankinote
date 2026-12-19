"""Gemini / OpenAI / Bailian speech services and building one from the speech route."""

import base64
import io
import json
import wave
from typing import Any

import httpx
import pytest

from ankinote.config import envs
from ankinote.consts import TARGET_LANGUAGES, Language
from ankinote.model_presets import CUSTOM_VENDOR, PRESETS
from ankinote.services import speech
from ankinote.services.provider_factory import (
    build_speech_service,
    optional_speech_service,
    speech_service_for,
)
from ankinote.services.speech import (
    BAILIAN_VOICES,
    DOUBAO_VOICES,
    BailianSpeechService,
    DoubaoSpeechError,
    DoubaoSpeechService,
    GeminiSpeechService,
    OpenAISpeechService,
    SpeechError,
    audio_to_mp3,
)
from ankinote.services.tts import GoogleTTSService
from ankinote.settings import ProviderProfile, Settings

GEMINI = PRESETS["gemini"]
OPENAI = PRESETS["openai"]
BAILIAN = PRESETS["bailian"]
DOUBAO = PRESETS["doubao_speech"]
SILENCE = b"\x00\x00" * 2400  # 0.1 s of 24 kHz mono 16-bit PCM


def _wav(pcm: bytes, rate: int = 24_000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(pcm)
    return buffer.getvalue()


def _is_mp3(data: bytes) -> bool:
    # An MPEG audio frame starts with 11 set sync bits.
    return len(data) > 2 and data[0] == 0xFF and data[1] & 0xE0 == 0xE0


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """A fake speech endpoint that records requests."""
    state: dict[str, Any] = {"requests": [], "response": httpx.Response(500)}

    def handle(request: httpx.Request) -> httpx.Response:
        state["requests"].append(request)
        if "respond" in state:
            return state["respond"](request)
        return state["response"]

    real_client = httpx.AsyncClient

    def make_client(**kwargs: Any) -> httpx.AsyncClient:
        return real_client(transport=httpx.MockTransport(handle), **kwargs)

    monkeypatch.setattr(speech.httpx, "AsyncClient", make_client)
    return state


def _gemini() -> GeminiSpeechService:
    return GeminiSpeechService(
        model=GEMINI.models["speech"], api_key="AIza-key", base_url=GEMINI.base_url
    )


async def test_gemini_speech_sends_an_interaction_and_returns_mp3(
    server: dict[str, Any],
) -> None:
    audio = {"type": "audio", "mime_type": "audio/wav", "data": ""}
    audio["data"] = base64.b64encode(_wav(SILENCE)).decode()
    server["response"] = httpx.Response(
        200, json={"steps": [{"type": "model_output", "content": [audio]}]}
    )

    result = await _gemini().synthesize("hello")

    assert _is_mp3(result)
    request = server["requests"][0]
    assert str(request.url) == f"{GEMINI.base_url}/interactions"
    assert request.headers["x-goog-api-key"] == "AIza-key"
    body = json.loads(request.content)
    assert body["model"] == "gemini-3.8-flash-lite-tts"
    assert body["input"][0]["content"][0]["text"] == "hello"
    assert body["response_format"] == {"type": "audio"}
    assert (
        body["generation_config"]["speech_config"][0]["voice"] in speech.GEMINI_VOICES
    )
    assert body["store"] is False


async def test_gemini_speech_reads_generate_content_pcm(
    server: dict[str, Any],
) -> None:
    part = {
        "inlineData": {
            "mimeType": "audio/L16;codec=pcm;rate=24000",
            "data": base64.b64encode(SILENCE).decode(),
        }
    }
    server["response"] = httpx.Response(
        200, json={"candidates": [{"content": {"parts": [part]}}]}
    )

    assert _is_mp3(await _gemini().synthesize("hello"))


async def test_gemini_speech_without_audio_is_an_error(server: dict[str, Any]) -> None:
    server["response"] = httpx.Response(200, json={"steps": []})

    with pytest.raises(RuntimeError, match="no audio"):
        await _gemini().synthesize("hello")


async def test_speech_error_carries_status_and_body(server: dict[str, Any]) -> None:
    server["response"] = httpx.Response(
        429, json={"error": {"message": "Quota exceeded"}}
    )

    with pytest.raises(SpeechError, match="HTTP 429.*Quota exceeded") as caught:
        await _gemini().synthesize("hello")
    assert caught.value.status_code == 429


async def test_openai_speech_asks_for_mp3(server: dict[str, Any]) -> None:
    mp3 = b"ID3fake-mp3"
    server["response"] = httpx.Response(
        200, content=mp3, headers={"content-type": "audio/mpeg"}
    )
    service = OpenAISpeechService(
        model=OPENAI.models["speech"], api_key="sk-key", base_url=OPENAI.base_url
    )

    assert await service.synthesize("hello") == mp3

    request = server["requests"][0]
    assert str(request.url) == "https://api.openai.com/v1/audio/speech"
    assert request.headers["authorization"] == "Bearer sk-key"
    body = json.loads(request.content)
    assert body["model"] == "gpt-4o-mini-tts"
    assert body["response_format"] == "mp3"
    assert body["voice"] in speech.OPENAI_VOICES
    assert "instructions" not in body  # no variety given


async def test_openai_speech_is_told_the_variety(server: dict[str, Any]) -> None:
    server["response"] = httpx.Response(
        200, content=b"ID3", headers={"content-type": "audio/mpeg"}
    )
    profile = ProviderProfile(
        "OpenAI", OPENAI.models["speech"], OPENAI.base_url, "sk-key", "openai"
    )

    await build_speech_service(profile, Language.SPANISH).synthesize("hola")

    body = json.loads(server["requests"][0].content)
    assert body["instructions"].startswith("Speak Spanish (Latin America) ")


@pytest.mark.parametrize(
    ("vendor", "model"), [("OpenAI", "tts-1-hd"), ("Custom / Other", "kokoro")]
)
async def test_openai_speech_without_instructions(
    server: dict[str, Any], vendor: str, model: str
) -> None:
    # tts-1 ignores instructions; a server copying the API may reject them.
    server["response"] = httpx.Response(
        200, content=b"ID3", headers={"content-type": "audio/mpeg"}
    )
    profile = ProviderProfile(vendor, model, OPENAI.base_url, "sk-key")
    service = build_speech_service(profile, Language.ENGLISH)

    await service.synthesize("hello")

    assert "instructions" not in json.loads(server["requests"][0].content)


async def test_openai_speech_names_no_chinese_variety(server: dict[str, Any]) -> None:
    server["response"] = httpx.Response(
        200, content=b"ID3", headers={"content-type": "audio/mpeg"}
    )
    profile = ProviderProfile(
        "OpenAI", OPENAI.models["speech"], OPENAI.base_url, "sk-key", "openai"
    )

    await build_speech_service(profile, Language.CHINESE_S).synthesize("你好")

    assert "instructions" not in json.loads(server["requests"][0].content)


def _bailian(language: Language = Language.ENGLISH) -> BailianSpeechService:
    profile = ProviderProfile(
        CUSTOM_VENDOR,
        BAILIAN.models["speech"],
        BAILIAN.base_url,
        "sk-key",
        preset="bailian",
    )
    service = build_speech_service(profile, language)
    assert isinstance(service, BailianSpeechService)
    return service


async def test_bailian_speech_asks_for_mp3_and_downloads_it(
    server: dict[str, Any],
) -> None:
    mp3 = b"ID3" + b"\x00" * 16
    audio_url = "https://dashscope-result.oss-cn-beijing.aliyuncs.com/a.mp3?Expires=1"

    def respond(request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            return httpx.Response(200, json={"output": {"audio": {"url": audio_url}}})
        return httpx.Response(200, content=mp3)

    server["respond"] = respond

    assert await _bailian().synthesize("Hello there.") == mp3

    post, download = server["requests"]
    assert str(post.url) == (
        "https://dashscope.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer"
    )
    assert post.headers["Authorization"] == "Bearer sk-key"
    body = json.loads(post.content)
    assert body["model"] == "qwen-audio-3.1-tts-flash"
    assert body["input"]["text"] == "Hello there."
    assert body["input"]["format"] == "mp3"
    assert body["input"]["language_hints"] == ["en"]
    assert body["input"]["voice"] in BAILIAN_VOICES[Language.ENGLISH]
    assert str(download.url) == audio_url
    assert "Authorization" not in download.headers


def test_bailian_english_voices_are_american() -> None:
    # The British voices would teach the wrong variety (consts.VARIETIES: US).
    british = {"Emily_v3.1", "Luna_v3.1", "Eric_v3.1", "Luca_v3.1"}

    assert not british & set(BAILIAN_VOICES[Language.ENGLISH])


@pytest.mark.parametrize(
    ("language", "hint"),
    [
        (Language.JAPANESE, "ja"),
        (Language.KOREAN, "ko"),
        (Language.FRENCH, "fr"),
        (Language.GERMAN, "de"),
        (Language.SPANISH, "es"),
        (Language.CHINESE_S, "zh"),
        (Language.CHINESE_T, "zh"),
    ],
)
async def test_bailian_speech_speaks_each_target_language(
    server: dict[str, Any], language: Language, hint: str
) -> None:
    server["response"] = httpx.Response(500, json={"code": "InternalError"})

    with pytest.raises(SpeechError):
        await _bailian(language).synthesize("…")

    body = json.loads(server["requests"][0].content)
    assert body["input"]["language_hints"] == [hint]
    assert body["input"]["voice"] in BAILIAN_VOICES[language]


async def test_bailian_speech_without_an_audio_url_is_an_error(
    server: dict[str, Any],
) -> None:
    server["response"] = httpx.Response(200, json={"output": {}})

    with pytest.raises(RuntimeError, match="no audio"):
        await _bailian().synthesize("Hi")


def test_bailian_speech_covers_every_target_language() -> None:
    assert set(BAILIAN_VOICES) == set(TARGET_LANGUAGES)


def test_audio_to_mp3_rejects_unknown_formats() -> None:
    with pytest.raises(ValueError, match="audio/ogg"):
        audio_to_mp3(b"OggS", "audio/ogg")


# ---- building from the speech route ---------------------------------------


@pytest.mark.parametrize(
    ("vendor", "expected"),
    [
        ("Gemini", GeminiSpeechService),
        ("OpenAI", OpenAISpeechService),
        ("Custom / Other", OpenAISpeechService),
        ("Google Cloud TTS", GoogleTTSService),
    ],
)
def test_build_speech_service_by_vendor(vendor: str, expected: type) -> None:
    profile = ProviderProfile(vendor, "model", "https://example.test/v1", "key")

    assert isinstance(build_speech_service(profile, Language.JAPANESE), expected)


def test_google_cloud_tts_uses_the_profile_key_and_language() -> None:
    profile = ProviderProfile("Google Cloud TTS", "Neural2", "", "gcloud-key")

    service = build_speech_service(profile, Language.JAPANESE)

    assert isinstance(service, GoogleTTSService)
    assert service._api_key == "gcloud-key"
    assert service._lang_code == "ja-JP"
    assert service._model == "Neural2"


@pytest.mark.parametrize(
    ("language", "locale"),
    [
        (Language.ENGLISH, "en-US"),
        (Language.SPANISH, "es-US"),  # Google has no es-419 voices
        (Language.FRENCH, "fr-FR"),
        (Language.GERMAN, "de-DE"),
        (Language.CHINESE_S, "cmn-CN"),
        (Language.CHINESE_T, "cmn-TW"),
        (Language.KOREAN, "ko-KR"),
    ],
)
def test_google_cloud_tts_speaks_the_variety(language: Language, locale: str) -> None:
    profile = ProviderProfile("Google Cloud TTS", "Chirp3-HD", "", "gcloud-key")

    service = build_speech_service(profile, language)

    assert isinstance(service, GoogleTTSService)
    assert service._lang_code == locale


def test_text_only_vendor_has_no_speech() -> None:
    with pytest.raises(ValueError, match="Anthropic has no speech"):
        build_speech_service(ProviderProfile("Anthropic"), Language.ENGLISH)


def test_speech_service_follows_the_active_speech_route() -> None:
    settings = Settings()
    settings.speech_providers = {
        "Gemini": ProviderProfile(
            "Gemini", GEMINI.models["speech"], GEMINI.base_url, "AIza", "gemini"
        )
    }
    settings.active_speech_provider = "Gemini"

    assert isinstance(
        speech_service_for(settings, Language.ENGLISH), GeminiSpeechService
    )


def test_without_a_speech_route_falls_back_to_google_cloud_tts() -> None:
    assert isinstance(
        speech_service_for(Settings(), Language.ENGLISH), GoogleTTSService
    )


def test_no_speech_route_and_no_cloud_key_means_no_speech() -> None:
    assert optional_speech_service(Settings(), Language.ENGLISH) is None


def test_cloud_key_alone_still_speaks(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(envs, "GOOGLE_TTS_KEY", "cloud-key")
    assert isinstance(
        optional_speech_service(Settings(), Language.ENGLISH), GoogleTTSService
    )


def _doubao(language: Language = Language.ENGLISH) -> DoubaoSpeechService:
    profile = ProviderProfile(
        CUSTOM_VENDOR,
        DOUBAO.models["speech"],
        DOUBAO.base_url,
        "speech-key",
        preset="doubao_speech",
    )
    service = build_speech_service(profile, language)
    assert isinstance(service, DoubaoSpeechService)
    return service


def _doubao_reply(*lines: dict[str, Any]) -> httpx.Response:
    return httpx.Response(200, text="\n".join(json.dumps(line) for line in lines))


async def test_doubao_speech_joins_the_streamed_mp3(server: dict[str, Any]) -> None:
    first, second = b"ID3" + b"\x00" * 8, b"\xff\xfb" + b"\x00" * 8
    server["response"] = _doubao_reply(
        {"code": 0, "message": "", "data": base64.b64encode(first).decode()},
        {"code": 0, "message": "", "data": base64.b64encode(second).decode()},
        {"code": 20000000, "message": "OK", "data": None},
    )

    assert await _doubao().synthesize("Hello there.") == first + second

    (post,) = server["requests"]
    assert str(post.url) == "https://openspeech.bytedance.com/api/v3/tts/unidirectional"
    assert post.headers["X-Api-Key"] == "speech-key"
    assert post.headers["X-Api-Resource-Id"] == "seed-tts-2.0"
    assert post.headers["X-Api-Request-Id"]
    params = json.loads(post.content)["req_params"]
    assert params["text"] == "Hello there."
    assert params["audio_params"]["format"] == "mp3"
    assert params["speaker"] in DOUBAO_VOICES[Language.ENGLISH].voices
    # Dacey and Tim sound American only when asked to (heard 2026-12-13).
    assert json.loads(params["additions"]) == {
        "explicit_language": "en",
        "context_texts": ["Speak in a General American accent."],
    }


@pytest.mark.parametrize(
    ("language", "code"),
    [
        (Language.SPANISH, "es-mx"),
        (Language.FRENCH, "fr"),
        (Language.GERMAN, "de"),
        (Language.JAPANESE, "ja"),
        (Language.KOREAN, "ko"),
        (Language.CHINESE_S, "zh-cn"),
        (Language.CHINESE_T, "zh-cn"),
    ],
)
async def test_doubao_speech_speaks_each_target_language(
    server: dict[str, Any], language: Language, code: str
) -> None:
    server["response"] = _doubao_reply(
        {"code": 0, "data": base64.b64encode(b"ID3").decode()},
        {"code": 20000000, "message": "OK"},
    )

    await _doubao(language).synthesize("…")

    params = json.loads(server["requests"][0].content)["req_params"]
    assert json.loads(params["additions"]) == {"explicit_language": code}
    assert params["speaker"] in DOUBAO_VOICES[language].voices


async def test_doubao_speech_error_inside_a_200_is_raised(
    server: dict[str, Any],
) -> None:
    # A key without the resource is refused in the body, after a 200.
    server["response"] = _doubao_reply(
        {"code": 45000030, "message": "requested resource not granted"}
    )

    with pytest.raises(DoubaoSpeechError, match="not granted"):
        await _doubao().synthesize("Hi")


async def test_doubao_speech_without_audio_is_an_error(server: dict[str, Any]) -> None:
    server["response"] = _doubao_reply({"code": 20000000, "message": "OK"})

    with pytest.raises(RuntimeError, match="no audio"):
        await _doubao().synthesize("Hi")


async def test_doubao_speech_http_error_carries_the_status(
    server: dict[str, Any],
) -> None:
    server["response"] = httpx.Response(401, json={"error": "invalid api key"})

    with pytest.raises(SpeechError) as caught:
        await _doubao().synthesize("Hi")

    assert caught.value.status_code == 401


def test_doubao_speech_covers_every_target_language() -> None:
    assert set(DOUBAO_VOICES) == set(TARGET_LANGUAGES)


VERCEL = PRESETS["vercel"]


def _vercel_profile(model: str = "") -> ProviderProfile:
    return ProviderProfile(
        vendor=CUSTOM_VENDOR,
        model=model or VERCEL.models["speech"],
        base_url=VERCEL.base_url,
        api_key="vck-key",
        preset="vercel",
    )


async def test_vercel_speech_uses_the_gateways_own_protocol(
    server: dict[str, Any],
) -> None:
    # Vercel has no /audio/speech; its AI SDK speech endpoint answers JSON
    # with base64 audio (2026-12-19).
    mp3 = b"ID3fake-mp3"
    server["response"] = httpx.Response(
        200, json={"audio": base64.b64encode(mp3).decode(), "warnings": []}
    )
    service = build_speech_service(
        _vercel_profile("microsoft/mai-voice-2-flash"), Language.ENGLISH
    )

    assert await service.synthesize("hello") == mp3

    request = server["requests"][0]
    assert str(request.url) == "https://ai-gateway.vercel.sh/v3/ai/speech-model"
    assert request.headers["authorization"] == "Bearer vck-key"
    assert request.headers["ai-gateway-protocol-version"] == "0.0.1"
    assert request.headers["ai-model-id"] == "microsoft/mai-voice-2-flash"
    body = json.loads(request.content)
    assert body["text"] == "hello"
    assert body["outputFormat"] == "mp3"
    # MAI voices speak the variety asked for; General American for English.
    assert body["language"] == "en-US"
    assert "voice" not in body


@pytest.mark.parametrize(
    ("language", "sent"),
    [
        (Language.CHINESE_S, "zh-CN"),
        (Language.CHINESE_T, "zh-TW"),
        (Language.KOREAN, "ko-KR"),
    ],
)
async def test_vercel_mai_speech_gets_the_target_locale(
    server: dict[str, Any], language: Language, sent: str
) -> None:
    server["response"] = httpx.Response(
        200, json={"audio": base64.b64encode(b"ID3x").decode()}
    )

    await build_speech_service(
        _vercel_profile("microsoft/mai-voice-2-flash"), language
    ).synthesize("hi")

    assert json.loads(server["requests"][0].content)["language"] == sent


async def test_vercel_japanese_falls_back_to_an_openai_voice(
    server: dict[str, Any],
) -> None:
    # MAI has no Japanese voice: it read Japanese with en-US-Harper
    # (2026-12-19). OpenAI's tts-1 costs the same.
    server["response"] = httpx.Response(
        200, json={"audio": base64.b64encode(b"ID3x").decode()}
    )

    await build_speech_service(
        _vercel_profile("microsoft/mai-voice-2-flash"), Language.JAPANESE
    ).synthesize("hi")

    request = server["requests"][0]
    assert request.headers["ai-model-id"] == "openai/tts-1"
    body = json.loads(request.content)
    assert "language" not in body
    assert body["voice"] in speech.OPENAI_VOICES


async def test_vercel_openai_speech_gets_a_random_openai_voice(
    server: dict[str, Any],
) -> None:
    server["response"] = httpx.Response(
        200, json={"audio": base64.b64encode(b"ID3x").decode()}
    )
    service = build_speech_service(_vercel_profile("openai/tts-1"), Language.ENGLISH)

    await service.synthesize("hello")

    body = json.loads(server["requests"][0].content)
    assert body["voice"] in speech.OPENAI_VOICES
    # OpenAI's speech models ignore a language and say so.
    assert "language" not in body


async def test_vercel_speech_without_audio_is_an_error(server: dict[str, Any]) -> None:
    server["response"] = httpx.Response(200, json={"warnings": []})

    with pytest.raises(RuntimeError, match="no audio"):
        await build_speech_service(_vercel_profile(), Language.ENGLISH).synthesize(
            "hello"
        )


async def test_vercel_speech_takes_mp3_without_an_id3_tag(
    server: dict[str, Any],
) -> None:
    # openai/tts-1 through Vercel starts with a frame sync, no ID3 tag.
    mp3 = b"\xff\xf3\x84\xc4" + b"\x00" * 16
    server["response"] = httpx.Response(
        200, json={"audio": base64.b64encode(mp3).decode()}
    )

    result = await build_speech_service(_vercel_profile(), Language.ENGLISH).synthesize(
        "hello"
    )

    assert result == mp3
