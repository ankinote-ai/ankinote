"""Sort the words marked in a text into the items to make cards for.

The Generate page's text input sends the sentences that hold marks; the main
model says what each mark should be learned as (``ankinote.reading``). The
page shows the list for the learner to check, then makes word and phrase
cards from it as usual (``/api/cards/{kind}`` with the sentence as context).

A photo of a page is read into text first (``/transcribe``), for the reader
and for picking sentences to make sentence cards from.
"""

import asyncio

from fastapi import APIRouter
from loguru import logger
from pydantic import BaseModel, Field

from ankinote import consts
from ankinote.model_routes import vision_support
from ankinote.reading.sorter import BadAnswer, Mark, MarkedSentence, sort_marks
from ankinote.reading.transcriber import transcribe
from ankinote.services.provider_factory import build_text_service
from ankinote.settings import active_profile, apply_env, load_settings
from ankinote.web.cards_api import (
    _CONTEXT_LIMIT,
    PictureIn,
    _decode_picture,
    _fail,
    _generation_error,
    _languages,
)

SORT_TIMEOUT_SECONDS = 90
TRANSCRIBE_TIMEOUT_SECONDS = 90
# One request's sentences and marks; a long article is picked a part at a time.
_SENTENCE_LIMIT = 40
_MARK_LIMIT = 60


class MarkIn(BaseModel):
    start: int = Field(ge=0, description="Where the word starts in its sentence.")
    end: int = Field(gt=0, description="Where it ends (exclusive).")


class SentenceIn(BaseModel):
    text: str = Field(min_length=1, max_length=_CONTEXT_LIMIT)
    marks: list[MarkIn] = Field(min_length=1, max_length=_MARK_LIMIT)


class SortIn(BaseModel):
    sentences: list[SentenceIn] = Field(min_length=1, max_length=_SENTENCE_LIMIT)


class TranscribeIn(BaseModel):
    picture: PictureIn


def _marked(body: SortIn) -> list[MarkedSentence]:
    """The request's sentences with each mark numbered from 1, in order.

    :raises HTTPException: 422 ``bad_marks`` for a mark outside its sentence,
        empty, or overlapping another; 422 ``too_many`` past ``_MARK_LIMIT``.
    """
    sentences, next_id = [], 1
    for sentence in body.sentences:
        marks, last_end = [], 0
        for mark in sorted(sentence.marks, key=lambda m: m.start):
            if mark.start < last_end or mark.end > len(sentence.text):
                raise _fail(422, "bad_marks")
            if not sentence.text[mark.start : mark.end].strip():
                raise _fail(422, "bad_marks")
            marks.append(Mark(next_id, mark.start, mark.end))
            next_id, last_end = next_id + 1, mark.end
        sentences.append(MarkedSentence(sentence.text, marks))
    if next_id - 1 > _MARK_LIMIT:
        raise _fail(422, "too_many", str(_MARK_LIMIT))
    return sentences


router = APIRouter(prefix="/api/reading")


@router.post("/sort")
async def sort(body: SortIn) -> dict:
    """What to learn from the marks: one item per card to make.

    Marks are numbered from 1 in the order sent (sentence by sentence, each
    sentence's marks by position); each item lists the ids it covers, and
    every mark is in exactly one item. ``sentence`` is the index of the
    item's sentence in the request. 409 ``reading_target`` when the saved
    target isn't one the sorter was checked for (``consts.READING_TARGETS``).
    """
    settings = load_settings()
    apply_env(settings)
    native, target = _languages("word", settings)
    if target not in consts.READING_TARGETS:
        raise _fail(409, "reading_target", target.value)
    sentences = _marked(body)
    text = active_profile(settings, "text")
    if text is None:
        raise _fail(409, "no_text_model")
    try:
        async with asyncio.timeout(SORT_TIMEOUT_SECONDS):
            items = await sort_marks(
                sentences,
                target=target,
                native=native,
                text_service=build_text_service(text),
                model=text.model,
            )
    except TimeoutError as exc:
        raise _fail(504, "timeout") from exc
    except BadAnswer as exc:
        logger.warning("Sorting marks failed: {}", exc)
        raise _fail(502, "bad_output", str(exc)[:300]) from exc
    except Exception as exc:
        logger.warning("Sorting marks failed: {}", exc)
        raise _generation_error(exc, text.model) from exc
    return {
        "items": [
            {
                "text": item.text,
                "kind": item.kind,
                "marks": item.marks,
                "sentence": item.sentence - 1,
                "gloss": item.gloss,
            }
            for item in items
        ]
    }


@router.post("/transcribe")
async def transcribe_photo(body: TranscribeIn) -> dict:
    """The saved target language's text in a photo of a page.

    ``status``: ``ok``; ``partial`` (``…`` where words couldn't be read);
    ``no_text`` or ``wrong_language``, with empty ``text``. 409
    ``no_text_model``; 409 ``no_vision`` when the catalog lists the main
    model without vision, or the model turns the picture down; 422
    ``bad_image``.
    """
    settings = load_settings()
    apply_env(settings)
    _, target = _languages("word", settings)
    text = active_profile(settings, "text")
    if text is None:
        raise _fail(409, "no_text_model")
    if vision_support(text) == "no":
        raise _fail(409, "no_vision", text.model)
    picture = _decode_picture(body.picture)
    try:
        async with asyncio.timeout(TRANSCRIBE_TIMEOUT_SECONDS):
            transcript = await transcribe(
                picture,
                body.picture.mime,
                target=target,
                text_service=build_text_service(text),
                model=text.model,
            )
    except TimeoutError as exc:
        raise _fail(504, "timeout") from exc
    except BadAnswer as exc:
        logger.warning("Reading a photo failed: {}", exc)
        raise _fail(502, "bad_output", str(exc)[:300]) from exc
    except Exception as exc:
        logger.warning("Reading a photo failed: {}", exc)
        raise _generation_error(exc, text.model, with_picture=True) from exc
    return {"status": transcript.status, "text": transcript.text}
