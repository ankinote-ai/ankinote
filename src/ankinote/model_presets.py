"""Provider presets: one pasted key fills the text, image and speech routes.

The wizard recommends Gemini: one AI Studio key serves all three routes. With
the interface in Simplified Chinese it recommends Bailian instead, since
Gemini, OpenAI and Claude can't be reached from mainland China. The other
presets are offered under "Advanced", per route, matching what 0.x offered
(plus DeepSeek, Bailian, Volcengine Ark, Doubao Speech and the OpenAI/Gemini
speech models).

Recommended models are the cheapest that make a good card. The ids are
release data, checked against each provider's model page on 2026-11-13. A saved route whose profile names a preset (see
``ProviderProfile.preset``) follows that preset's model on every load, so an
upgrade moves users who never edited the route to the new recommended model.
Editing the model clears the marker and the route is left alone from then on.
"""

from dataclasses import dataclass, field
from typing import Literal

type Route = Literal["text", "image", "speech"]
ROUTES: tuple[Route, ...] = ("text", "image", "speech")

# Vendor of a user-supplied OpenAI-compatible endpoint (custom base URL and
# model id): a local server, a third-party API, or DeepSeek.
CUSTOM_VENDOR = "Custom / Other"
CUSTOM_PRESET = "custom"
# Google Cloud Text-to-Speech: its own API and key, unlike Gemini's speech
# models, which take the AI Studio key. An AI Studio key is restricted to the
# Gemini API, and Cloud TTS needs billing on, so it stays an Advanced option
# rather than the default (checked 2026-11-25).
GOOGLE_TTS_VENDOR = "Google Cloud TTS"
FAL_VENDOR = "Fal"
# Alibaba Cloud Model Studio, Beijing region. Text goes through the
# OpenAI-compatible base saved on the profile; images and speech through
# DashScope's own API on the same host (``/api/v1``). The public host takes a
# key from any workspace (checked 2026-12-11).
BAILIAN_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
# Volcengine Ark (火山方舟), Beijing region, pay-as-you-go: text through
# LiteLLM's volcengine provider, images through Ark's OpenAI-style
# ``images/generations``.
ARK_BASE_URL = "https://ark.cn-beijing.volces.com/api/v3"
# Doubao Speech (豆包语音): Volcengine's speech product, with a key of its
# own from the speech console; an Ark key doesn't work there.
DOUBAO_SPEECH_BASE_URL = "https://openspeech.bytedance.com/api/v3"
# Volcengine Agent Plan: a subscription whose one key serves Seedream and
# Doubao TTS through the API, each on its own host. Its text models may only
# be used from AI coding tools, so the preset has no text route (2026-12-19).
VOLCENGINE_PLAN_IMAGE_BASE_URL = "https://ark.cn-beijing.volces.com/api/plan/v3"
VOLCENGINE_PLAN_SPEECH_BASE_URL = "https://openspeech.bytedance.com/api/v3/plan"
# Gateways to many vendors' models, each saved as an OpenAI-compatible
# profile and called through the OpenAI route; model ids name the vendor
# ("deepseek/deepseek-v4.1-flash"). Command Code serves text only.
COMMANDCODE_BASE_URL = "https://api.commandcode.ai/provider/v1"
VERCEL_BASE_URL = "https://ai-gateway.vercel.sh/v1"


@dataclass(frozen=True, slots=True)
class Preset:
    """One provider the wizard offers, with its recommended model per route.

    A route missing from ``models`` is one the provider cannot serve with the
    same key; the wizard says so up front. ``recommended`` marks the wizard's
    pick; ``recommended_locales`` lists interface languages where this preset
    is the pick instead. ``route_base_urls`` gives a route served from
    another host than ``base_url``.
    """

    id: str
    label: str
    vendor: str
    base_url: str
    litellm_provider: str
    model_prefix: str = ""
    models: dict[Route, str] = field(default_factory=dict)
    key_url: str = ""
    recommended: bool = False
    recommended_locales: frozenset[str] = frozenset()
    route_base_urls: dict[Route, str] = field(default_factory=dict)

    def base_url_for(self, route: Route) -> str:
        """The base URL a profile for ``route`` is saved with."""
        return self.route_base_urls.get(route, self.base_url)


PRESETS: dict[str, Preset] = {
    preset.id: preset
    for preset in (
        Preset(
            id="gemini",
            label="Gemini",
            vendor="Gemini",
            base_url="https://generativelanguage.googleapis.com/v1beta",
            litellm_provider="gemini",
            model_prefix="gemini/",
            models={
                # Not gemini-3.5-flash-lite, though its output is 2.5x
                # cheaper: it swaps a sentence's phrase for a different
                # dictionary phrase ("talk down on" → "talk down to", 5 of
                # 10 cards; 3.8-flash 0 of 10) and leaves Japanese readings
                # out (docs/roadmap.md, 2026-12-07).
                "text": "gemini/gemini-3.8-flash",
                "image": "gemini/gemini-3.1-flash-lite-image",
                "speech": "gemini/gemini-3.8-flash-lite-tts",
            },
            key_url="https://aistudio.google.com/apikey",
            recommended=True,
        ),
        Preset(
            id="openai",
            label="OpenAI",
            vendor="OpenAI",
            base_url="https://api.openai.com/v1",
            litellm_provider="openai",
            models={
                "text": "gpt-6-luna",
                # Same token price as sunburst; flare is the faster one.
                "image": "gpt-image-2.6-flare",
                # The only model /v1/audio/speech serves; OpenAI lists it as
                # deprecated with shutdown 2027-01-06 and no replacement yet.
                "speech": "gpt-4o-mini-tts",
            },
            key_url="https://platform.openai.com/api-keys",
        ),
        Preset(
            id="deepseek",
            label="DeepSeek",
            # Saved as an OpenAI-compatible profile, as every release has
            # (older installs read the same settings.json); the text service
            # still calls it through LiteLLM's own DeepSeek provider.
            vendor=CUSTOM_VENDOR,
            base_url="https://api.deepseek.com",
            litellm_provider="deepseek",
            models={"text": "deepseek-flash"},
            key_url="https://platform.deepseek.com/api_keys",
        ),
        Preset(
            id="anthropic",
            label="Claude",
            vendor="Anthropic",
            base_url="https://api.anthropic.com/v1",
            litellm_provider="anthropic",
            models={"text": "claude-haiku-5-5"},
            key_url="https://console.anthropic.com/settings/keys",
        ),
        Preset(
            id="bailian",
            label="Alibaba Cloud Bailian",
            # Saved as an OpenAI-compatible profile, like DeepSeek: an older
            # release still writes cards with it (its pictures and audio fail).
            vendor=CUSTOM_VENDOR,
            base_url=BAILIAN_BASE_URL,
            litellm_provider="dashscope",
            models={
                # Not deepseek-v4.1-flash, which Bailian sells at DeepSeek's
                # own prices: its output costs 1.5-3x more (2026-12-11).
                "text": "qwen3.8-flash",
                # 0.18 元 an image; z-image-turbo (0.1 元) drew a flatter
                # picture of "hesitate" in the 2026-12-11 smoke test.
                "image": "qwen-image-3.0",
                # Billed by token, about 0.0005 元 a sentence: 8x less than
                # qwen3-tts-flash, which is billed by character.
                "speech": "qwen-audio-3.1-tts-flash",
            },
            key_url="https://bailian.console.aliyun.com/cn-beijing/?tab=model#/api-key",
            recommended_locales=frozenset({"zh-CN"}),
        ),
        Preset(
            id="volcengine",
            label="Volcengine Ark",
            # Saved as an OpenAI-compatible profile, like Bailian: an older
            # release still writes cards with it.
            vendor=CUSTOM_VENDOR,
            base_url=ARK_BASE_URL,
            litellm_provider="volcengine",
            models={
                # The DeepSeek model the DeepSeek preset uses, served by Ark;
                # it reads pictures, unlike deepseek-v4-flash, which answers
                # about a picture it can't see (2026-12-13).
                "text": "deepseek-v4-1-flash-261017",
                # About 11 s a picture; seedream-5.0-pro takes 55 s and 5.5
                # writes signposts into the picture.
                "image": "doubao-seedream-5-0-flash-260915",
            },
            key_url="https://console.volcengine.com/ark/region:ark+cn-beijing/apiKey",
        ),
        Preset(
            id="doubao_speech",
            label="Doubao Speech",
            vendor=CUSTOM_VENDOR,
            base_url=DOUBAO_SPEECH_BASE_URL,
            litellm_provider="",
            # Doubao TTS 2.0, a native voice per target language.
            models={"speech": "seed-tts-2.0"},
            key_url="https://console.volcengine.com/speech/new/setting/apikeys",
        ),
        Preset(
            id="volcengine_plan",
            label="Volcengine Agent Plan",
            vendor=CUSTOM_VENDOR,
            base_url=VOLCENGINE_PLAN_IMAGE_BASE_URL,
            route_base_urls={"speech": VOLCENGINE_PLAN_SPEECH_BASE_URL},
            litellm_provider="",
            # The Ark and Doubao Speech presets' models, which the plan
            # includes (2026-12-19).
            models={
                "image": "doubao-seedream-5-0-flash-260915",
                "speech": "seed-tts-2.0",
            },
            key_url="https://console.volcengine.com/ark/region:ark+cn-beijing/apiKey",
        ),
        Preset(
            id="commandcode",
            label="Command Code",
            vendor=CUSTOM_VENDOR,
            base_url=COMMANDCODE_BASE_URL,
            litellm_provider="openai",
            models={"text": "deepseek/deepseek-v4.1-flash"},
            key_url="https://commandcode.ai/settings/keys",
        ),
        Preset(
            id="vercel",
            label="Vercel AI Gateway",
            vendor=CUSTOM_VENDOR,
            base_url=VERCEL_BASE_URL,
            litellm_provider="openai",
            models={
                "text": "deepseek/deepseek-v4.1-flash",
                # $0.009 a picture; recraft-v4.1-flash ($0.007) drew
                # "hesitate" too abstractly, flux-2-klein-9b wrote a word
                # into the picture (2026-12-19).
                "image": "bfl/flux-3-image-klein",
                # Through Vercel's own speech protocol (services/speech.py),
                # $15 per million characters. microsoft/mai-voice-2-flash
                # costs the same and takes the target locale ("en-US"), but
                # has no Japanese voice (2026-12-19).
                "speech": "openai/tts-1",
            },
            key_url="https://vercel.com/d?to=%2F%5Bteam%5D%2F%7E%2Fai-gateway%2Fapi-keys&title=AI+Gateway+API+Keys",
        ),
        Preset(
            id="fal",
            label="FAL.AI",
            vendor=FAL_VENDOR,
            base_url="https://fal.run",
            litellm_provider="fal_ai",
            model_prefix="fal_ai/",
            # $0.005 a picture: the most even flat style of the three, with
            # the subject large. fal-ai/flux-2/flash costs the same and shows
            # actions better but drew "exhausted" as crying; flux/schnell
            # ($0.003) drew subjects small and drifted in style (2026-12-19).
            models={"image": "fal_ai/fal-ai/z-image/turbo"},
            key_url="https://fal.ai/dashboard/keys",
        ),
        Preset(
            id="google_tts",
            label="Google Cloud TTS",
            vendor=GOOGLE_TTS_VENDOR,
            base_url="https://texttospeech.googleapis.com/v1",
            litellm_provider="",
            # A voice family; each synthesis picks a random voice in it.
            models={"speech": "Chirp3-HD"},
            # A Cloud console key, restricted to Cloud TTS; the wizard lists
            # the other steps (billing, enabling the API).
            key_url="https://console.cloud.google.com/apis/credentials",
        ),
        Preset(
            id=CUSTOM_PRESET,
            label="OpenAI-compatible",
            vendor=CUSTOM_VENDOR,
            base_url="",
            litellm_provider="openai",
        ),
    )
}


def get_preset(preset_id: str) -> Preset:
    """Return a preset by id; raise ``KeyError`` for an unknown one."""
    return PRESETS[preset_id]


def preset_for(vendor: str, base_url: str) -> Preset:
    """Find the preset a saved profile belongs to.

    Profiles saved by 0.x carry no preset id, so match by vendor, and for
    OpenAI-compatible endpoints by base URL (DeepSeek is one of those).
    """
    base = base_url.rstrip("/")
    for preset in PRESETS.values():
        if preset.id == CUSTOM_PRESET:
            continue
        urls = {preset.base_url, *preset.route_base_urls.values()}
        if preset.vendor == vendor and (
            vendor != CUSTOM_VENDOR or base in {url.rstrip("/") for url in urls}
        ):
            return preset
    return PRESETS[CUSTOM_PRESET]
