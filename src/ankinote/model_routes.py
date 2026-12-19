"""Read and write the text / image / speech routes as the wizard sees them.

A route is served by one provider profile. The wizard and Settings → Models
describe each route as a draft (preset, model, base URL, key); this module
turns drafts into ordinary profiles and back. API keys never leave the
server: views carry only a hint of the saved key, and a draft without a key
reuses the saved one for the same provider.
"""

from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlparse

from litellm import model_cost

from ankinote.model_presets import (
    CUSTOM_PRESET,
    CUSTOM_VENDOR,
    PRESETS,
    ROUTES,
    Route,
    preset_for,
)
from ankinote.services.model_check import RouteTarget
from ankinote.settings import (
    ProviderProfile,
    Settings,
    active_name,
    active_profile,
    disabled_name,
    disabled_profile,
    route_profiles,
    set_active_profile,
    set_disabled_profile,
    unique_name,
)


class MissingKeyError(ValueError):
    """A draft has no key and there is no saved key for its provider."""

    def __init__(self, route: Route) -> None:
        self.route = route
        super().__init__(f"No API key for the {route} route")


class InvalidDraftError(ValueError):
    """A draft names an unknown preset, a route it can't serve, or no model."""

    def __init__(self, route: Route, reason: str) -> None:
        self.route = route
        super().__init__(f"{route}: {reason}")


@dataclass(frozen=True, slots=True)
class RouteDraft:
    """One route as the user set it up. ``api_key=None`` keeps the saved key.

    ``enabled=False`` saves the route switched off, kept for switching back on.
    """

    provider: str
    model: str
    base_url: str = ""
    api_key: str | None = None
    enabled: bool = True


@dataclass(frozen=True, slots=True)
class RouteView:
    """One saved route, safe to send to the browser."""

    profile: str
    provider: str
    model: str
    base_url: str
    key_hint: str
    follows_preset: bool
    # False: the route is switched off and this is what it keeps.
    enabled: bool = True
    # Text route only: whether the model can read a picture.
    vision: str = ""


def key_hint(key: str) -> str:
    """Enough of a key to recognise it, never enough to use it."""
    if not key:
        return ""
    return f"…{key[-4:]}" if len(key) >= 12 else "…"


def _profile_preset(profile: ProviderProfile) -> str:
    return profile.preset or preset_for(profile.vendor, profile.base_url).id


type Vision = Literal["yes", "no", "unknown"]

# DeepSeek, Bailian and Ark ids are saved without a provider prefix
# ("deepseek-flash", "qwen3.8-flash"), but litellm's catalog lists them as
# "deepseek/<id>", "dashscope/<id>" and "volcengine/<id>".
_CATALOG_PREFIX = {
    "deepseek": "deepseek/",
    "bailian": "dashscope/",
    "volcengine": "volcengine/",
}


def vision_support(profile: ProviderProfile) -> Vision:
    """Whether the profile's model can read a picture, per litellm's catalog.

    "no" only for a preset provider's model the catalog lists without vision.
    A model it doesn't list is "unknown", and so is anything on an endpoint
    of the user's own, which can serve any model under any id.
    """
    preset = _profile_preset(profile)
    entry = model_cost.get(_CATALOG_PREFIX.get(preset, "") + profile.model)
    if entry is None:
        return "unknown"
    if entry.get("supports_vision"):
        return "yes"
    return "unknown" if preset == CUSTOM_PRESET else "no"


def route_view(settings: Settings, route: Route) -> RouteView | None:
    """The route's profile, or the one it keeps while switched off."""
    profile, name, enabled = (
        active_profile(settings, route),
        active_name(settings, route),
        True,
    )
    if profile is None:
        profile, name, enabled = (
            disabled_profile(settings, route),
            disabled_name(settings, route),
            False,
        )
    if profile is None:
        return None
    return RouteView(
        profile=name,
        provider=_profile_preset(profile),
        model=profile.model,
        base_url=profile.base_url,
        key_hint=key_hint(profile.api_key),
        follows_preset=bool(profile.preset),
        enabled=enabled,
        vision=vision_support(profile) if route == "text" else "",
    )


def needs_setup(settings: Settings) -> bool:
    """True until the text route can reach a model: the wizard's trigger."""
    profile = active_profile(settings, "text")
    if profile is None or not profile.model:
        return True
    if profile.vendor == CUSTOM_VENDOR:
        return not profile.base_url
    return not profile.api_key


def _same_endpoint(profile: ProviderProfile, provider: str, base_url: str) -> bool:
    if _profile_preset(profile) != provider:
        return False
    if provider != CUSTOM_PRESET:
        return True
    return profile.base_url.rstrip("/") == base_url.rstrip("/")


def _saved_key(settings: Settings, provider: str, base_url: str) -> str | None:
    """A saved key for this provider, from any route's active or kept profile."""
    for route in ROUTES:
        for profile in (
            active_profile(settings, route),
            disabled_profile(settings, route),
        ):
            if (
                profile
                and profile.api_key
                and _same_endpoint(profile, provider, base_url)
            ):
                return profile.api_key
    return None


def draft_to_profile(
    settings: Settings, route: Route, draft: RouteDraft
) -> ProviderProfile:
    """Validate a draft and fill in what the preset and saved settings know."""
    preset = PRESETS.get(draft.provider)
    if preset is None:
        raise InvalidDraftError(route, f"unknown provider {draft.provider!r}")
    if preset.id != CUSTOM_PRESET and route not in preset.models:
        raise InvalidDraftError(route, f"{preset.label} has no {route} models")
    model = draft.model.strip()
    if not model:
        raise InvalidDraftError(route, "no model")
    # Providers list ids without LiteLLM's prefix; a bare "gemini-…" would
    # be sent to Vertex AI instead of AI Studio.
    if not model.startswith(preset.model_prefix):
        model = preset.model_prefix + model
    base_url = (draft.base_url.strip() if preset.id == CUSTOM_PRESET else "") or (
        preset.base_url_for(route)
    )
    if not base_url:
        raise InvalidDraftError(route, "no base URL")

    key = draft.api_key.strip() if draft.api_key is not None else None
    if not key:
        key = _saved_key(settings, preset.id, base_url)
    # A local OpenAI-compatible server may need no key at all.
    if key is None and preset.id != CUSTOM_PRESET:
        raise MissingKeyError(route)

    follows = preset.id != CUSTOM_PRESET and model == preset.models.get(route)
    return ProviderProfile(
        vendor=preset.vendor,
        model=model,
        base_url=base_url,
        api_key=key or "",
        preset=preset.id if follows else "",
    )


def route_targets(
    settings: Settings, drafts: dict[Route, RouteDraft | None]
) -> dict[Route, RouteTarget | None]:
    """Resolve drafts into what :func:`check_routes` needs.

    A switched-off route is validated like any other, then left unchecked.
    """
    targets: dict[Route, RouteTarget | None] = {}
    for route, draft in drafts.items():
        profile = None if draft is None else draft_to_profile(settings, route, draft)
        on = draft is not None and profile is not None and draft.enabled
        targets[route] = RouteTarget(draft.provider, profile) if on else None
    return targets


def _profile_name(profile: ProviderProfile, provider: str) -> str:
    if provider == CUSTOM_PRESET:
        return urlparse(profile.base_url).hostname or "Custom"
    return PRESETS[provider].label


def _is_unusable(profile: ProviderProfile) -> bool:
    """Built-in default profiles that were never given a key."""
    return profile.vendor != CUSTOM_VENDOR and not profile.api_key


def apply_drafts(
    settings: Settings, drafts: dict[Route, RouteDraft | None]
) -> Settings:
    """Save each route's draft as a profile and make it the active one.

    A profile with the same name and vendor is overwritten (pasting a new
    Gemini key replaces the old Gemini profile); otherwise the name gets a
    suffix. ``None`` turns a route off and forgets it; a draft with
    ``enabled=False`` turns it off and keeps it. Text can't be turned off.
    """
    text = drafts.get("text", RouteDraft("", ""))
    if text is None or not text.enabled:
        raise InvalidDraftError("text", "the text route can't be turned off")
    resolved = {
        route: (
            draft,
            None if draft is None else draft_to_profile(settings, route, draft),
        )
        for route, draft in drafts.items()
    }
    for route, (draft, profile) in resolved.items():
        profiles = route_profiles(settings, route)
        if draft is None or profile is None:
            set_active_profile(settings, route, "")
            set_disabled_profile(settings, route, "")
        else:
            name = _profile_name(profile, draft.provider)
            existing = profiles.get(name)
            if existing is not None and existing.vendor != profile.vendor:
                name = unique_name(name, set(profiles))
            profiles[name] = profile
            set_active_profile(settings, route, name if draft.enabled else "")
            set_disabled_profile(settings, route, "" if draft.enabled else name)
        kept = (active_profile(settings, route), disabled_profile(settings, route))
        for name in [n for n, p in profiles.items() if _is_unusable(p)]:
            if all(profiles[name] is not p for p in kept):
                del profiles[name]
    return settings
