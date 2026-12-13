"""Volcengine Ark (火山方舟) images: Seedream through ``images/generations``.

Ark's endpoint looks like OpenAI's, but takes a size it understands
(``"1024x1024"``, at least 921,600 pixels) and adds a watermark unless told
not to; LiteLLM's OpenAI route would send neither.
"""

import asyncio
import base64
import binascii
from typing import Any

import httpx

from ankinote.services.ai import (
    IMAGE_GENERATION_TIMEOUT_SECONDS,
    GenerationTimeoutError,
)
from ankinote.utils.img import resize_to_max_edge

# The smallest square Seedream draws; cards are resized down from it.
IMAGE_SIZE = "1024x1024"
_ERROR_BODY_LIMIT = 300


class ArkError(RuntimeError):
    """Ark refused or failed a request; ``status_code`` as for LiteLLM's."""

    def __init__(self, response: httpx.Response) -> None:
        self.status_code = response.status_code
        body = " ".join(response.text.split())[:_ERROR_BODY_LIMIT]
        super().__init__(
            f"Volcengine Ark image generation failed "
            f"(HTTP {response.status_code}): {body}"
        )


def _image_bytes(payload: Any) -> bytes:
    try:
        data = payload["data"][0]["b64_json"]
        return base64.b64decode(data, validate=True)
    except (KeyError, IndexError, TypeError, binascii.Error) as exc:
        raise RuntimeError("Volcengine Ark image generation returned no image") from exc


class ArkImageService:
    """Seedream text-to-image, returned inline (a URL would last 24 h)."""

    def __init__(
        self, *, model: str, image_size: int, api_key: str, base_url: str
    ) -> None:
        self._model = model.removeprefix("volcengine/")
        self._url = f"{base_url.rstrip('/')}/images/generations"
        self._api_key = api_key
        self._image_size = image_size

    async def generate_image(self, *, prompt: str) -> bytes:
        """Generate an image and resize it for the card."""
        body = {
            "model": self._model,
            "prompt": prompt,
            "size": IMAGE_SIZE,
            "response_format": "b64_json",
            "watermark": False,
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
        except TimeoutError as exc:
            raise GenerationTimeoutError(
                "Image generation", IMAGE_GENERATION_TIMEOUT_SECONDS
            ) from exc
        if response.is_error:
            raise ArkError(response)
        return resize_to_max_edge(_image_bytes(response.json()), self._image_size)
