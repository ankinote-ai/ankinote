"""How a text profile becomes a LiteLLM call: route, model id, thinking."""

from types import SimpleNamespace

import pytest
from pytest_mock import MockerFixture

from ankinote.model_presets import (
    ARK_BASE_URL,
    BAILIAN_BASE_URL,
    CUSTOM_VENDOR,
    VERCEL_BASE_URL,
)
from ankinote.services.ai import DISABLE_REASONING
from ankinote.services.provider_factory import (
    NO_KEY,
    STEM_THINKING,
    build_image_service,
    build_text_service,
    stem_reasoning_effort,
)
from ankinote.settings import ProviderProfile


def _deepseek(
    *,
    preset: str = "deepseek",
    model: str = "deepseek-flash",
    base: str = "https://api.deepseek.com",
) -> ProviderProfile:
    # Stored as an OpenAI-compatible profile, as every release has saved it.
    return ProviderProfile(
        vendor=CUSTOM_VENDOR, model=model, base_url=base, api_key="k", preset=preset
    )


async def _call(mocker: MockerFixture, profile: ProviderProfile, effort: str | None):
    completion = mocker.patch(
        "ankinote.services.ai.acompletion",
        return_value=SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))]
        ),
    )
    await build_text_service(profile).generate_text(
        model=profile.model,
        messages=[{"role": "user", "content": "hello"}],
        reasoning_effort=effort,
    )
    return completion.await_args.kwargs


@pytest.mark.asyncio
async def test_deepseek_preset_uses_litellms_own_deepseek_provider(
    mocker: MockerFixture,
):
    kwargs = await _call(mocker, _deepseek(), DISABLE_REASONING)

    # LiteLLM's DeepSeek provider knows its prices and cache fields; the
    # OpenAI route ("openai/deepseek-flash") does not.
    assert kwargs["model"] == "deepseek/deepseek-flash"
    assert kwargs["api_base"] == "https://api.deepseek.com"
    assert kwargs["extra_body"] == {"thinking": {"type": "disabled"}}


@pytest.mark.asyncio
async def test_a_saved_deepseek_profile_with_its_own_model_is_recognized(
    mocker: MockerFixture,
):
    # A model the user picked clears the preset marker; the base URL still
    # says DeepSeek.
    profile = _deepseek(
        preset="", model="deepseek-pro", base="https://api.deepseek.com/"
    )

    kwargs = await _call(mocker, profile, DISABLE_REASONING)

    assert kwargs["model"] == "deepseek/deepseek-pro"


@pytest.mark.asyncio
async def test_bailian_preset_uses_litellms_own_dashscope_provider(
    mocker: MockerFixture,
):
    profile = ProviderProfile(
        vendor=CUSTOM_VENDOR,
        model="qwen3.8-flash",
        base_url=BAILIAN_BASE_URL,
        api_key="sk-k",
        preset="bailian",
    )

    kwargs = await _call(mocker, profile, DISABLE_REASONING)

    assert kwargs["model"] == "dashscope/qwen3.8-flash"
    assert kwargs["api_base"] == BAILIAN_BASE_URL
    assert kwargs["reasoning_effort"] == DISABLE_REASONING


@pytest.mark.asyncio
async def test_a_saved_bailian_profile_with_its_own_model_is_recognized(
    mocker: MockerFixture,
):
    profile = ProviderProfile(
        vendor=CUSTOM_VENDOR,
        model="qwen3.7-flash",
        base_url=BAILIAN_BASE_URL + "/",
        api_key="sk-k",
    )

    kwargs = await _call(mocker, profile, DISABLE_REASONING)

    assert kwargs["model"] == "dashscope/qwen3.7-flash"


@pytest.mark.asyncio
async def test_another_openai_compatible_endpoint_keeps_the_openai_route(
    mocker: MockerFixture,
):
    profile = ProviderProfile(
        vendor=CUSTOM_VENDOR,
        model="Qwen/Qwen3-8B",
        base_url="http://localhost:8000/v1",
        api_key="k",
    )

    kwargs = await _call(mocker, profile, DISABLE_REASONING)

    assert kwargs["model"] == "openai/Qwen/Qwen3-8B"
    assert "reasoning_effort" not in kwargs


@pytest.mark.asyncio
async def test_a_keyless_custom_endpoint_gets_no_key_from_the_environment(
    mocker: MockerFixture,
):
    """Without a key LiteLLM sends ``OPENAI_API_KEY`` (it even loads ``.env``
    itself), which would hand the user's OpenAI key to another server."""
    profile = ProviderProfile(
        vendor=CUSTOM_VENDOR, model="m", base_url="http://localhost:8000/v1"
    )

    kwargs = await _call(mocker, profile, None)

    assert kwargs["api_key"] == NO_KEY


def test_stem_thinks_at_the_default_level_on_deepseek_but_not_on_a_custom_endpoint():
    custom = ProviderProfile(
        vendor=CUSTOM_VENDOR, model="m", base_url="http://localhost:8000/v1"
    )

    assert stem_reasoning_effort(None, _deepseek()) == STEM_THINKING
    assert stem_reasoning_effort(None, _deepseek(preset="")) == STEM_THINKING
    assert stem_reasoning_effort(None, custom) is None


@pytest.mark.asyncio
async def test_volcengine_preset_uses_litellms_own_volcengine_provider(
    mocker: MockerFixture,
):
    profile = ProviderProfile(
        vendor=CUSTOM_VENDOR,
        model="deepseek-v4-1-flash-261017",
        base_url=ARK_BASE_URL,
        api_key="ark-k",
        preset="volcengine",
    )

    kwargs = await _call(mocker, profile, DISABLE_REASONING)

    assert kwargs["model"] == "volcengine/deepseek-v4-1-flash-261017"
    assert kwargs["api_base"] == ARK_BASE_URL
    assert kwargs["extra_body"] == {"reasoning_effort": DISABLE_REASONING}


@pytest.mark.asyncio
async def test_a_saved_ark_profile_with_its_own_model_is_recognized(
    mocker: MockerFixture,
):
    profile = ProviderProfile(
        vendor=CUSTOM_VENDOR,
        model="doubao-seed-2-1-lite-260915",
        base_url=ARK_BASE_URL + "/",
        api_key="ark-k",
    )

    kwargs = await _call(mocker, profile, None)

    assert kwargs["model"] == "volcengine/doubao-seed-2-1-lite-260915"
    assert "extra_body" not in kwargs


def _commandcode(base: str = "https://api.commandcode.ai/provider/v1"):
    return ProviderProfile(
        vendor=CUSTOM_VENDOR,
        model="deepseek/deepseek-flash",
        base_url=base,
        api_key="k",
    )


@pytest.mark.asyncio
async def test_commandcode_gets_one_session_id_per_service(mocker: MockerFixture):
    # Its Provider API answers 400 session_id_required without one (2026-12-23).
    service = build_text_service(_commandcode())
    completion = mocker.patch(
        "ankinote.services.ai.acompletion",
        return_value=SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))]
        ),
    )
    for _ in range(2):
        await service.generate_text(
            model="m", messages=[{"role": "user", "content": "hi"}]
        )
    first, second = (c.kwargs["extra_headers"] for c in completion.await_args_list)
    assert first == second
    assert first["CommandCode-Session-Id"]

    other = await _call(mocker, _commandcode(), None)
    assert other["extra_headers"] != first


@pytest.mark.asyncio
async def test_other_providers_get_no_extra_headers(mocker: MockerFixture):
    kwargs = await _call(mocker, _deepseek(), None)

    assert "extra_headers" not in kwargs


def _vercel(model: str = "deepseek/deepseek-v4.1-flash", preset: str = "vercel"):
    return ProviderProfile(
        vendor=CUSTOM_VENDOR,
        model=model,
        base_url=VERCEL_BASE_URL,
        api_key="k",
        preset=preset,
    )


@pytest.mark.asyncio
async def test_vercel_turns_thinking_off_with_a_value_it_takes(mocker: MockerFixture):
    # Vercel answered "off" with 400 "Invalid option: expected one of
    # none|minimal|low|medium|high|xhigh|max" (2026-12-19).
    kwargs = await _call(mocker, _vercel(), DISABLE_REASONING)

    assert kwargs["model"] == "openai/deepseek/deepseek-v4.1-flash"
    assert kwargs["api_base"] == VERCEL_BASE_URL
    assert kwargs["extra_body"] == {"reasoning_effort": "none"}
    assert "extra_headers" not in kwargs


@pytest.mark.asyncio
async def test_a_profile_saved_with_vercels_address_is_recognized(
    mocker: MockerFixture,
):
    kwargs = await _call(mocker, _vercel(model="openai/gpt-6-luna", preset=""), "high")

    assert kwargs["model"] == "openai/openai/gpt-6-luna"
    assert kwargs["extra_body"] == {"reasoning_effort": "high"}


@pytest.mark.asyncio
async def test_commandcode_turns_deepseek_thinking_off_its_own_way(
    mocker: MockerFixture,
):
    kwargs = await _call(mocker, _commandcode(), DISABLE_REASONING)

    assert kwargs["model"] == "openai/deepseek/deepseek-flash"
    assert kwargs["extra_body"] == {"reasoning_effort": "off"}


def test_gateways_think_at_the_stem_default():
    assert stem_reasoning_effort(None, _vercel()) == STEM_THINKING
    assert stem_reasoning_effort(None, _commandcode()) == STEM_THINKING


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("model", "sent"),
    [
        ("bfl/flux-3-image-klein", "openai/bfl/flux-3-image-klein"),
        # A vendor named "openai" keeps its name in the id Vercel gets.
        ("openai/gpt-image-2", "openai/openai/gpt-image-2"),
    ],
)
async def test_vercel_draws_through_the_openai_route(
    mocker: MockerFixture, model: str, sent: str
):
    generate = mocker.patch(
        "ankinote.services.ai.aimage_generation",
        return_value=SimpleNamespace(data=[SimpleNamespace(b64_json="AA==")]),
    )
    mocker.patch("ankinote.services.ai.resize_to_max_edge", return_value=b"img")

    service = build_image_service(_vercel(model=model), image_size=512)

    assert await service.generate_image(prompt="p") == b"img"
    kwargs = generate.await_args.kwargs
    assert kwargs["model"] == sent
    assert kwargs["api_base"] == VERCEL_BASE_URL
