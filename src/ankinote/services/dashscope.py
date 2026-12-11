"""Bailian (Alibaba Cloud Model Studio) images through DashScope's own API.

The profile stores the OpenAI-compatible base that text uses
(``…/compatible-mode/v1``); images and speech go to ``/api/v1`` on the same
host. LiteLLM's DashScope image provider would do, but it nests any extra
parameter under ``parameters.extra_body``, where DashScope ignores it, so
``prompt_extend`` couldn't be turned off.
"""

import asyncio
from typing import Any
from urllib.parse import urlsplit

import httpx

from ankinote.services.ai import (
    IMAGE_GENERATION_TIMEOUT_SECONDS,
    GenerationTimeoutError,
)
from ankinote.utils.img import resize_to_max_edge

# A square picture at the smallest size the 1k price covers; cards are
# resized down from it.
IMAGE_SIZE = "1024*1024"
_ERROR_BODY_LIMIT = 300


def native_base(base_url: str) -> str:
    """DashScope's own API base on the host of an OpenAI-compatible base."""
    parts = urlsplit(base_url)
    return f"{parts.scheme}://{parts.netloc}/api/v1"


class DashScopeError(RuntimeError):
    """DashScope refused or failed a request; ``status_code`` as for LiteLLM's."""

    def __init__(self, response: httpx.Response) -> None:
        self.status_code = response.status_code
        body = " ".join(response.text.split())[:_ERROR_BODY_LIMIT]
        super().__init__(
            f"Bailian image generation failed (HTTP {response.status_code}): {body}"
        )


def _check(response: httpx.Response) -> dict[str, Any]:
    """The reply's JSON; an HTTP error, or a ``code`` and no output, raises."""
    if response.is_error:
        raise DashScopeError(response)
    payload = response.json()
    if not isinstance(payload, dict) or (
        payload.get("code") and "output" not in payload
    ):
        raise DashScopeError(response)
    return payload


def _image_url(payload: Any) -> str:
    try:
        url = payload["output"]["choices"][0]["message"]["content"][0]["image"]
    except KeyError, IndexError, TypeError:
        url = None
    if not isinstance(url, str) or not url:
        raise RuntimeError("Bailian image generation returned no image URL")
    return url


class DashScopeImageService:
    """Qwen-Image text-to-image through the synchronous multimodal endpoint."""

    def __init__(
        self, *, model: str, image_size: int, api_key: str, base_url: str
    ) -> None:
        self._model = model.removeprefix("dashscope/")
        self._url = (
            f"{native_base(base_url)}/services/aigc/multimodal-generation/generation"
        )
        self._api_key = api_key
        self._image_size = image_size

    async def generate_image(self, *, prompt: str) -> bytes:
        """Generate an image, download it (its URL lasts 24 h), and resize it."""
        body = {
            "model": self._model,
            "input": {"messages": [{"role": "user", "content": [{"text": prompt}]}]},
            # The prompt is written for the picture already; DashScope's own
            # rewrite could add things to draw, words among them.
            "parameters": {
                "size": IMAGE_SIZE,
                "n": 1,
                "prompt_extend": False,
                "watermark": False,
            },
        }
        try:
            async with asyncio.timeout(IMAGE_GENERATION_TIMEOUT_SECONDS):
                async with httpx.AsyncClient(
                    timeout=IMAGE_GENERATION_TIMEOUT_SECONDS
                ) as client:
                    response = await client.post(
                        self._url,
                        headers={"Authorization": f"Bearer {self._api_key}"},
                        json=body,
                    )
                    image = await client.get(_image_url(_check(response)))
                    image.raise_for_status()
        except TimeoutError as exc:
            raise GenerationTimeoutError(
                "Image generation", IMAGE_GENERATION_TIMEOUT_SECONDS
            ) from exc
        return resize_to_max_edge(image.content, self._image_size)
