"""Read the text in a photo of a page, for sentence cards and the reader.

The learner photographs what they read; one call to the main model writes
out its target-language text, or says why it can't: no text in the photo,
or none in the target language. Words it can't make out are written ``…``
and the answer is ``partial``, never guessed.
"""

import base64
import json
import re
from typing import Any, Literal, cast

from loguru import logger
from pydantic import BaseModel, ValidationError, field_validator

from ankinote.collections.common import loads_model_json, read_prompt
from ankinote.consts import Language, target_language_line
from ankinote.reading.sorter import BadAnswer
from ankinote.services.ai import DISABLE_REASONING, TextGenerationService

_PACKAGE = "ankinote.reading"
PROMPT = "transcribe.md"

type Status = Literal["ok", "partial", "no_text", "wrong_language"]

# A fenced JSON block anywhere in the answer: some models explain first.
_FENCED = re.compile(r"```(?:json)?\s*\n(.*?)\n?```", re.DOTALL)


class Transcript(BaseModel):
    """What the photo holds: its text, and whether all of it could be read."""

    status: Status
    text: str = ""

    @field_validator("text", mode="before")
    @classmethod
    def _text(cls, value: object) -> object:
        if value is None:
            return ""
        return value.strip() if isinstance(value, str) else value


def _settled(transcript: Transcript) -> Transcript:
    """Text only with text to show: an empty reading is a photo without text."""
    if transcript.status in ("no_text", "wrong_language"):
        return Transcript(status=transcript.status)
    if not transcript.text.strip("… \n"):
        return Transcript(status="no_text")
    return transcript


def _json_part(content: str) -> str:
    """The JSON in an answer: a fenced block, else from the first ``{`` to the last ``}``."""
    stripped = content.strip()
    if fenced := _FENCED.search(stripped):
        return fenced.group(1)
    start, end = stripped.find("{"), stripped.rfind("}")
    return stripped[start : end + 1] if 0 <= start < end else stripped


def parse(content: str) -> Transcript:
    """The model's answer as a transcript.

    :raises BadAnswer: it isn't the JSON object the prompt asks for.
    """
    try:
        data = loads_model_json(_json_part(content))
    except json.JSONDecodeError as exc:
        raise BadAnswer(f"AI returned invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise BadAnswer(f"expected an object, got {type(data).__name__}")
    try:
        return _settled(Transcript.model_validate(cast(dict[str, Any], data)))
    except ValidationError as exc:
        raise BadAnswer(f"AI returned an unexpected answer: {exc}") from exc


async def transcribe(
    picture: bytes,
    mime: str,
    *,
    target: Language,
    text_service: TextGenerationService,
    model: str,
) -> Transcript:
    """The target-language text in ``picture``.

    :raises BadAnswer: the model's answer isn't a transcript.
    """
    data = base64.b64encode(picture).decode("ascii")
    content = await text_service.generate_text(
        model=model,
        messages=[
            {"role": "system", "content": read_prompt(_PACKAGE, PROMPT)},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": target_language_line(target)},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{data}"},
                    },
                ],
            },
        ],
        temperature=0,
        reasoning_effort=DISABLE_REASONING,
    )
    logger.debug(content)
    return parse(content)
