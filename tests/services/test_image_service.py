"""Provider routing and Fal HTTP regression tests."""

import base64
import io
import json
from types import SimpleNamespace

import httpx
import pytest
from PIL import Image
from pytest_mock import MockerFixture

from ankinote.model_presets import ARK_BASE_URL, BAILIAN_BASE_URL
from ankinote.services.ai import (
    IMAGE_GENERATION_TIMEOUT_SECONDS,
    LiteLLMImageService,
    LiteLLMTextService,
)
from ankinote.services.ark import ArkError
from ankinote.services.dashscope import DashScopeError
from ankinote.services.provider_factory import (
    NO_KEY,
    build_image_service,
    build_text_service,
)
from ankinote.settings import CUSTOM_VENDOR, PROVIDERS, ProviderProfile


@pytest.mark.parametrize(
    "model",
    ["z-image/turbo", "fal-ai/z-image/turbo", "fal_ai/fal-ai/z-image/turbo"],
)
async def test_fal_profile_generates_and_resizes_image(
    model: str, mocker: MockerFixture
) -> None:
    buffer = io.BytesIO()
    Image.new("RGB", (1024, 1024)).save(buffer, format="PNG")
    requests: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "POST":
            assert str(request.url) == "https://fal.run/fal-ai/z-image/turbo"
            assert request.headers["Authorization"] == "Key test-key"
            # Fal bills a megapixel at least, so 1024² costs what 512² does
            # (2026-12-19); the picture is drawn there and shrunk to 512.
            assert json.loads(request.content) == {
                "prompt": "解释一下微分",
                "image_size": {"width": 1024, "height": 1024},
            }
            return httpx.Response(
                200, json={"images": [{"url": "https://fal.media/image.png"}]}
            )
        assert str(request.url) == "https://fal.media/image.png"
        assert "Authorization" not in request.headers
        return httpx.Response(200, content=buffer.getvalue())

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    client_factory = mocker.patch(
        "ankinote.services.fal.httpx.AsyncClient", return_value=client
    )
    litellm = mocker.patch("ankinote.services.ai.aimage_generation")
    service = build_image_service(
        ProviderProfile(
            vendor="Fal", model=model, base_url="https://fal.run", api_key="test-key"
        ),
        image_size=512,
    )
    result = await service.generate_image(prompt="解释一下微分")
    with Image.open(io.BytesIO(result)) as image:
        assert image.size == (512, 512)
    assert len(requests) == 2
    client_factory.assert_called_once_with(timeout=IMAGE_GENERATION_TIMEOUT_SECONDS)
    litellm.assert_not_called()


async def test_fal_model_override_and_empty_response(mocker: MockerFixture) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://example.test/fal-ai/z-image/turbo"
        return httpx.Response(200, json={"images": []})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    mocker.patch("ankinote.services.fal.httpx.AsyncClient", return_value=client)
    service = build_image_service(
        ProviderProfile(
            vendor="Fal",
            model="fal_ai/fal-ai/flux/schnell",
            base_url="https://example.test/",
            api_key="test-key",
        ),
        image_size=512,
        model="z-image/turbo",
    )
    with pytest.raises(RuntimeError, match="returned no images"):
        await service.generate_image(prompt="diagram")


def _bailian_image_service(image_size: int = 512):
    return build_image_service(
        ProviderProfile(
            vendor=CUSTOM_VENDOR,
            model="qwen-image-3.0",
            base_url=BAILIAN_BASE_URL,
            api_key="sk-key",
            preset="bailian",
        ),
        image_size=image_size,
    )


async def test_bailian_profile_generates_without_prompt_rewriting(
    mocker: MockerFixture,
) -> None:
    buffer = io.BytesIO()
    Image.new("RGB", (1024, 1024)).save(buffer, format="PNG")
    image_url = "https://dashscope-result.oss-cn-beijing.aliyuncs.com/i.png?Expires=1"
    requests: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        if request.method == "POST":
            reply = {
                "output": {
                    "choices": [{"message": {"content": [{"image": image_url}]}}]
                }
            }
            return httpx.Response(200, json=reply)
        return httpx.Response(200, content=buffer.getvalue())

    mocker.patch(
        "ankinote.services.dashscope.httpx.AsyncClient",
        return_value=httpx.AsyncClient(transport=httpx.MockTransport(handle)),
    )
    litellm = mocker.patch("ankinote.services.ai.aimage_generation")

    result = await _bailian_image_service().generate_image(prompt="a cat on a mat")

    with Image.open(io.BytesIO(result)) as image:
        assert image.size == (512, 512)
    post, download = requests
    assert str(post.url) == (
        "https://dashscope.aliyuncs.com/api/v1/services/aigc/"
        "multimodal-generation/generation"
    )
    assert post.headers["Authorization"] == "Bearer sk-key"
    body = json.loads(post.content)
    assert body["model"] == "qwen-image-3.0"
    assert body["input"]["messages"][0]["content"] == [{"text": "a cat on a mat"}]
    # DashScope's own rewrite could add words to the picture.
    assert body["parameters"]["prompt_extend"] is False
    assert body["parameters"]["watermark"] is False
    assert body["parameters"]["size"] == "1024*1024"
    assert str(download.url) == image_url
    litellm.assert_not_called()


@pytest.mark.parametrize(
    "reply",
    [
        httpx.Response(403, json={"code": "AllocationQuota.FreeTierOnly"}),
        httpx.Response(200, json={"code": "InvalidParameter", "message": "bad size"}),
    ],
)
async def test_bailian_image_errors_carry_the_status(
    mocker: MockerFixture, reply: httpx.Response
) -> None:
    mocker.patch(
        "ankinote.services.dashscope.httpx.AsyncClient",
        return_value=httpx.AsyncClient(transport=httpx.MockTransport(lambda _: reply)),
    )

    with pytest.raises(DashScopeError) as caught:
        await _bailian_image_service().generate_image(prompt="x")

    assert caught.value.status_code == reply.status_code


@pytest.mark.parametrize("vendor", ["Gemini", "OpenAI", CUSTOM_VENDOR])
def test_other_image_vendors_keep_litellm_routing(vendor: str) -> None:
    service = build_image_service(
        ProviderProfile(
            vendor=vendor, model="test-model", base_url="https://example.test/v1"
        ),
        image_size=512,
    )
    assert isinstance(service, LiteLLMImageService)
    assert service._force_openai_route == (vendor == CUSTOM_VENDOR)


async def test_a_keyless_custom_image_endpoint_gets_no_key_from_the_environment(
    mocker: MockerFixture,
) -> None:
    png = io.BytesIO()
    Image.new("RGB", (4, 4)).save(png, format="PNG")
    litellm = mocker.patch(
        "ankinote.services.ai.aimage_generation",
        return_value=SimpleNamespace(
            data=[SimpleNamespace(b64_json=base64.b64encode(png.getvalue()).decode())]
        ),
    )
    service = build_image_service(
        ProviderProfile(vendor=CUSTOM_VENDOR, model="m", base_url="http://x.test/v1"),
        image_size=512,
    )

    await service.generate_image(prompt="a cat")

    assert litellm.await_args.kwargs["api_key"] == NO_KEY


@pytest.mark.parametrize(
    "model, endpoint",
    [
        ("fal_ai/flux/schnell", "fal-ai/flux/schnell"),
        ("fal_ai/fal-ai/flux/schnell", "fal-ai/flux/schnell"),
        ("bria/text-to-image/3.2", "bria/text-to-image/3.2"),
    ],
)
async def test_fal_preserves_existing_endpoints_and_http_errors(
    model: str, endpoint: str, mocker: MockerFixture
) -> None:
    def handle(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == f"https://fal.run/{endpoint}"
        return httpx.Response(401, json={"detail": "Invalid credentials"})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handle))
    mocker.patch("ankinote.services.fal.httpx.AsyncClient", return_value=client)
    service = build_image_service(
        ProviderProfile(vendor="Fal", model=model, api_key="invalid"), image_size=512
    )
    with pytest.raises(httpx.HTTPStatusError) as exc:
        await service.generate_image(prompt="diagram")
    assert exc.value.response.status_code == 401


def test_build_text_service_passes_builtin_vendor_key_and_base_explicitly() -> None:
    """Every profile — not just custom ones — carries its own api_base/api_key
    explicitly now, so multiple accounts of the same vendor can coexist."""
    profile = ProviderProfile(
        vendor="OpenAI",
        model="gpt-4o",
        base_url=PROVIDERS["OpenAI"]["api_base"],
        api_key="sk-work",
    )
    service = build_text_service(profile)
    assert isinstance(service, LiteLLMTextService)
    assert service._api_base == PROVIDERS["OpenAI"]["api_base"]
    assert service._api_key == "sk-work"
    assert service._force_openai_route is False


def test_build_text_service_strips_v1_from_anthropic_base() -> None:
    """LiteLLM appends ``/v1/messages`` to an Anthropic ``api_base``, so the
    stored ``…/v1`` base (needed for listing models) produced ``/v1/v1/messages``."""
    profile = ProviderProfile(
        vendor="Anthropic",
        model="claude-haiku-5-5",
        base_url=PROVIDERS["Anthropic"]["api_base"],
        api_key="sk-ant",
    )
    service = build_text_service(profile)
    assert service._api_base == "https://api.anthropic.com"


def test_build_text_service_forces_openai_route_for_custom_vendor() -> None:
    profile = ProviderProfile(
        vendor=CUSTOM_VENDOR,
        base_url="https://example.test/v1",
        model="llama-3.1-70b",
        api_key="sk-abc",
    )
    service = build_text_service(profile)
    assert service._api_base == "https://example.test/v1"
    assert service._api_key == "sk-abc"
    assert service._force_openai_route is True


def test_build_text_service_falls_back_for_default_profile() -> None:
    service = build_text_service(ProviderProfile())
    assert service._api_base is None
    assert service._api_key is None
    assert service._force_openai_route is False


def _ark_image_service(image_size: int = 512):
    return build_image_service(
        ProviderProfile(
            vendor=CUSTOM_VENDOR,
            model="doubao-seedream-5-0-flash-260915",
            base_url=ARK_BASE_URL,
            api_key="ark-key",
            preset="volcengine",
        ),
        image_size=image_size,
    )


async def test_ark_profile_generates_inline_without_a_watermark(
    mocker: MockerFixture,
) -> None:
    buffer = io.BytesIO()
    Image.new("RGB", (1024, 1024)).save(buffer, format="JPEG")
    requests: list[httpx.Request] = []

    def handle(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        b64 = base64.b64encode(buffer.getvalue()).decode()
        return httpx.Response(200, json={"data": [{"b64_json": b64}]})

    mocker.patch(
        "ankinote.services.ark.httpx.AsyncClient",
        return_value=httpx.AsyncClient(transport=httpx.MockTransport(handle)),
    )
    litellm = mocker.patch("ankinote.services.ai.aimage_generation")

    result = await _ark_image_service().generate_image(prompt="a cat on a mat")

    with Image.open(io.BytesIO(result)) as image:
        assert image.size == (512, 512)
    (post,) = requests
    assert (
        str(post.url) == "https://ark.cn-beijing.volces.com/api/v3/images/generations"
    )
    assert post.headers["Authorization"] == "Bearer ark-key"
    body = json.loads(post.content)
    assert body["model"] == "doubao-seedream-5-0-flash-260915"
    assert body["prompt"] == "a cat on a mat"
    # Seedream draws at least 921,600 pixels; it watermarks unless told not to.
    assert body["size"] == "1024x1024"
    assert body["watermark"] is False
    assert body["response_format"] == "b64_json"
    litellm.assert_not_called()


@pytest.mark.parametrize(
    ("reply", "error"),
    [
        (
            httpx.Response(401, json={"error": {"code": "AuthenticationError"}}),
            ArkError,
        ),
        (httpx.Response(200, json={"data": []}), RuntimeError),
    ],
)
async def test_ark_image_errors(
    mocker: MockerFixture, reply: httpx.Response, error: type[Exception]
) -> None:
    mocker.patch(
        "ankinote.services.ark.httpx.AsyncClient",
        return_value=httpx.AsyncClient(transport=httpx.MockTransport(lambda _: reply)),
    )

    with pytest.raises(error) as caught:
        await _ark_image_service().generate_image(prompt="x")

    if error is ArkError:
        assert caught.value.status_code == 401
