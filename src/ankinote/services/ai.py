"""Shared AI configuration and provider-backed generation services."""

import asyncio
import base64
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Literal, Protocol, cast, get_args

import httpx
import litellm
from litellm import BadRequestError, ModelResponse, acompletion, aimage_generation
from loguru import logger

from ankinote.utils.img import resize_to_max_edge

# LiteLLM prints hints to stdout ("Provider List: …", "Give Feedback / Get
# Help"), e.g. once per Bailian card: with reasoning_effort "none" it looks the
# model up without its "dashscope/" prefix. Errors still reach us as raised.
litellm.suppress_debug_info = True

TextMessageContent = str | list[dict[str, object]]
TextMessage = dict[str, TextMessageContent]
TEXT_GENERATION_TIMEOUT_SECONDS = 60
# A call that may think first (any ``reasoning_effort`` but "none"): high
# thinking on a multi-step STEM problem can take well over a minute.
THINKING_TEXT_TIMEOUT_SECONDS = 180
IMAGE_GENERATION_TIMEOUT_SECONDS = 180


class GenerationTimeoutError(RuntimeError):
    """A generation request exceeded its operation-specific timeout."""

    def __init__(self, operation: str, timeout_seconds: int) -> None:
        self.operation = operation
        self.timeout_seconds = timeout_seconds
        super().__init__(f"{operation} timed out after {timeout_seconds} seconds")


# Sentinel ``reasoning_effort`` value that turns a model's extended "thinking"
# pass off.  Language card types produce short, tightly-specified JSON where
# that pass adds little but costs tokens and latency (and thinking models
# ignore or reject ``temperature`` while it is on).  LiteLLM maps it per model:
# OpenAI gets ``reasoning_effort="none"``, Gemini 3 its lowest thinking level
# (it cannot switch thinking off), DeepSeek ``thinking: disabled``.  Claude
# Haiku gets an explicit ``thinking: disabled`` from us: with no ``thinking``
# block (LiteLLM's mapping) Haiku 5.5 thinks by default.
# https://api-docs.deepseek.com/guides/thinking_mode
DISABLE_REASONING = "none"

# Gemini 3 and later: Google advises keeping the default temperature (1.0), as
# lower values can make the model loop or degrade, so none is sent.
# https://ai.google.dev/gemini-api/docs/gemini-3
_GEMINI_DEFAULT_TEMPERATURE = re.compile(r"gemini-([3-9]|\d{2,})")
# Claude Haiku takes ``thinking: disabled``; Opus 5.5 and Sonnet 5.5 reject it,
# so other Claude models keep LiteLLM's mapping (only Haiku is tested).
_CLAUDE_HAIKU = re.compile(r"(^|/)claude-haiku-")
# Claude caches only prompt parts marked with ``cache_control``; other
# providers cache long prompts without a marker.  Every card of a kind shares
# its system prompt, so marking it lets later cards read it from the cache.
_CLAUDE = re.compile(r"(^|/)claude-")
_CACHE_SYSTEM_PROMPT = [{"location": "message", "role": "system"}]

# Values accepted by callers that expose a "thinking" choice (the ``--thinking``
# CLI option and the STEM generation page).  ``off`` disables the model's
# extended-thinking pass, ``default`` uses the provider default, and the named
# levels are forwarded as ``reasoning_effort``.
Thinking = Literal["off", "low", "medium", "high", "default"]
THINKING_CHOICES: tuple[str, ...] = get_args(Thinking)


def resolve_thinking(choice: Thinking | None, *, unset: str | None) -> str | None:
    """Map a "thinking" choice to a ``reasoning_effort`` value.

    :param choice: ``"off"`` disables extended thinking, ``"default"`` asks
        for the provider default, and a level passes straight through;
        ``None`` (no choice made) gives *unset*.
    :param unset: the caller's built-in default.
    :returns: the ``reasoning_effort`` to send, or ``None`` to send none.
    """
    if choice is None:
        return unset
    if choice == "off":
        return DISABLE_REASONING
    if choice == "default":
        return None
    return choice


@dataclass(frozen=True, slots=True)
class AIServiceConfig:
    """Centralized default AI configuration."""

    text_model: str = "gpt-5.6-luna"
    image_model: str = "gpt-image-1.5"
    image_size: int = 512
    image_quality: str = "low"


@dataclass(frozen=True, slots=True)
class AIServiceConfigOverrides:
    """Optional AI configuration overrides from the CLI layer."""

    text_model: str | None = None
    image_model: str | None = None
    image_size: int | None = None

    def resolve(self, defaults: AIServiceConfig) -> AIServiceConfig:
        """Merge overrides onto the provided defaults."""
        config = defaults
        if self.text_model is not None:
            config = replace(config, text_model=self.text_model)
        if self.image_model is not None:
            config = replace(config, image_model=self.image_model)
        if self.image_size is not None:
            config = replace(config, image_size=self.image_size)
        return config


DEFAULT_AI_SERVICE_CONFIG = AIServiceConfig()


class TextGenerationService(Protocol):
    """Text generation service abstraction."""

    async def generate_text(
        self,
        *,
        model: str,
        messages: Sequence[TextMessage],
        temperature: float | None = None,
        reasoning_effort: str | None = None,
    ) -> str:
        """Generate a text response from chat messages.

        ``temperature`` and ``reasoning_effort`` are forwarded to the provider
        when set; use :data:`DISABLE_REASONING` to turn extended thinking off.
        """
        ...


class ImageGenerationService(Protocol):
    """Image generation service abstraction."""

    async def generate_image(self, *, prompt: str) -> bytes:
        """Generate image bytes from a prompt."""
        ...


class LiteLLMTextService:
    """LiteLLM-backed text generation service."""

    def __init__(
        self,
        *,
        api_base: str | None = None,
        api_key: str | None = None,
        force_openai_route: bool = False,
        model_prefix: str = "",
        headers: Mapping[str, str] | None = None,
        effort_in_body: bool = False,
        off_effort: str = DISABLE_REASONING,
        prefix_every_id: bool = False,
    ) -> None:
        """:param model_prefix: LiteLLM provider prefix put on model ids that
        lack it, e.g. ``"deepseek/"`` for ids saved as ``deepseek-flash``.
        :param headers: extra HTTP headers sent with every request.
        :param effort_in_body: send ``reasoning_effort`` in the body as is,
            for a provider LiteLLM would drop it for (Ark, gateways).
        :param off_effort: the provider's ``reasoning_effort`` for "off".
        :param prefix_every_id: put ``model_prefix`` on ids that already start
            with it too: a gateway's ``openai/gpt-…`` names a vendor."""
        self._headers = dict(headers or {})
        self._api_base = api_base
        self._api_key = api_key
        self._force_openai_route = force_openai_route
        self._model_prefix = model_prefix
        self._effort_in_body = effort_in_body
        self._off_effort = off_effort
        self._prefix_every_id = prefix_every_id

    def _resolve_model(self, model: str) -> str:
        """Tell LiteLLM which provider owns models on a custom endpoint.

        LiteLLM infers a provider from an unqualified model id.  For model
        names such as ``Qwen/...`` that inference can select Hugging Face even
        when ``api_base`` points at an OpenAI-compatible server.  The
        ``openai/`` prefix makes the intended routing explicit.  An existing
        ``openai/`` prefix is left unchanged.

        Only forced when the caller flags the endpoint as genuinely custom
        (``force_openai_route``) — a known vendor's model id (e.g.
        ``gemini/...``, or an Anthropic id with no prefix at all) already
        routes correctly and must not be rewritten just because ``api_base``
        happens to be set too.
        """
        if self._model_prefix and (
            self._prefix_every_id or not model.startswith(self._model_prefix)
        ):
            return f"{self._model_prefix}{model}"
        if (
            self._force_openai_route
            and self._api_base is not None
            and not model.startswith("openai/")
        ):
            return f"openai/{model}"
        return model

    def _thinking_kwargs(
        self, model: str, reasoning_effort: str | None
    ) -> dict[str, object]:
        """The completion arguments that set the model's thinking."""
        lowered = model.lower()
        if self._effort_in_body:
            # A level the provider doesn't take for the model (Ark's DeepSeek
            # has no "medium") is asked again without it, at the default.
            if reasoning_effort is None:
                return {}
            if reasoning_effort == DISABLE_REASONING:
                reasoning_effort = self._off_effort
            return {"extra_body": {"reasoning_effort": reasoning_effort}}
        if reasoning_effort != DISABLE_REASONING:
            return (
                {}
                if reasoning_effort is None
                else {"reasoning_effort": reasoning_effort}
            )
        if "deepseek" in lowered:
            # DeepSeek honours the OpenAI-format ``thinking`` field, not
            # ``reasoning_effort`` (OpenAI rejects that field instead).
            off: dict[str, object] = {"thinking": {"type": "disabled"}}
            if self._force_openai_route:
                # Routers in front of DeepSeek disagree (2026-11-30):
                # opencode.ai honours only ``thinking``, commandcode only
                # ``reasoning_effort: "off"``; each ignores the other's field.
                # A router that rejects "off" is asked again without it.
                off["reasoning_effort"] = "off"
            return {"extra_body": off}
        if self._force_openai_route:
            # A custom endpoint keeps its default, since a local server may
            # reject an unknown ``reasoning_effort`` value.
            return {}
        if _CLAUDE_HAIKU.search(lowered):
            # Haiku 5.5 thinks (adaptive, medium) when the request has no
            # ``thinking`` block, which is what LiteLLM sends for "none".
            return {"thinking": {"type": "disabled"}}
        # A known vendor: LiteLLM maps "none" per model, e.g. OpenAI's
        # ``reasoning_effort="none"`` or Gemini 3's lowest thinking level.
        return {"reasoning_effort": DISABLE_REASONING}

    async def generate_text(
        self,
        *,
        model: str,
        messages: Sequence[TextMessage],
        temperature: float | None = None,
        reasoning_effort: str | None = None,
    ) -> str:
        """Generate text content using LiteLLM chat completion."""
        timeout = (
            TEXT_GENERATION_TIMEOUT_SECONDS
            if reasoning_effort == DISABLE_REASONING
            else THINKING_TEXT_TIMEOUT_SECONDS
        )
        completion_kwargs: dict[str, object] = {
            "model": self._resolve_model(model),
            "messages": list(messages),
            "stream": False,
            "drop_params": True,
            "timeout": timeout,
            "num_retries": 0,
        }
        if temperature is not None and not _GEMINI_DEFAULT_TEMPERATURE.search(
            model.lower()
        ):
            completion_kwargs["temperature"] = temperature
        completion_kwargs |= self._thinking_kwargs(model, reasoning_effort)
        if not self._force_openai_route and _CLAUDE.search(model.lower()):
            completion_kwargs["cache_control_injection_points"] = _CACHE_SYSTEM_PROMPT
        if self._api_base is not None:
            completion_kwargs["api_base"] = self._api_base
        if self._api_key is not None:
            completion_kwargs["api_key"] = self._api_key
        if self._headers:
            completion_kwargs["extra_headers"] = self._headers

        try:
            async with asyncio.timeout(timeout):
                response = await _complete_without_rejected_effort(completion_kwargs)
        except TimeoutError as exc:
            raise GenerationTimeoutError("Card content generation", timeout) from exc
        _log_usage(model, response)
        content = response.choices[0].message.content  # pyright: ignore[reportAttributeAccessIssue]
        if not isinstance(content, str):
            raise RuntimeError("AI returned non-string content")  # noqa: TRY004
        return content


async def _complete_without_rejected_effort(
    completion_kwargs: dict[str, object],
) -> ModelResponse:
    """``acompletion``, asked once more without a ``reasoning_effort`` the
    provider rejected.

    Only the ``reasoning_effort`` we add to ``extra_body`` for a router (see
    ``_thinking_kwargs``) is dropped; any other bad request is raised as is.
    """
    try:
        # ``stream=False``: a full response, never a stream wrapper.
        return cast(ModelResponse, await acompletion(**completion_kwargs))  # type: ignore[arg-type]
    except BadRequestError as exc:
        extra = completion_kwargs.get("extra_body")
        if not (
            isinstance(extra, dict)
            and "reasoning_effort" in extra
            # The message rarely names the field; the error body's ``param`` does.
            and "reasoning_effort" in f"{exc} {getattr(exc, 'body', '')}"
        ):
            raise
        logger.info("Provider rejected reasoning_effort; asking again without it")
        extra = {k: v for k, v in extra.items() if k != "reasoning_effort"}
        return cast(
            ModelResponse,
            await acompletion(**(completion_kwargs | {"extra_body": extra})),  # type: ignore[arg-type]
        )


def _log_usage(model: str, response: object) -> None:
    """Log a text call's token counts, including prompt tokens served from cache.

    ``cached`` is what the provider's prompt cache served (LiteLLM maps
    Gemini's and DeepSeek's counts to ``prompt_tokens_details`` too); it shows
    whether the shared system prompt of a batch is billed at the cached rate.
    """
    usage = getattr(response, "usage", None)
    if usage is None:
        return
    details = getattr(usage, "prompt_tokens_details", None)
    cached = getattr(details, "cached_tokens", None) or 0
    logger.debug(
        "Text usage: model={} prompt={} cached={} completion={}",
        model,
        getattr(usage, "prompt_tokens", None),
        cached,
        getattr(usage, "completion_tokens", None),
    )


class LiteLLMImageService:
    """LiteLLM-backed image generation service.

    Works with any provider LiteLLM routes through its OpenAI-compatible
    ``image_generation`` surface (Gemini, OpenAI, xAI, Vertex, Bedrock, …);
    the provider is selected by ``model``.
    """

    def __init__(
        self,
        *,
        model: str,
        image_size: int,
        image_quality: str | None = None,
        api_key: str | None = None,
        api_base: str | None = None,
        force_openai_route: bool = False,
    ) -> None:
        self._model = model
        self._image_size = image_size
        self._image_quality = image_quality
        self._api_key = api_key
        self._api_base = api_base
        self._force_openai_route = force_openai_route

    def _resolve_model(self, model: str) -> str:
        """Tell LiteLLM which provider owns models on a custom endpoint.

        See :meth:`LiteLLMTextService._resolve_model` — same reasoning,
        forced only for endpoints the caller flags as genuinely custom.
        """
        if (
            self._force_openai_route
            and self._api_base is not None
            and not model.startswith("openai/")
        ):
            return f"openai/{model}"
        return model

    async def generate_image(self, *, prompt: str) -> bytes:
        """Generate resized image bytes from a prompt."""
        image_kwargs: dict[str, object] = {
            "model": self._resolve_model(self._model),
            "prompt": prompt,
            "timeout": IMAGE_GENERATION_TIMEOUT_SECONDS,
            "num_retries": 0,
        }
        if self._api_base is not None:
            image_kwargs["api_base"] = self._api_base
        if self._api_key is not None:
            image_kwargs["api_key"] = self._api_key
        if self._image_quality is not None:
            image_kwargs["quality"] = self._image_quality
        try:
            async with asyncio.timeout(IMAGE_GENERATION_TIMEOUT_SECONDS):
                response = await aimage_generation(**image_kwargs)  # type: ignore[arg-type]
        except TimeoutError as exc:
            raise GenerationTimeoutError(
                "Image generation", IMAGE_GENERATION_TIMEOUT_SECONDS
            ) from exc
        data = cast(object, response.data[0])  # pyright: ignore[reportOptionalSubscript]
        b64 = getattr(data, "b64_json", None)
        if isinstance(b64, str):
            raw = base64.b64decode(b64)
        else:
            url = getattr(data, "url", None)
            if not isinstance(url, str):
                raise RuntimeError(  # noqa: TRY004
                    "Image generation returned neither a base64 payload nor a URL"
                )
            raw = await self._fetch_image_url(url)
        return resize_to_max_edge(raw, self._image_size)

    async def _fetch_image_url(self, url: str) -> bytes:
        """Download image bytes from a provider-hosted URL.

        Some providers (fal.ai, ``dall-e-3`` in its default mode) return a
        hosted URL instead of inline base64 data.
        """
        async with httpx.AsyncClient(
            timeout=IMAGE_GENERATION_TIMEOUT_SECONDS
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            return response.content


__all__ = [
    "DEFAULT_AI_SERVICE_CONFIG",
    "DISABLE_REASONING",
    "IMAGE_GENERATION_TIMEOUT_SECONDS",
    "TEXT_GENERATION_TIMEOUT_SECONDS",
    "THINKING_CHOICES",
    "THINKING_TEXT_TIMEOUT_SECONDS",
    "AIServiceConfig",
    "AIServiceConfigOverrides",
    "GenerationTimeoutError",
    "ImageGenerationService",
    "LiteLLMImageService",
    "LiteLLMTextService",
    "TextGenerationService",
    "TextMessage",
    "TextMessageContent",
    "resolve_thinking",
]
