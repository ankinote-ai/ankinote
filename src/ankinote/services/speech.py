"""Speech from Gemini, Bailian and OpenAI-style ``/audio/speech`` endpoints.

Cards store audio as MP3. OpenAI and Bailian return MP3 directly; Gemini
returns 16-bit PCM (bare or wrapped in WAV), which is encoded to MP3 here.
"""

import asyncio
import base64
import io
import random
import re
import wave
from typing import Any

import httpx
import lameenc

from ankinote.consts import Language
from ankinote.services.ai import GenerationTimeoutError
from ankinote.services.dashscope import native_base

REQUEST_TIMEOUT_SECONDS = 60
_ERROR_BODY_LIMIT = 300

# Gemini's prebuilt voices; each one speaks every supported language.
GEMINI_VOICES = (
    "Zephyr", "Puck", "Charon", "Kore", "Fenrir", "Leda", "Orus", "Aoede",
    "Callirrhoe", "Autonoe", "Enceladus", "Iapetus", "Umbriel", "Algieba",
    "Despina", "Erinome", "Algenib", "Rasalgethi", "Laomedeia", "Achernar",
    "Alnilam", "Schedar", "Gacrux", "Pulcherrima", "Achird", "Zubenelgenubi",
    "Vindemiatrix", "Sadachbia", "Sadaltager", "Sulafat",
)  # fmt: skip
OPENAI_VOICES = ("alloy", "ash", "coral", "echo", "fable", "nova", "onyx", "sage")

# qwen-audio-3.1-tts-flash voices per target language. A voice speaks only its
# own language (another one is an InvalidParameter), so each language gets
# the voices whose accent matches its variety in ``consts.VARIETIES``:
# English the American ones (Emily, Luna, Eric and Luca are British),
# Spanish the Mexican one, Chinese plain standard Mandarin (no dialect,
# child, ABC-accent or breathy voices). Traditional Chinese shares the
# Mandarin voices; none is listed with a Taiwan accent (2026-12-11).
# https://help.aliyun.com/zh/model-studio/qwen-audio-tts-voice-list
_MANDARIN_VOICES = (
    "yuxiaoyun_v3.1", "xiaxiaochen_v3.1", "wenhuaiqing_v3.1", "xieshurou_v3.1",
    "yeqinghe_v3.1", "longyan_v3.1", "anmingyuan_v3.1", "longze_v3.1",
    "longshu_v3.1", "longcheng_v3.1",
)  # fmt: skip
_AMERICAN_VOICES = (
    "Abby_v3.1", "Annie_v3.1", "Ava_v3.1", "Beth_v3.1", "Betty_v3.1",
    "Cally_v3.1", "Cindy_v3.1", "Donna_v3.1", "Andy_v3.1", "Brian_v3.1",
    "David_v3.1",
)  # fmt: skip
BAILIAN_VOICES: dict[Language, tuple[str, ...]] = {
    Language.ENGLISH: _AMERICAN_VOICES,
    Language.JAPANESE: ("qwen-audio-3.1-tts-flash-nagi_ja",),
    Language.KOREAN: ("qwen-audio-3.1-tts-flash-haneul_ko",),
    Language.FRENCH: ("qwen-audio-3.1-tts-flash-aube_fr",),
    Language.GERMAN: ("qwen-audio-3.1-tts-flash-lerche_de",),
    Language.SPANISH: ("qwen-audio-3.1-tts-flash-brisa_es_mx",),
    Language.CHINESE_S: _MANDARIN_VOICES,
    Language.CHINESE_T: _MANDARIN_VOICES,
}
# ``language_hints`` codes; the first one is used.
_BAILIAN_HINTS: dict[Language, str] = {
    Language.ENGLISH: "en",
    Language.JAPANESE: "ja",
    Language.KOREAN: "ko",
    Language.FRENCH: "fr",
    Language.GERMAN: "de",
    Language.SPANISH: "es",
    Language.CHINESE_S: "zh",
    Language.CHINESE_T: "zh",
}
_PCM_RATE = 24_000


class SpeechError(RuntimeError):
    """The provider refused or failed a speech request."""

    def __init__(self, provider: str, response: httpx.Response) -> None:
        self.status_code = response.status_code
        body = " ".join(response.text.split())[:_ERROR_BODY_LIMIT]
        super().__init__(
            f"{provider} speech failed (HTTP {response.status_code}): {body}"
        )


def encode_mp3(pcm: bytes, *, sample_rate: int, channels: int = 1) -> bytes:
    """Encode 16-bit little-endian PCM as MP3."""
    encoder = lameenc.Encoder()
    encoder.set_bit_rate(64)
    encoder.set_in_sample_rate(sample_rate)
    encoder.set_channels(channels)
    encoder.set_quality(2)
    return bytes(encoder.encode(pcm) + encoder.flush())


def audio_to_mp3(data: bytes, mime_type: str) -> bytes:
    """Turn what a speech API returned into MP3 bytes."""
    mime = mime_type.lower()
    if "mp3" in mime or "mpeg" in mime or data[:3] == b"ID3":
        return data
    if "wav" in mime or data[:4] == b"RIFF":
        with wave.open(io.BytesIO(data)) as wav:
            if wav.getsampwidth() != 2:
                raise ValueError(f"Unsupported WAV sample width {wav.getsampwidth()}")
            pcm = wav.readframes(wav.getnframes())
            return encode_mp3(
                pcm, sample_rate=wav.getframerate(), channels=wav.getnchannels()
            )
    if "l16" in mime or "pcm" in mime:
        rate = re.search(r"rate=(\d+)", mime)
        return encode_mp3(data, sample_rate=int(rate.group(1)) if rate else _PCM_RATE)
    raise ValueError(f"Unsupported speech audio format {mime_type!r}")


def _find_audio(node: Any) -> tuple[str, str] | None:
    """Find the first base64 audio item and its MIME type in a response.

    Accepts the Interactions API shape (``{"type": "audio", "data": …,
    "mime_type": …}`` inside ``steps``) and the older ``generateContent``
    shape (``{"inlineData": {"mimeType": …, "data": …}}``).
    """
    if isinstance(node, dict):
        mime = node.get("mime_type") or node.get("mimeType") or ""
        data = node.get("data")
        if isinstance(data, str) and (
            node.get("type") == "audio" or mime.startswith("audio")
        ):
            return data, mime
        children = node.values()
    elif isinstance(node, list):
        children = node
    else:
        return None
    for child in children:
        found = _find_audio(child)
        if found:
            return found
    return None


class _HttpSpeech:
    """Shared plumbing: no voice cache to warm, one request per synthesis."""

    provider = ""

    async def warmup(self) -> None:
        """Nothing to prefetch."""

    def clear_cache(self) -> None:
        """Nothing cached."""

    async def _post(
        self, url: str, *, headers: dict[str, str], body: dict
    ) -> httpx.Response:
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT_SECONDS):
                async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
                    response = await client.post(url, headers=headers, json=body)
        except TimeoutError as exc:
            raise GenerationTimeoutError(
                "Speech generation", REQUEST_TIMEOUT_SECONDS
            ) from exc
        if response.is_error:
            raise SpeechError(self.provider, response)
        return response

    async def _get(self, url: str) -> httpx.Response:
        """Download what a reply links to (Bailian's audio URL lasts 24 h)."""
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT_SECONDS):
                async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT_SECONDS) as client:
                    response = await client.get(url)
        except TimeoutError as exc:
            raise GenerationTimeoutError(
                "Speech generation", REQUEST_TIMEOUT_SECONDS
            ) from exc
        if response.is_error:
            raise SpeechError(self.provider, response)
        return response


class GeminiSpeechService(_HttpSpeech):
    """Gemini TTS through the Interactions API, with a random voice per clip."""

    provider = "Gemini"

    def __init__(self, *, model: str, api_key: str, base_url: str) -> None:
        self._model = model.removeprefix("gemini/")
        self._api_key = api_key
        self._url = f"{base_url.rstrip('/')}/interactions"

    async def synthesize(self, text: str) -> bytes:
        """Speak ``text``; the model detects its language."""
        body = {
            "model": self._model,
            "input": [
                {"type": "user_input", "content": [{"type": "text", "text": text}]}
            ],
            "response_format": {"type": "audio"},
            "generation_config": {
                "speech_config": [{"voice": random.choice(GEMINI_VOICES)}]
            },
            "store": False,
        }
        response = await self._post(
            self._url, headers={"x-goog-api-key": self._api_key}, body=body
        )
        found = _find_audio(response.json())
        if found is None:
            raise RuntimeError("Gemini speech returned no audio")
        data, mime = found
        return audio_to_mp3(base64.b64decode(data), mime)


class BailianSpeechService(_HttpSpeech):
    """Qwen-Audio TTS through DashScope's ``SpeechSynthesizer``, in a random
    voice of the target language.

    The voices belong to ``qwen-audio-3.1-tts-flash``; another model needs
    its own voices, and is refused until they're added here.
    """

    provider = "Bailian"

    def __init__(
        self, *, model: str, api_key: str, base_url: str, language: Language
    ) -> None:
        self._model = model.removeprefix("dashscope/")
        self._api_key = api_key
        self._url = f"{native_base(base_url)}/services/audio/tts/SpeechSynthesizer"
        if language not in BAILIAN_VOICES:
            raise ValueError(f"Bailian has no voice for {language.value}")
        self._voices = BAILIAN_VOICES[language]
        self._hint = _BAILIAN_HINTS[language]

    async def synthesize(self, text: str) -> bytes:
        """Speak ``text`` as MP3, downloaded from the URL the reply gives."""
        body = {
            "model": self._model,
            "input": {
                "text": text,
                "voice": random.choice(self._voices),
                "format": "mp3",
                "language_hints": [self._hint],
            },
        }
        headers = {"Authorization": f"Bearer {self._api_key}"}
        response = await self._post(self._url, headers=headers, body=body)
        try:
            url = response.json()["output"]["audio"]["url"]
        except KeyError, TypeError, ValueError:
            url = None
        if not isinstance(url, str) or not url:
            raise RuntimeError("Bailian speech returned no audio")
        # Asked for MP3; the download's content type isn't always audio/mpeg.
        return (await self._get(url)).content


def _takes_instructions(model: str) -> bool:
    """Whether an OpenAI speech model follows ``instructions``: tts-1 and
    tts-1-hd don't."""
    return not model.startswith("tts-1")


class OpenAISpeechService(_HttpSpeech):
    """OpenAI's ``/audio/speech``, or any server that copies it.

    Given a ``variety`` ("English (US)"), models that take ``instructions``
    are told to speak it (the language alone comes from the text). Leave it out for servers
    that copy the API: they may reject the field.
    """

    provider = "OpenAI"

    def __init__(
        self,
        *,
        model: str,
        api_key: str,
        base_url: str,
        voices: tuple[str, ...] = OPENAI_VOICES,
        variety: str | None = None,
    ) -> None:
        self._model = model.removeprefix("openai/")
        self._api_key = api_key
        self._url = f"{base_url.rstrip('/')}/audio/speech"
        self._voices = voices
        self._instructions = (
            f"Speak {variety} with its standard pronunciation."
            if variety and _takes_instructions(self._model)
            else None
        )

    async def synthesize(self, text: str) -> bytes:
        """Speak ``text`` as MP3 in a random voice."""
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        body = {
            "model": self._model,
            "input": text,
            "voice": random.choice(self._voices),
            "response_format": "mp3",
        }
        if self._instructions:
            body["instructions"] = self._instructions
        response = await self._post(self._url, headers=headers, body=body)
        return audio_to_mp3(response.content, response.headers.get("content-type", ""))
