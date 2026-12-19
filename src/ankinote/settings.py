"""Configuration persistence shared by the CLI and GUI."""

import functools
import json
import os
import tempfile
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, fields
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, cast

from loguru import logger

from ankinote.card_theme import default_palette, palette_ids
from ankinote.config import envs
from ankinote.decks import DEFAULT_ROOT, LEGACY_ROOT, InvalidDeckRoot, clean_root
from ankinote.model_presets import (
    CUSTOM_VENDOR,
    GOOGLE_TTS_VENDOR,
    PRESETS,
    ROUTES,
    Route,
)

if TYPE_CHECKING:
    import httpx

# Vendor templates — the ones the GUI offers directly in the "Add provider"
# dialog (autofills Base URL + drives model discovery/fetch heuristics for a
# new profile). Anything else is reached by picking ``CUSTOM_VENDOR`` instead.
#
# Model lists here are only a fallback: `get_provider_models` first pulls the
# provider's chat models from litellm's bundled catalog and uses these curated
# ids only when that lookup fails or turns up empty.
PROVIDERS: dict[str, dict] = {
    "OpenAI": {
        "models": ["gpt-4o", "gpt-4o-mini", "o3-mini", "gpt-4.1"],
        "env_key": "OPENAI_API_KEY",
        "litellm_provider": "openai",
        "model_prefix": None,
        "api_base": "https://api.openai.com/v1",
    },
    "Anthropic": {
        "models": [
            "claude-sonnet-4-20250514",
            "claude-haiku-4-20250514",
        ],
        "env_key": "ANTHROPIC_API_KEY",
        "litellm_provider": "anthropic",
        "model_prefix": None,
        "api_base": "https://api.anthropic.com/v1",
    },
    "Gemini": {
        "models": [
            "gemini/gemini-2.0-flash",
            "gemini/gemini-2.5-pro-exp-03-25",
        ],
        "env_key": "GEMINI_API_KEY",
        "litellm_provider": "gemini",
        "model_prefix": "gemini/",
        "api_base": "https://generativelanguage.googleapis.com/v1beta",
    },
}

# Sentinel vendor for a user-supplied OpenAI-compatible endpoint (custom base
# URL + arbitrary model id), e.g. a local vLLM/Ollama/LM Studio server, a
# third-party OpenAI-compatible API, or a second account on a vendor not in
# ``PROVIDERS``/``IMAGE_PROVIDERS``. Offered alongside the curated vendors in
# the "Add provider" dialog for both text and image profiles.
CUSTOM_VENDOR_TEMPLATE: dict = {
    "models": [],
    "env_key": None,
    "litellm_provider": "openai",
    "model_prefix": None,
    "api_base": "",
}

# Substrings that disqualify an otherwise "chat" mode model from the
# picker — these variants require request shapes our generators don't send.
_EXCLUDED_NAME_SUBSTRINGS = ("-audio-", "-search-", "/container")


def _discover_models(
    litellm_provider: str, predicate: Callable[[str, dict], bool]
) -> tuple[str, ...]:
    """Filter litellm's bundled model catalog down to one provider's ids."""
    try:
        import litellm
    except ImportError:
        return ()

    models = [
        name
        for name, info in litellm.model_cost.items()
        if isinstance(info, dict)
        and info.get("litellm_provider") == litellm_provider
        and predicate(name, info)
    ]
    return tuple(sorted(models))


@functools.cache
def _discover_chat_models(
    litellm_provider: str, model_prefix: str | None
) -> tuple[str, ...]:
    """Pull the current chat-capable model ids for a provider from litellm's catalog."""

    def is_chat_model(name: str, info: dict) -> bool:
        return (
            info.get("mode") == "chat"
            and not name.startswith("ft:")
            and not any(sub in name for sub in _EXCLUDED_NAME_SUBSTRINGS)
            and (model_prefix is None or name.startswith(model_prefix))
        )

    return _discover_models(litellm_provider, is_chat_model)


def get_provider_models(provider: str) -> list[str]:
    """Return the current list of selectable chat model ids for a vendor."""
    info = PROVIDERS[provider]
    models = list(_discover_chat_models(info["litellm_provider"], info["model_prefix"]))
    return models or list(info["models"])


def _provider_request_headers_params(
    litellm_provider: str, api_key: str
) -> tuple[dict[str, str], dict[str, str]]:
    """Build the auth headers/query params for a provider's model-list endpoint."""
    if litellm_provider == "anthropic":
        return {"x-api-key": api_key, "anthropic-version": "2023-06-01"}, {
            "limit": "1000"
        }
    if litellm_provider in {"gemini", "vertex_ai"}:
        # In a header, not ``?key=``, so the key stays out of URL logs.
        return {"x-goog-api-key": api_key}, {"pageSize": "1000"}
    return {"Authorization": f"Bearer {api_key}"}, {}


async def _fetch_models_payload(
    api_base: str, litellm_provider: str, api_key: str
) -> dict:
    """GET a provider's model-list endpoint and return the decoded JSON.

    Handles the OpenAI-compatible ``GET /models`` shape (OpenAI, DeepSeek,
    vLLM, LM Studio, …), Anthropic's ``/v1/models``, and Gemini's
    ``/v1beta/models``. Raises ``httpx`` errors when the request fails.
    """
    import httpx

    headers, params = _provider_request_headers_params(litellm_provider, api_key)
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.get(
            f"{api_base.rstrip('/')}/models", headers=headers, params=params or None
        )
        response.raise_for_status()
        return response.json()


def _prefixed_names(names: list[str], model_prefix: str | None) -> list[str]:
    """Ensure each id carries the prefix litellm expects (e.g. ``gemini/…``)."""
    prefix = model_prefix or ""
    return sorted(
        {name if name.startswith(prefix) else prefix + name for name in names if name}
    )


async def fetch_model_ids(
    *,
    litellm_provider: str,
    api_base: str,
    api_key: str,
    model_prefix: str | None = None,
) -> list[str]:
    """Ask a provider's HTTP API for the model ids it currently serves."""
    payload = await _fetch_models_payload(api_base, litellm_provider, api_key)

    if litellm_provider in {"gemini", "vertex_ai"}:
        names = [
            entry.get("name", "").removeprefix("models/")
            for entry in payload.get("models", [])
            if "generateContent" in entry.get("supportedGenerationMethods", [])
        ]
    else:
        names = [
            entry["id"]
            for entry in payload.get("data", [])
            if isinstance(entry, dict) and entry.get("id")
        ]

    return _prefixed_names(names, model_prefix)


def _gemini_image_names(entries: list[dict]) -> list[str]:
    """Prefer entries marked for image generation; else fall back to all."""
    has_filter = any(
        "imageGeneration" in entry.get("supportedGenerationMethods", [])
        for entry in entries
    )
    return [
        entry.get("name", "").removeprefix("models/")
        for entry in entries
        if not has_filter
        or "imageGeneration" in entry.get("supportedGenerationMethods", [])
    ]


def _openai_image_names(entries: list[dict]) -> list[str]:
    """Prefer dall-e/gpt-image ids when present; else fall back to all ids."""
    valid = [entry for entry in entries if isinstance(entry, dict) and entry.get("id")]
    has_filter = any(entry["id"].startswith(("dall-e", "gpt-image")) for entry in valid)
    return [
        entry["id"]
        for entry in valid
        if not has_filter or entry["id"].startswith(("dall-e", "gpt-image", "image"))
    ]


async def fetch_image_model_ids(
    *,
    litellm_provider: str,
    api_base: str,
    api_key: str,
    model_prefix: str | None = None,
) -> list[str]:
    """Ask a provider's HTTP API for image-generation model ids it serves.

    When a provider explicitly marks which models support image generation,
    only those are returned. Otherwise, all models are returned as a fallback.
    """
    if litellm_provider == "fal_ai":
        return await fetch_fal_image_model_ids(api_base=api_base, api_key=api_key)

    payload = await _fetch_models_payload(api_base, litellm_provider, api_key)
    if litellm_provider in {"gemini", "vertex_ai"}:
        names = _gemini_image_names(payload.get("models", []))
    else:
        names = _openai_image_names(payload.get("data", []))

    return _prefixed_names(names, model_prefix)


def _fal_endpoint_ids(models: list[object]) -> set[str]:
    """Pull valid endpoint_id strings out of one page of Fal's model list."""
    return {
        endpoint_id
        for entry in models
        if isinstance(entry, dict)
        and isinstance(
            (endpoint_id := cast(dict[str, object], entry).get("endpoint_id")), str
        )
        and endpoint_id
    }


async def _fetch_fal_models_page(
    client: httpx.AsyncClient, api_base: str, headers: dict[str, str], params: dict
) -> dict[str, object]:
    """GET one page of Fal's model search and return its decoded JSON."""
    response = await client.get(
        f"{api_base.rstrip('/')}/models", headers=headers, params=params
    )
    response.raise_for_status()
    return cast(dict[str, object], response.json())


async def fetch_fal_image_model_ids(*, api_base: str, api_key: str) -> list[str]:
    """List active text-to-image endpoint IDs through Fal's Platform API.

    Fal's inference base (``https://fal.run``) is intentionally separate from
    this discovery base (``https://api.fal.ai/v1``). The API key is optional
    for this endpoint, although supplying it provides a higher rate limit.
    """
    import httpx

    headers = {"Authorization": f"Key {api_key}"} if api_key else {}
    params: dict[str, str] = {
        "category": "text-to-image",
        "status": "active",
        "limit": "100",
    }
    endpoint_ids: set[str] = set()
    cursor: str | None = None

    async with httpx.AsyncClient(timeout=20.0) as client:
        while True:
            if cursor is None:
                params.pop("cursor", None)
            else:
                params["cursor"] = cursor
            payload = await _fetch_fal_models_page(client, api_base, headers, params)
            models = payload.get("models", [])
            if not isinstance(models, list):
                raise TypeError("Fal model search returned an invalid models list")
            endpoint_ids.update(_fal_endpoint_ids(models))

            next_cursor = payload.get("next_cursor")
            if not isinstance(next_cursor, str) or not next_cursor:
                break
            if next_cursor == cursor:
                raise ValueError("Fal model search returned a repeated cursor")
            cursor = next_cursor
    return sorted(endpoint_ids)


DEFAULT_IMAGE_MODELS: list[str] = [
    "gemini/gemini-3.1-flash-lite-image",
    "gemini/gemini-2.0-flash-exp-image",
    "gpt-image-1",
]

# Built-in image vendor templates, mirroring ``PROVIDERS``. Model lists are
# discovered live from litellm's catalog (see ``get_image_provider_models``);
# these are only the fallback when that lookup fails or turns up empty.
IMAGE_PROVIDERS: dict[str, dict] = {
    "OpenAI": {
        "models": ["gpt-image-1", "dall-e-3"],
        "env_key": "OPENAI_API_KEY",
        "litellm_provider": "openai",
        "model_prefix": None,
        "api_base": "https://api.openai.com/v1",
    },
    "Gemini": {
        "models": [
            "gemini/gemini-3.1-flash-lite-image",
            "gemini/gemini-2.5-flash-image",
            "gemini/imagen-3.0-generate-002",
        ],
        "env_key": "GEMINI_API_KEY",
        "litellm_provider": "gemini",
        "model_prefix": "gemini/",
        "api_base": "https://generativelanguage.googleapis.com/v1beta",
    },
    "Fal": {
        "models": ["fal_ai/fal-ai/flux/schnell"],
        "env_key": "FAL_AI_API_KEY",
        "litellm_provider": "fal_ai",
        "model_prefix": "fal_ai/",
        "api_base": "https://fal.run",
        "model_api_base": "https://api.fal.ai/v1",
    },
}

DEFAULT_IMAGE_PROVIDER = "Gemini"


@functools.cache
def _discover_image_models(
    litellm_provider: str, model_prefix: str | None
) -> tuple[str, ...]:
    """Pull the current image-generation model ids for a provider from litellm."""
    prefix = model_prefix or ""

    def is_image_model(name: str, info: dict) -> bool:
        # Drop litellm's size-/step-prefixed catalog variants
        # (e.g. "1024-x-1024/dall-e-2"). fal_ai's canonical model ids are
        # themselves slash-separated paths (e.g. "fal-ai/flux/schnell"), so
        # this "no nested slash" heuristic does not apply to it.
        return (
            info.get("mode") == "image_generation"
            and (model_prefix is None or name.startswith(model_prefix))
            and (litellm_provider == "fal_ai" or "/" not in name.removeprefix(prefix))
        )

    return _discover_models(litellm_provider, is_image_model)


def get_image_provider_models(provider: str) -> list[str]:
    """Return the selectable image model ids for a vendor.

    Curated defaults come first (they stay valid even if litellm's catalog
    lags), followed by any additional ids discovered in the catalog.
    """
    info = IMAGE_PROVIDERS[provider]
    discovered = _discover_image_models(info["litellm_provider"], info["model_prefix"])
    return list(dict.fromkeys([*info["models"], *discovered]))


def image_provider_for(model: str) -> str:
    """Return the :data:`IMAGE_PROVIDERS` key that owns an image model id.

    Matches by ``model_prefix`` first, then falls back to litellm's provider
    lookup, and finally to :data:`DEFAULT_IMAGE_PROVIDER` for unknown ids.
    """
    for name, info in IMAGE_PROVIDERS.items():
        prefix = info["model_prefix"]
        if prefix and model.startswith(prefix):
            return name
        if name == "Fal" and model.startswith("fal-ai/"):
            return name
    try:
        import litellm
    except ImportError:
        return DEFAULT_IMAGE_PROVIDER
    try:
        _, provider, _, _ = litellm.get_llm_provider(model)
    except litellm.exceptions.BadRequestError:
        return DEFAULT_IMAGE_PROVIDER
    for name, info in IMAGE_PROVIDERS.items():
        if info["litellm_provider"] == provider:
            return name
    return DEFAULT_IMAGE_PROVIDER


@dataclass
class DefaultsConfig:
    native_language: str = "Chinese(Simplified)"
    target_language: str = "English"
    # Superseded by the image route: pictures are made whenever an image model
    # is set up. A false here is read as that route turned off (see
    # ``_no_pictures_is_image_off``) and saved as true; the key stays for
    # older releases that read it.
    generate_image: bool = True


@dataclass
class ProviderProfile:
    """One independently-configured provider profile.

    Every profile — whether created from a curated vendor template or as a
    fully custom endpoint (``vendor == CUSTOM_VENDOR``) — carries its own
    model, base URL, and API key, so multiple accounts of the same vendor can
    coexist and are each used explicitly at generation time (no shared
    env-var indirection).
    """

    vendor: str = ""
    model: str = ""
    base_url: str = ""
    api_key: str = ""
    # Id of the ``model_presets`` preset this route follows: its model and
    # base URL are replaced with the preset's current ones on every load.
    # Empty once the user picks a model of their own.
    preset: str = ""


DEFAULT_TEXT_PROFILE_NAME = "OpenAI"
DEFAULT_IMAGE_PROFILE_NAME = "Gemini"


def _default_text_providers() -> dict[str, ProviderProfile]:
    info = PROVIDERS[DEFAULT_TEXT_PROFILE_NAME]
    return {
        DEFAULT_TEXT_PROFILE_NAME: ProviderProfile(
            vendor=DEFAULT_TEXT_PROFILE_NAME,
            model=info["models"][0],
            base_url=info["api_base"],
        )
    }


def _default_image_providers() -> dict[str, ProviderProfile]:
    info = IMAGE_PROVIDERS[DEFAULT_IMAGE_PROFILE_NAME]
    return {
        DEFAULT_IMAGE_PROFILE_NAME: ProviderProfile(
            vendor=DEFAULT_IMAGE_PROFILE_NAME,
            model=info["models"][0],
            base_url=info["api_base"],
        )
    }


def unique_name(base: str, taken: set[str]) -> str:
    """Return ``base``, or ``base`` with a disambiguating suffix if taken."""
    if base not in taken:
        return base
    n = 2
    while f"{base} ({n})" in taken:
        n += 1
    return f"{base} ({n})"


@dataclass
class Settings:
    text_providers: dict[str, ProviderProfile] = field(
        default_factory=_default_text_providers
    )
    active_text_provider: str = DEFAULT_TEXT_PROFILE_NAME
    image_providers: dict[str, ProviderProfile] = field(
        default_factory=_default_image_providers
    )
    active_image_provider: str = DEFAULT_IMAGE_PROFILE_NAME
    speech_providers: dict[str, ProviderProfile] = field(default_factory=dict)
    # Empty means no speech route; audio falls back to the Google Cloud TTS
    # key in ``api_keys`` until the speech providers are wired in.
    active_speech_provider: str = ""
    # The profile a switched-off image or speech route keeps, so switching
    # it back on restores it. Only read while the route's active name is "",
    # so older releases, which don't know these keys, just see the route off.
    disabled_image_provider: str = ""
    disabled_speech_provider: str = ""
    image_size: int = 512
    api_keys: dict[str, str] = field(default_factory=dict)
    defaults: DefaultsConfig = field(default_factory=DefaultsConfig)
    ui_language: str = "en"
    anki_backend: str = ""
    anki_collection_path: str = ""
    # Palettes (``themes/palettes.json``) the cards use in Anki's day and
    # night modes; see ``card_theme``.
    card_theme_light: str = field(default_factory=default_palette)
    card_theme_dark: str = field(default_factory=default_palette)
    # Top-level deck the cards go into (``decks``). A settings.json saved
    # before this key existed reads as ``LEGACY_ROOT``.
    deck_root: str = DEFAULT_ROOT


def _get_config_dir() -> Path:
    xdg_config = os.environ.get("XDG_CONFIG_HOME")
    if xdg_config:
        base = Path(xdg_config)
    else:
        base = Path.home() / ".config"
    return base / "ankinote"


def _get_config_path() -> Path:
    return _get_config_dir() / "settings.json"


# settings.json is shared by every installed version (an upgraded web app
# next to a cached CLI, a downgraded Docker tag), so it is read leniently:
# unknown keys are ignored here and kept by ``save_settings``, and a value of
# the wrong type falls back to its default for that field only.


def _typed[T: (str, int, bool)](data: dict, key: str, default: T) -> T:
    """``data[key]`` when it has ``default``'s exact type, else ``default``."""
    value = data.get(key)
    return cast(T, value) if type(value) is type(default) else default


def _str_dict(value: object) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {k: v for k, v in value.items() if isinstance(k, str) and isinstance(v, str)}


def _lenient[T: (DefaultsConfig, ProviderProfile)](cls: type[T], raw: object) -> T:
    """``cls`` from the known keys of ``raw`` that have the right type."""
    obj = cls()
    if isinstance(raw, dict):
        for f in fields(obj):
            setattr(obj, f.name, _typed(raw, f.name, getattr(obj, f.name)))
    return obj


def _parse_profiles(raw: object) -> dict[str, ProviderProfile]:
    if not isinstance(raw, dict):
        return {}
    return {
        name: _lenient(ProviderProfile, value)
        for name, value in raw.items()
        if isinstance(name, str) and isinstance(value, dict)
    }


def default_collection_path() -> str:
    """Suggested path for a first-time ``collection`` backend switch."""
    xdg_data = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg_data) if xdg_data else Path.home() / ".local" / "share"
    return str(base / "ankinote" / "collection.anki2")


def saved_anki_backend() -> str:
    """The Anki backend stored in ``settings.json``, or ``""`` if none was saved.

    Unlike :func:`load_settings`, this doesn't fall back to ``ANKI_BACKEND``,
    so it tells "the user chose AnkiConnect" apart from "nobody chose yet".
    """
    try:
        data = json.loads(_get_config_path().read_text(encoding="utf-8"))
    except OSError, ValueError:
        return ""
    backend = data.get("anki_backend") if isinstance(data, dict) else None
    return backend if isinstance(backend, str) else ""


def _settings_from_current_shape(data: dict) -> Settings:
    """Parse a settings.json already in the multi-profile shape.

    ``anki_backend``/``anki_collection_path`` fall back to the current
    process env only when the key is absent from the file (an
    already-multi-profile settings.json saved before this feature existed) —
    once the Settings page has saved either field once, its stored value is
    always non-empty and the env var is no longer consulted.
    """
    text_providers = _parse_profiles(data.get("text_providers"))
    image_providers = _parse_profiles(data.get("image_providers"))
    speech_providers = _parse_profiles(data.get("speech_providers"))
    api_keys = _str_dict(data.get("api_keys"))
    active_speech_provider = _typed(data, "active_speech_provider", "")
    if "speech_providers" not in data:
        speech_providers, active_speech_provider = _speech_from_google_key(api_keys)
    first_image = next(iter(image_providers), DEFAULT_IMAGE_PROFILE_NAME)
    settings = Settings(
        text_providers=text_providers or _default_text_providers(),
        active_text_provider=_typed(data, "active_text_provider", "")
        or next(iter(text_providers), DEFAULT_TEXT_PROFILE_NAME),
        image_providers=image_providers or _default_image_providers(),
        # "" is the image route turned off; only a file without the key
        # (0.x before routes could be off) falls back to the first profile.
        active_image_provider=_typed(data, "active_image_provider", first_image)
        if "active_image_provider" in data
        else first_image,
        speech_providers=speech_providers,
        active_speech_provider=active_speech_provider,
        disabled_image_provider=_typed(data, "disabled_image_provider", ""),
        disabled_speech_provider=_typed(data, "disabled_speech_provider", ""),
        image_size=_typed(data, "image_size", 512),
        api_keys=api_keys,
        defaults=_lenient(DefaultsConfig, data.get("defaults")),
        ui_language=_typed(data, "ui_language", "en"),
        anki_backend=_typed(data, "anki_backend", "") or envs.ANKI_BACKEND,
        anki_collection_path=_typed(data, "anki_collection_path", "")
        or envs.ANKI_COLLECTION_PATH,
        card_theme_light=_palette(data.get("card_theme_light")),
        card_theme_dark=_palette(data.get("card_theme_dark")),
        deck_root=_deck_root(data),
    )
    # Before routes remembered what they were switched off from, an off
    # route kept its profile anyway; one usable profile is clearly it.
    for route in ("image", "speech"):
        key = f"disabled_{route}_provider"
        if key not in data and not active_name(settings, route):
            usable = [
                name
                for name, p in route_profiles(settings, route).items()
                if p.api_key or p.vendor == CUSTOM_VENDOR
            ]
            if len(usable) == 1:
                setattr(settings, key, usable[0])
    return settings


def _deck_root(data: dict) -> str:
    """The saved top-level deck; a file from before the setting (or one
    with an unusable name) belongs to an install whose cards are in
    ``AINote``."""
    value = data.get("deck_root")
    try:
        return clean_root(value) if isinstance(value, str) else LEGACY_ROOT
    except InvalidDeckRoot:
        return LEGACY_ROOT


def _palette(value: object) -> str:
    """A saved card palette, or the default when it's unknown (or absent)."""
    return (
        value
        if isinstance(value, str) and value in palette_ids()
        else default_palette()
    )


# Literals from the pre-profile settings.json shape, kept only so an old
# config file can still be recognized and migrated on first load.
_LEGACY_CUSTOM_PROVIDER = "Custom (OpenAI-compatible)"
_LEGACY_CUSTOM_API_KEY_STORAGE_KEY = "CUSTOM_API_KEY"
# Keys of that shape; migrated on load, so a save drops them.
_LEGACY_KEYS = frozenset(
    {
        "provider",
        "text_model",
        "custom_base_url",
        "custom_providers",
        "image_provider",
        "image_model",
    }
)


def _settings_from_legacy_shape(data: dict) -> Settings:
    """Migrate a pre-profile settings.json into the multi-profile shape.

    The old shape had a single active ``provider``/``text_model`` (plus an
    optional flat ``custom_providers`` dict of named custom endpoints) and a
    single active ``image_provider``/``image_model`` — each becomes one
    ``ProviderProfile`` here.
    """
    old_api_keys = _str_dict(data.get("api_keys"))
    old_custom_providers = data.get("custom_providers")
    if not isinstance(old_custom_providers, dict):
        old_custom_providers = {}
    old_provider = _typed(data, "provider", "OpenAI")
    old_text_model = _typed(data, "text_model", "gpt-4o")

    text_providers: dict[str, ProviderProfile] = {}
    taken: set[str] = set()
    active_text_provider = ""

    if old_provider in PROVIDERS:
        info = PROVIDERS[old_provider]
        name = unique_name(old_provider, taken)
        taken.add(name)
        text_providers[name] = ProviderProfile(
            vendor=old_provider,
            model=old_text_model,
            base_url=info["api_base"],
            api_key=old_api_keys.get(info["env_key"], ""),
        )
        active_text_provider = name
    elif old_provider not in old_custom_providers:
        # The legacy single-custom-provider sentinel, or an unrecognized
        # provider string with no matching named profile.
        base_name = (
            "Custom"
            if old_provider in ("", _LEGACY_CUSTOM_PROVIDER)
            else str(old_provider)
        )
        name = unique_name(base_name, taken)
        taken.add(name)
        text_providers[name] = ProviderProfile(
            vendor=CUSTOM_VENDOR,
            model=old_text_model,
            base_url=_typed(data, "custom_base_url", ""),
            api_key=old_api_keys.get(_LEGACY_CUSTOM_API_KEY_STORAGE_KEY, ""),
        )
        active_text_provider = name
    # else: old_provider names an entry in old_custom_providers, handled below.

    for cname, cvalue in old_custom_providers.items():
        if not isinstance(cname, str) or not isinstance(cvalue, dict):
            continue
        name = unique_name(cname, taken)
        taken.add(name)
        text_providers[name] = ProviderProfile(
            vendor=CUSTOM_VENDOR,
            model=_typed(cvalue, "model", ""),
            base_url=_typed(cvalue, "base_url", ""),
            api_key=_typed(cvalue, "api_key", ""),
        )
        if cname == old_provider:
            active_text_provider = name

    old_image_model = _typed(data, "image_model", "gemini/gemini-3.1-flash-lite-image")
    old_image_provider = _typed(data, "image_provider", "") or image_provider_for(
        old_image_model
    )
    image_providers: dict[str, ProviderProfile] = {}
    active_image_provider = ""
    if old_image_provider in IMAGE_PROVIDERS:
        iinfo = IMAGE_PROVIDERS[old_image_provider]
        image_providers[old_image_provider] = ProviderProfile(
            vendor=old_image_provider,
            model=old_image_model,
            base_url=iinfo["api_base"],
            api_key=old_api_keys.get(iinfo["env_key"], ""),
        )
        active_image_provider = old_image_provider

    google_tts = {"GOOGLE_TTS_KEY": old_api_keys.get("GOOGLE_TTS_KEY", "")}
    speech_providers, active_speech_provider = _speech_from_google_key(google_tts)
    return Settings(
        text_providers=text_providers or _default_text_providers(),
        active_text_provider=active_text_provider
        or next(iter(text_providers), DEFAULT_TEXT_PROFILE_NAME),
        image_providers=image_providers or _default_image_providers(),
        active_image_provider=active_image_provider
        or next(iter(image_providers), DEFAULT_IMAGE_PROFILE_NAME),
        speech_providers=speech_providers,
        active_speech_provider=active_speech_provider,
        image_size=_typed(data, "image_size", 512),
        api_keys=google_tts,
        defaults=_lenient(DefaultsConfig, data.get("defaults")),
        ui_language=_typed(data, "ui_language", "en"),
        anki_backend=_typed(data, "anki_backend", "") or envs.ANKI_BACKEND,
        anki_collection_path=_typed(data, "anki_collection_path", "")
        or envs.ANKI_COLLECTION_PATH,
        deck_root=LEGACY_ROOT,
    )


def _speech_from_google_key(
    api_keys: dict,
) -> tuple[dict[str, ProviderProfile], str]:
    """Turn a 0.x Google Cloud TTS key into the speech route.

    The key also stays in ``api_keys`` so a 0.x install sharing this file
    keeps working.
    """
    key = api_keys.get("GOOGLE_TTS_KEY", "")
    if not key:
        return {}, ""
    name = "Google Cloud"
    profile = ProviderProfile(vendor=GOOGLE_TTS_VENDOR, model="Chirp3-HD", api_key=key)
    return {name: profile}, name


def route_profiles(settings: Settings, route: Route) -> dict[str, ProviderProfile]:
    """The profile dict that serves ``route``."""
    return {
        "text": settings.text_providers,
        "image": settings.image_providers,
        "speech": settings.speech_providers,
    }[route]


def active_name(settings: Settings, route: Route) -> str:
    """The name of the profile ``route`` uses; ``""`` when the route is off."""
    return {
        "text": settings.active_text_provider,
        "image": settings.active_image_provider,
        "speech": settings.active_speech_provider,
    }[route]


def active_profile(settings: Settings, route: Route) -> ProviderProfile | None:
    """The profile ``route`` uses, or ``None`` when the route is off."""
    return route_profiles(settings, route).get(active_name(settings, route))


def disabled_name(settings: Settings, route: Route) -> str:
    """The profile a switched-off route keeps; ``""`` while it's on or keeps none."""
    if route == "text" or active_name(settings, route):
        return ""
    if route == "image":
        return settings.disabled_image_provider
    return settings.disabled_speech_provider


def disabled_profile(settings: Settings, route: Route) -> ProviderProfile | None:
    """The profile a switched-off route goes back to when switched on."""
    name = disabled_name(settings, route)
    return route_profiles(settings, route).get(name) if name else None


def set_disabled_profile(settings: Settings, route: Route, name: str) -> None:
    """Remember ``name`` for a switched-off image or speech route."""
    if route == "image":
        settings.disabled_image_provider = name
    elif route == "speech":
        settings.disabled_speech_provider = name


def set_active_profile(settings: Settings, route: Route, name: str) -> None:
    """Point ``route`` at the profile ``name`` (empty turns the route off)."""
    if route == "text":
        settings.active_text_provider = name
    elif route == "image":
        settings.active_image_provider = name
    else:
        settings.active_speech_provider = name


def follow_presets(settings: Settings) -> Settings:
    """Move every preset-following route to its preset's current model."""
    for route in ROUTES:
        for profile in route_profiles(settings, route).values():
            preset = PRESETS.get(profile.preset)
            model = preset.models.get(route) if preset else None
            if preset is None or model is None:
                profile.preset = ""
                continue
            profile.model = model
            profile.base_url = preset.base_url_for(route)
    return settings


def load_settings() -> Settings:
    """Load settings from ~/.config/ankinote/settings.json.

    Transparently migrates a pre-profile settings.json (one active provider
    per kind, plus a flat ``custom_providers`` dict) into the current
    multi-profile shape. The file is rewritten in the new shape on next save.
    A file that isn't a JSON object is moved aside rather than lost.
    """
    path = _get_config_path()
    if not path.exists():
        return _env_settings()
    data = _read_object(path)
    if data is None:
        _set_aside(path)
        return _env_settings()
    if "text_providers" in data:
        settings = follow_presets(_settings_from_current_shape(data))
    else:
        settings = _settings_from_legacy_shape(data)
    return _no_pictures_is_image_off(settings)


def _no_pictures_is_image_off(settings: Settings) -> Settings:
    """Read the old "no pictures by default" as the image route turned off."""
    if not settings.defaults.generate_image:
        if settings.active_image_provider:
            settings.disabled_image_provider = settings.active_image_provider
        settings.active_image_provider = ""
        settings.defaults.generate_image = True
    return settings


def _env_settings() -> Settings:
    return Settings(
        anki_backend=envs.ANKI_BACKEND,
        anki_collection_path=envs.ANKI_COLLECTION_PATH,
    )


def _read_object(path: Path) -> dict | None:
    """The JSON object in ``path``, or ``None`` if it holds anything else."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _set_aside(path: Path) -> None:
    stamp = datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    target = path.with_name(f"{path.name}.broken-{stamp}")
    path.rename(target)
    logger.warning(f"{path} could not be read; moved it to {target}, using defaults")


def save_settings(settings: Settings) -> None:
    """Save settings to ~/.config/ankinote/settings.json.

    Keys this version doesn't know (written by a newer release) are kept, at
    the top level, in ``defaults`` and in each profile still present.
    """
    config_dir = _get_config_dir()
    config_dir.mkdir(parents=True, exist_ok=True)
    path = _get_config_path()
    on_disk = (_read_object(path) if path.exists() else None) or {}

    def profiles(key: str, current: dict[str, ProviderProfile]) -> dict:
        old = on_disk.get(key)
        old = old if isinstance(old, dict) else {}
        return {name: _over(old.get(name), asdict(p)) for name, p in current.items()}

    known = {
        "text_providers": profiles("text_providers", settings.text_providers),
        "active_text_provider": settings.active_text_provider,
        "image_providers": profiles("image_providers", settings.image_providers),
        "active_image_provider": settings.active_image_provider,
        "speech_providers": profiles("speech_providers", settings.speech_providers),
        "active_speech_provider": settings.active_speech_provider,
        "disabled_image_provider": settings.disabled_image_provider,
        "disabled_speech_provider": settings.disabled_speech_provider,
        "image_size": settings.image_size,
        "api_keys": settings.api_keys,
        "defaults": _over(on_disk.get("defaults"), asdict(settings.defaults)),
        "ui_language": settings.ui_language,
        "anki_backend": settings.anki_backend,
        "anki_collection_path": settings.anki_collection_path,
        "card_theme_light": settings.card_theme_light,
        "card_theme_dark": settings.card_theme_dark,
        "deck_root": settings.deck_root,
    }
    unknown = {k: v for k, v in on_disk.items() if k not in _LEGACY_KEYS}
    _write_private(path, json.dumps(_over(unknown, known), indent=2))


def _over(old: object, known: dict) -> dict:
    """``known`` written over ``old``, keeping the keys only ``old`` has."""
    return {**old, **known} if isinstance(old, dict) else known


def _write_private(path: Path, text: str) -> None:
    """Replace ``path`` with ``text`` in one step, readable only by the user.

    The file holds API keys. ``mkstemp`` creates it as 0600, and the rename
    means a crash mid-write never leaves a truncated settings.json.
    """
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            stream.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def apply_env(settings: Settings) -> None:
    """Push env-var-backed settings (TTS key, Anki backend) into the process.

    Provider-profile keys are now passed explicitly to each LiteLLM service
    call (see ``ProviderProfile``) rather than resolved via env-var
    indirection, so this only concerns settings that other modules still read
    off ``envs``: the Google Cloud TTS key and the Anki backend selection.

    ``envs`` is a singleton whose attributes are bound once at import time, so
    updating only ``os.environ`` would leave a value entered in the UI (or
    pulled in via config import) invisible to the modules that read ``envs``
    directly (:mod:`ankinote.services.tts`, :mod:`ankinote.services.anki_factory`).
    Keep both in sync.
    """
    key = settings.api_keys.get("GOOGLE_TTS_KEY", "")
    if key:
        os.environ["GOOGLE_TTS_KEY"] = key
        envs.GOOGLE_TTS_KEY = key
    if settings.anki_backend:
        os.environ["ANKI_BACKEND"] = settings.anki_backend
        envs.ANKI_BACKEND = settings.anki_backend
    if settings.anki_collection_path:
        os.environ["ANKI_COLLECTION_PATH"] = settings.anki_collection_path
        envs.ANKI_COLLECTION_PATH = settings.anki_collection_path
