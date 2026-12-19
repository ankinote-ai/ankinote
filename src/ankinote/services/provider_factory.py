"""Build AI services from provider profiles, shared by the CLI and GUI."""

import uuid

from ankinote.config import envs
from ankinote.consts import Language, variety_label
from ankinote.model_presets import FAL_VENDOR, GOOGLE_TTS_VENDOR, PRESETS, preset_for
from ankinote.services.ai import (
    DISABLE_REASONING,
    ImageGenerationService,
    LiteLLMImageService,
    LiteLLMTextService,
    Thinking,
    resolve_thinking,
)
from ankinote.services.ark import ArkImageService
from ankinote.services.dashscope import DashScopeImageService
from ankinote.services.fal import FalImageService
from ankinote.services.speech import (
    BailianSpeechService,
    DoubaoSpeechService,
    GeminiSpeechService,
    OpenAISpeechService,
    VercelSpeechService,
)
from ankinote.services.tts import GoogleTTSService, SpeechService, google_tts_locale
from ankinote.settings import CUSTOM_VENDOR, ProviderProfile, Settings, active_profile

# Sent to an OpenAI-compatible endpoint saved without a key (a local server
# may need none). Given no key at all, LiteLLM sends ``OPENAI_API_KEY`` from
# the environment, or from a ``.env`` it loads itself: the user's OpenAI key
# would go to another server.
NO_KEY = "no-key"


def _api_key(profile: ProviderProfile) -> str | None:
    """The key to send; ``None`` lets the library look up its own."""
    if profile.api_key:
        return profile.api_key
    return NO_KEY if profile.vendor == CUSTOM_VENDOR else None


def _completion_base(profile: ProviderProfile) -> str | None:
    """The ``api_base`` LiteLLM expects for chat completions.

    Stored Anthropic bases end in ``/v1`` (the model-list endpoint needs it),
    but LiteLLM appends ``/v1/messages`` itself.
    """
    base = profile.base_url.rstrip("/")
    if profile.vendor == "Anthropic":
        base = base.removesuffix("/v1")
    return base or None


# Presets saved as OpenAI-compatible profiles that are known vendors: text
# goes through LiteLLM's own provider for each, images and speech through
# their own services. Doubao Speech serves speech only; Volcengine Agent
# Plan pictures and speech, through the Ark and Doubao services.
_COMPATIBLE_PRESETS = (
    "deepseek",
    "bailian",
    "volcengine",
    "doubao_speech",
    "volcengine_plan",
    "commandcode",
    "vercel",
)
# Gateways called through the OpenAI route. Thinking goes in the body (the
# OpenAI route would drop ``reasoning_effort`` for a model it doesn't know),
# with each gateway's own word for "off".
_GATEWAY_OFF_EFFORT = {"commandcode": "off", "vercel": "none"}


def _compatible_preset(profile: ProviderProfile) -> str:
    """The known vendor behind an OpenAI-compatible profile, else ``""``.

    Saved from its preset, or found by base URL (a model the user picked
    clears the preset).
    """
    if profile.preset in _COMPATIBLE_PRESETS:
        return profile.preset
    if profile.vendor != CUSTOM_VENDOR:
        return ""
    found = preset_for(profile.vendor, profile.base_url).id
    return found if found in _COMPATIBLE_PRESETS else ""


def _is_bailian(profile: ProviderProfile) -> bool:
    return _compatible_preset(profile) == "bailian"


def _is_custom(profile: ProviderProfile) -> bool:
    """An OpenAI-compatible endpoint of the user's own: routed as OpenAI, and
    sent no ``reasoning_effort`` it didn't ask for (a local server may reject
    the parameter). The presets in ``_COMPATIBLE_PRESETS`` are saved like one
    but are known vendors."""
    return profile.vendor == CUSTOM_VENDOR and not _compatible_preset(profile)


def _session_headers(profile: ProviderProfile) -> dict[str, str]:
    """A fresh session id for a provider that wants one, else no headers.

    Command Code's Provider API answers 400 ``session_id_required`` without
    one (from 2026-12-23) and routes a session's requests to the same prompt
    cache. A text service is built per generation task (one CLI run, one web
    request), so its requests share one session.
    """
    if _compatible_preset(profile) == "commandcode":
        return {"CommandCode-Session-Id": str(uuid.uuid4())}
    return {}


def build_text_service(profile: ProviderProfile) -> LiteLLMTextService:
    """Assemble a text service from the active text provider profile.

    DeepSeek, Bailian and Volcengine Ark go through LiteLLM's own providers
    (``deepseek/<model>``, ``dashscope/<model>``, ``volcengine/<model>``),
    which know their prices and cached-token counts, unlike the OpenAI route.
    """
    preset = _compatible_preset(profile)
    provider = PRESETS[preset].litellm_provider if preset else ""
    return LiteLLMTextService(
        api_base=_completion_base(profile),
        api_key=_api_key(profile),
        force_openai_route=_is_custom(profile),
        model_prefix=f"{provider}/" if provider else "",
        headers=_session_headers(profile),
        effort_in_body=preset == "volcengine" or preset in _GATEWAY_OFF_EFFORT,
        off_effort=_GATEWAY_OFF_EFFORT.get(preset, DISABLE_REASONING),
        prefix_every_id=preset in _GATEWAY_OFF_EFFORT,
    )


# STEM cards think at this level unless the user picks another. Leaving it to
# the provider would differ widely: Gemini 3 thinks hard by default, while
# Anthropic (and recent OpenAI models) don't think at all unless asked.
STEM_THINKING = "medium"


def stem_reasoning_effort(
    choice: Thinking | None, profile: ProviderProfile
) -> str | None:
    """The ``reasoning_effort`` for STEM cards from a thinking ``choice``.

    :param choice: the level picked; ``None`` means :data:`STEM_THINKING`,
        except on a custom endpoint, which keeps the model's default.
    :param profile: the text provider the card is made with.
    :returns: the ``reasoning_effort`` to send, or ``None`` to send none.
    """
    unset = None if _is_custom(profile) else STEM_THINKING
    return resolve_thinking(choice, unset=unset)


def build_image_service(
    profile: ProviderProfile, *, image_size: int, model: str | None = None
) -> ImageGenerationService:
    """Use the selected profile and optional page-specific model override."""
    selected_model = model or profile.model
    if _compatible_preset(profile) in ("volcengine", "volcengine_plan"):
        return ArkImageService(
            model=selected_model,
            image_size=image_size,
            api_key=profile.api_key,
            base_url=profile.base_url,
        )
    if _is_bailian(profile):
        return DashScopeImageService(
            model=selected_model,
            image_size=image_size,
            api_key=profile.api_key,
            base_url=profile.base_url,
        )
    if _compatible_preset(profile) == "vercel":
        # Vercel's ids name the vendor ("bfl/…", "openai/…"): the OpenAI
        # route's prefix goes on every one, so none loses its vendor.
        return LiteLLMImageService(
            model=f"openai/{selected_model}",
            image_size=image_size,
            api_key=profile.api_key,
            api_base=profile.base_url,
        )
    if profile.vendor == FAL_VENDOR:
        return FalImageService(
            model=selected_model,
            image_size=image_size,
            api_key=profile.api_key or None,
            api_base=profile.base_url or None,
        )
    return LiteLLMImageService(
        model=selected_model,
        image_size=image_size,
        api_key=_api_key(profile),
        api_base=profile.base_url or None,
        force_openai_route=_is_custom(profile),
    )


def build_speech_service(profile: ProviderProfile, language: Language) -> SpeechService:
    """Assemble a speech service from a speech-route profile."""
    if _compatible_preset(profile) in ("doubao_speech", "volcengine_plan"):
        return DoubaoSpeechService(
            model=profile.model,
            api_key=profile.api_key,
            base_url=profile.base_url,
            language=language,
        )
    if _compatible_preset(profile) == "vercel":
        return VercelSpeechService(
            model=profile.model,
            api_key=profile.api_key,
            base_url=profile.base_url,
            # Google's Mandarin tags ("cmn-CN") are Google's own.
            locale=google_tts_locale(language).replace("cmn-", "zh-"),
        )
    if _is_bailian(profile):
        return BailianSpeechService(
            model=profile.model,
            api_key=profile.api_key,
            base_url=profile.base_url,
            language=language,
        )
    match profile.vendor:
        case "Gemini":
            # Gemini TTS takes no language or accent setting: it detects the
            # language from the text, and its docs advise against accent
            # instructions. Its English and Spanish accent isn't chosen.
            return GeminiSpeechService(
                model=profile.model, api_key=profile.api_key, base_url=profile.base_url
            )
        case "OpenAI":
            return OpenAISpeechService(
                model=profile.model,
                api_key=profile.api_key,
                base_url=profile.base_url,
                variety=variety_label(language),
            )
        case vendor if vendor == CUSTOM_VENDOR:
            # Self-hosted /audio/speech servers rarely know OpenAI's voice names.
            return OpenAISpeechService(
                model=profile.model,
                api_key=profile.api_key,
                base_url=profile.base_url,
                voices=("alloy",),
            )
        case vendor if vendor == GOOGLE_TTS_VENDOR:
            return GoogleTTSService(
                google_tts_locale(language),
                model=profile.model or "Chirp3-HD",
                api_key=profile.api_key or None,
            )
        case vendor:
            raise ValueError(f"{vendor or 'This provider'} has no speech models")


def speech_service_for(settings: Settings, language: Language) -> SpeechService:
    """The speech service for the active speech route.

    Without one, fall back to Google Cloud TTS with ``GOOGLE_TTS_KEY``, as
    0.x did.
    """
    profile = active_profile(settings, "speech")
    if profile is None:
        return GoogleTTSService(google_tts_locale(language))
    return build_speech_service(profile, language)


def optional_speech_service(
    settings: Settings, language: Language
) -> SpeechService | None:
    """Like :func:`speech_service_for`, but ``None`` when nothing can speak.

    For cards that work without audio (word cards): no speech route and no
    ``GOOGLE_TTS_KEY`` means "not set up", not an error per card.
    """
    if active_profile(settings, "speech") is None and not envs.GOOGLE_TTS_KEY:
        return None
    return speech_service_for(settings, language)


def configured_speech_service(
    settings: Settings, language: Language
) -> SpeechService | None:
    """The active speech route's service, or ``None`` when it is off.

    For the web app, which uses only what its pages set up: unlike
    :func:`optional_speech_service` (the CLI), no ``GOOGLE_TTS_KEY`` fallback.
    """
    profile = active_profile(settings, "speech")
    return build_speech_service(profile, language) if profile else None
