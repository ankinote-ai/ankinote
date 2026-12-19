"""Generate a card, preview it, then save it to Anki.

Generating doesn't touch Anki: the result is kept as a draft (note fields
plus media, in memory and on disk: ``drafts``) that the preview renders and
``save`` writes. A draft outlives a failed save, a reload of the page and a
restart, so a blocked AnkiWeb sync, a closed Anki Desktop or a new container
never costs a regeneration. The page lists the unsaved ones to make its rows
again, and discards the ones it drops.

Words, phrases, sentences and STEM cards share this flow; words have
pictures, STEM cards diagrams, the rest audio. A draft's fields can be edited
before saving (``EDIT_FORM`` per kind says which); an edited example sentence
gets new audio, nothing else is remade. A STEM draft can also be previewed
with unapplied edits (live editing) and rewritten by the model from an
instruction, or have just its broken formulas fixed. Edits and rewrites can
be undone.
"""

import asyncio
import base64
import binascii
import json
import uuid
from collections.abc import Awaitable, Callable, Sequence
from pathlib import PurePosixPath
from typing import Any, Literal, Protocol, cast

from fastapi import APIRouter, HTTPException, Response
from litellm.exceptions import BadRequestError
from loguru import logger
from pydantic import BaseModel, Field, ValidationError

from ankinote.card_render import media_path, render_card
from ankinote.card_theme import CardTheme, preview_css
from ankinote.collections.common import (
    AudioUnavailable,
    ChosenSense,
    input_issues,
    strip_phonetic_annotations,
)
from ankinote.collections.editing import EditError, Form, describe, revise
from ankinote.collections.phrase import models as phrase_models
from ankinote.collections.phrase import templates as phrase_templates
from ankinote.collections.phrase.collection import PhraseCollection
from ankinote.collections.sentence import models as sentence_models
from ankinote.collections.sentence import templates as sentence_templates
from ankinote.collections.sentence.collection import SentenceCollection
from ankinote.collections.stem import templates as stem_templates
from ankinote.collections.stem.collection import StemCollection
from ankinote.collections.stem.generator import LatexProblem, PictureUnusable
from ankinote.collections.stem.models import EDIT_FORMS as STEM_FORMS
from ankinote.collections.stem.models import CardType
from ankinote.collections.word import models as word_models
from ankinote.collections.word import templates as word_templates
from ankinote.collections.word.collection import WordCollection
from ankinote.consts import Language, is_monolingual, language_pair_error
from ankinote.decks import deck_for
from ankinote.model_routes import vision_support
from ankinote.senses.lister import BadAnswer as BadSenses
from ankinote.senses.lister import list_senses
from ankinote.services import model_check
from ankinote.services.ai import (
    ImageGenerationService,
    LiteLLMTextService,
    TextGenerationService,
    TextMessage,
    Thinking,
)
from ankinote.services.anki import AnkiCollectionClient
from ankinote.services.anki_factory import create_anki_client, get_shared_runtime
from ankinote.services.provider_factory import (
    build_image_service,
    build_text_service,
    configured_speech_service,
    stem_reasoning_effort,
)
from ankinote.services.tts import SpeechService
from ankinote.settings import Settings, active_profile, apply_env, load_settings
from ankinote.web import anki_api
from ankinote.web.drafts import Draft, store

# A first card with an image takes 20–60 s; past this something is stuck.
GENERATE_TIMEOUT_SECONDS = 180
# STEM thinks first (classify, then write), and may draw a diagram.
STEM_TIMEOUT_SECONDS = 300
_MEDIA_TYPES = {
    ".mp3": "audio/mpeg",
    ".png": "image/png",
    ".jpg": "image/jpeg",
}
# Words, phrases and sentences; a STEM question or problem may be longer.
_TEXT_LIMIT = 300
_STEM_TEXT_LIMIT = 4000
# The sentence a word or phrase was met in (a line on the Generate page).
_CONTEXT_LIMIT = 1000
# The senses a word or phrase card is made for, chosen from a list: a word
# takes up to three parts of speech with three senses each.
_SENSE_LIMIT = 12
_GLOSS_LIMIT = 200
# Listing senses is one short answer.
SENSES_TIMEOUT_SECONDS = 60
# A STEM question may come with one picture, base64 in the request. The page
# shrinks it first; this is the most the server takes, once decoded.
_PICTURE_LIMIT = 5 * 1024 * 1024
_PICTURE_TYPES = Literal["image/png", "image/jpeg", "image/webp"]

Kind = Literal["word", "phrase", "sentence", "stem"]
# The kinds whose card can follow the sentence the item was met in, and
# whose misspelled input the model corrects unless told it's as typed.
_CONTEXT_KINDS = ("word", "phrase")


class CardCollection(Protocol):
    """What the word, phrase, sentence and STEM collections have in common."""

    deck_name: str

    @property
    def notetype_name(self) -> str: ...

    def card_templates(self) -> list[dict[str, str]]: ...

    async def generate_cards(self, text: str, /) -> Sequence[Any]: ...

    async def revise_card(self, card: Any, model: Any, /) -> Any: ...

    def note_fields(self, card: Any, /) -> dict[str, str]: ...

    def media_files(self, card: Any, /) -> dict[str, bytes]: ...

    async def save_card(self, card: Any, /) -> int: ...

    async def ensure_in_anki(self) -> None: ...


class ContextCollection(Protocol):
    """Words and phrases: a card can follow the sentence the item was met in
    or the senses the learner chose, and keep a spelling the model would
    correct."""

    async def generate_cards(
        self,
        text: str,
        /,
        *,
        context: str | None = None,
        as_typed: bool = False,
        senses: Sequence[ChosenSense] | None = None,
    ) -> Sequence[Any]: ...


_STYLES: dict[Kind, Callable[..., str]] = {
    "word": word_templates.load_card_style,
    "phrase": phrase_templates.load_card_style,
    "sentence": sentence_templates.load_card_style,
    "stem": stem_templates.load_card_style,
}

# Where the preview loads the card fonts from (``card_theme_api``).
FONT_URL = "/api/card-theme/fonts"


def card_css(kind: Kind, theme: CardTheme | None = None) -> str:
    """A note type's CSS for the preview frame: ``theme``, or the saved one."""
    return preview_css(_STYLES[kind](theme), FONT_URL)


_FORMS: dict[Kind, Form] = {
    "word": word_models.EDIT_FORM,
    "phrase": phrase_models.EDIT_FORM,
    "sentence": sentence_models.EDIT_FORM,
}


# A card explained in the target language itself (e.g. English → English).
_MONOLINGUAL_FORMS: dict[type, Form] = {
    word_models.MonolingualWordModel: word_models.MONOLINGUAL_EDIT_FORM,
    phrase_models.MonolingualPhraseModel: phrase_models.MONOLINGUAL_EDIT_FORM,
}


def _form(kind: Kind, card: Any) -> Form:
    if kind == "stem":
        return STEM_FORMS[card.model.card_type]
    return _MONOLINGUAL_FORMS.get(type(card.model)) or _FORMS[kind]


def _build(
    kind: Kind,
    client: AnkiCollectionClient | None,
    *,
    native: Language,
    target: Language,
    text_model: str = "",
    text_service: TextGenerationService | None = None,
    image_service: ImageGenerationService | None = None,
    tts: SpeechService | None = None,
    card_type: CardType | None = None,
    reasoning_effort: str | None = None,
) -> CardCollection:
    """The collection for ``kind``; without services it can only save.

    A STEM collection for a draft has the draft's type; ``None`` (generating
    only) lets the model choose it. ``reasoning_effort`` is for STEM only:
    language cards always run with thinking off here.
    """
    text_service = text_service or LiteLLMTextService()
    deck = deck_for(load_settings().deck_root, kind)
    if kind == "stem":
        return StemCollection(
            client,
            card_type=card_type,
            deck_name=deck,
            text_model=text_model,
            text_service=text_service,
            image_service=image_service,
            reasoning_effort=reasoning_effort,
            target_language=target,
        )
    if kind == "word":
        return WordCollection(
            client,
            native_language=native,
            target_language=target,
            deck_name=deck,
            text_model=text_model,
            text_service=text_service,
            image_service=image_service,
            tts_service=tts,
        )
    cls = PhraseCollection if kind == "phrase" else SentenceCollection
    return cls(
        client,
        native_language=native,
        target_language=target,
        deck_name=deck,
        text_model=text_model,
        text_service=text_service,
        tts_service=tts,
    )


def _headline(kind: Kind, card: Any) -> tuple[str, str]:
    """What the note is about, and which variant (a word's part of speech)."""
    model = card.model
    if kind == "word":
        return model.lemma, model.part_of_speech
    if kind == "stem":
        return model.front, str(model.card_type)
    text = model.phrase if kind == "phrase" else model.target_sentence
    return strip_phonetic_annotations(text), ""


class PictureIn(BaseModel):
    data: str = Field(min_length=1, max_length=8_000_000, description="Base64.")
    mime: _PICTURE_TYPES


class SenseIn(BaseModel):
    gloss: str = Field(min_length=1, max_length=_GLOSS_LIMIT)
    part_of_speech: str | None = Field(
        default=None,
        max_length=40,
        description="A word's, as listed; omit to let the model decide.",
    )


class GenerateIn(BaseModel):
    text: str = Field(
        default="",
        max_length=_STEM_TEXT_LIMIT,
        description=(
            f"Up to {_TEXT_LIMIT} characters except for STEM. "
            "STEM may leave it empty when there is a picture."
        ),
    )
    reference_image: PictureIn | None = Field(
        default=None,
        description="STEM only: a picture of the question for the model to read.",
    )
    image: bool = Field(
        default=True,
        description=(
            "Words and STEM: pictures whenever an image model is set up. "
            "False leaves them out."
        ),
    )
    audio: bool = Field(
        default=True,
        description="Audio whenever a speech model is set up. False leaves it out.",
    )
    card_type: CardType | None = Field(
        default=None, description="STEM only. Omit to let the model choose."
    )
    thinking: Thinking | None = Field(
        default=None,
        description=(
            "STEM only (422 thinking_not_supported otherwise): how hard the "
            "model thinks, also for rewrites and fixes of the card. Omit for "
            "medium (a custom endpoint: its own default)."
        ),
    )
    context: str | None = Field(
        default=None,
        max_length=4 * _CONTEXT_LIMIT,
        description=(
            "Words and phrases: the sentence the item was met in; the card "
            f"covers the sense used there. Up to {_CONTEXT_LIMIT} characters."
        ),
    )
    as_typed: bool = Field(
        default=False,
        description=(
            "Words and phrases: the spelling is meant; the model doesn't make "
            "the card for a correction of it."
        ),
    )
    senses: list[SenseIn] | None = Field(
        default=None,
        max_length=_SENSE_LIMIT,
        description=(
            "Words and phrases, without context: the senses the learner chose "
            "(`/senses` lists them). A word gets one note per part of speech "
            "among them, each with exactly its senses. Omit or empty for the "
            "model's own."
        ),
    )
    replaces: str | None = Field(
        default=None,
        max_length=64,
        description=(
            "STEM only: the draft this makes again. Once that draft was saved, "
            "saving this one updates its note, and the card keeps its type."
        ),
    )


def _fail(status: int, code: str, detail: str = "") -> HTTPException:
    return HTTPException(status_code=status, detail={"code": code, "detail": detail})


def _generation_error(
    exc: Exception, model: str, *, with_picture: bool = False
) -> HTTPException:
    if isinstance(exc, ValidationError) or isinstance(
        exc.__cause__, json.JSONDecodeError
    ):
        return _fail(502, "bad_output", str(exc)[:300])
    check = model_check.classify(exc, model)
    code = check.code or "error"
    # A plain rejection of a request that carried a picture: most likely the
    # model can't read one (a model the catalog doesn't know isn't ruled out).
    if with_picture and code == "error" and type(exc) is BadRequestError:
        code = "no_vision"
    return _fail(502, code, check.detail)


def _request_input(kind: Kind, body: GenerateIn) -> tuple[str, bytes | None]:
    """The text and the decoded picture of a request, or the reason to refuse."""
    source = body.text.strip()
    if kind != "stem" and len(source) > _TEXT_LIMIT:
        raise _fail(422, "too_long", str(_TEXT_LIMIT))
    _check_word_options(kind, body)
    if body.reference_image is not None and kind != "stem":
        raise _fail(422, "image_not_supported")
    if body.thinking is not None and kind != "stem":
        raise _fail(422, "thinking_not_supported")
    if body.replaces is not None and kind != "stem":
        raise _fail(422, "replaces_not_supported")
    picture = (
        None if body.reference_image is None else _decode_picture(body.reference_image)
    )
    if not source and picture is None:
        raise _fail(422, "empty")
    return source, picture


def _check_word_options(kind: Kind, body: GenerateIn) -> None:
    """Refuse what only a word or phrase can ask for, asked of another kind."""
    context = _context(body)
    if context is not None and kind not in _CONTEXT_KINDS:
        raise _fail(422, "context_not_supported")
    if body.as_typed and kind not in _CONTEXT_KINDS:
        raise _fail(422, "as_typed_not_supported")
    if body.senses and kind not in _CONTEXT_KINDS:
        raise _fail(422, "senses_not_supported")
    if body.senses and context is not None:
        raise _fail(422, "senses_with_context")
    if context is not None and len(context) > _CONTEXT_LIMIT:
        raise _fail(422, "context_too_long", str(_CONTEXT_LIMIT))


def _context(body: GenerateIn) -> str | None:
    """The request's context sentence; blank is none."""
    return (body.context or "").strip() or None


def _senses(body: GenerateIn) -> list[ChosenSense] | None:
    """The request's chosen senses; none is the model's own."""
    chosen = [
        ChosenSense(s.gloss.strip(), (s.part_of_speech or "").strip() or None)
        for s in body.senses or []
        if s.gloss.strip()
    ]
    return chosen or None


def _mime(body: GenerateIn) -> str:
    return body.reference_image.mime if body.reference_image else "image/png"


def _decode_picture(picture: PictureIn) -> bytes:
    try:
        data = base64.b64decode(picture.data, validate=True)
    except binascii.Error as exc:
        raise _fail(422, "bad_image", "not base64") from exc
    if not data:
        raise _fail(422, "bad_image", "empty")
    if len(data) > _PICTURE_LIMIT:
        raise _fail(422, "image_too_big", str(_PICTURE_LIMIT))
    return data


def _media_prefix(draft_id: str) -> str:
    return f"/api/cards/drafts/{draft_id}/media"


def _render(
    draft: Draft, collection: CardCollection, card: Any, fields: dict[str, str]
) -> list[dict[str, str]]:
    """Every card of ``card``'s note, both sides, as Anki would show them."""
    prefix = _media_prefix(draft.id)

    def url(name: str) -> str:
        return f"{media_path(prefix, name)}?v={draft.revision}"

    if isinstance(collection, StemCollection):
        # The STEM back shows the note's tags.
        fields = {**fields, "Tags": " ".join(collection.note_tags(card))}
    cards = []
    for template in collection.card_templates():
        front = render_card(template["Front"], fields, media_url=url)
        back = render_card(
            template["Back"], fields, front_side=front, answer=True, media_url=url
        )
        cards.append({"name": template["Name"], "front": front, "back": back})
    return cards


def _draft_out(draft: Draft, collection: CardCollection) -> dict:
    cards = _render(draft, collection, draft.card, draft.fields)
    headword, variant = _headline(draft.kind, draft.card)
    return {
        "id": draft.id,
        "kind": draft.kind,
        "headword": headword,
        "variant": variant,
        "note_type": collection.notetype_name,
        "deck": collection.deck_name,
        "gaps": [
            {"kind": g.kind, "reason": g.reason, "detail": g.detail}
            for g in draft.card.media.gaps
        ],
        "css": card_css(draft.kind),
        "cards": cards,
        "form": describe(draft.card.model, _form(draft.kind, draft.card)),
        "note_id": draft.note_id,
        "can_undo": bool(draft.history),
    }


async def _cards_for(
    collection: CardCollection,
    kind: Kind,
    body: GenerateIn,
    source: str,
    picture: bytes | None,
) -> Sequence[Any]:
    """The cards ``collection`` makes of the request: its text, and what goes with it."""
    if isinstance(collection, StemCollection):
        return await collection.generate_cards(source, picture, _mime(body))
    if kind in _CONTEXT_KINDS:
        maker = cast(ContextCollection, collection)
        return await maker.generate_cards(
            source,
            context=_context(body),
            as_typed=body.as_typed,
            senses=_senses(body),
        )
    return await collection.generate_cards(source)


router = APIRouter(prefix="/api/cards")


@router.post("/{kind}")
async def generate(kind: Kind, body: GenerateIn) -> dict:
    """Generate the notes for ``text`` (a word: one per part of speech), unsaved.

    ``issues`` lists the problems the model saw in the input; on a knowledge
    card only ``word_card`` / ``phrase_card``, from Auto mode.
    422 ``picture_unusable`` when the model turns down a STEM picture, the
    detail its reason: ``unreadable``, ``no_question`` or ``several``.
    409 ``monolingual_sentence`` for a sentence with a monolingual pair
    (e.g. English → English): sentence cards translate.
    """
    settings = load_settings()
    apply_env(settings)
    native, target = _languages(kind, settings)
    source, picture = _request_input(kind, body)
    replaced = _saved_draft(body.replaces)
    # Made again, a saved card keeps its type: another would be another note.
    card_type = body.card_type or (_card_type(replaced) if replaced else None)
    text = active_profile(settings, "text")
    if text is None:
        raise _fail(409, "no_text_model")
    if picture is not None and vision_support(text) == "no":
        raise _fail(409, "no_vision", text.model)
    # Media follows Settings → Models: a route that is off is off on purpose.
    image = (
        active_profile(settings, "image")
        if kind in ("word", "stem") and body.image
        else None
    )
    want_image = image is not None
    tts = (
        configured_speech_service(settings, target)
        if body.audio and kind != "stem"
        else None
    )
    collection = _build(
        kind,
        None,
        native=native,
        target=target,
        text_model=text.model,
        text_service=build_text_service(text),
        image_service=build_image_service(image, image_size=settings.image_size)
        if image
        else None,
        tts=tts,
        card_type=card_type if kind == "stem" else None,
        reasoning_effort=stem_reasoning_effort(body.thinking, text)
        if kind == "stem"
        else None,
    )
    try:
        async with asyncio.timeout(_timeout(kind)):
            cards = await _cards_for(collection, kind, body, source, picture)
    except TimeoutError as exc:
        raise _fail(504, "timeout") from exc
    except PictureUnusable as exc:
        raise _fail(422, "picture_unusable", exc.reason) from exc
    except Exception as exc:
        logger.warning("{} generation failed: {}", kind.capitalize(), exc)
        raise _generation_error(
            exc, text.model, with_picture=picture is not None
        ) from exc
    if not cards:
        raise _fail(502, "bad_output", "no notes")

    # Problems with the input line (several sentences, a likely typo…): the
    # page offers to split or correct the line; the notes are made as asked.
    issues = [issue.model_dump() for issue in input_issues(source, cards)]
    group = uuid.uuid4().hex
    notes = []
    for position, card in enumerate(cards):
        # Turned off on purpose: nothing to report.
        off = {"audio"} if tts is None else set()
        if not want_image:
            off.add("image")
        card.media.gaps[:] = [g for g in card.media.gaps if g.kind not in off]
        draft = Draft(
            id=uuid.uuid4().hex,
            kind=kind,
            native=native,
            target=target,
            card=card,
            fields=collection.note_fields(card),
            files=collection.media_files(card),
            source=source,
            image=want_image,
            picture=picture,
            picture_mime=body.reference_image.mime
            if body.reference_image
            else "image/png",
            thinking=body.thinking,
            context=_context(body),
            as_typed=body.as_typed,
            senses=[
                {"gloss": c.gloss, "part_of_speech": c.part_of_speech}
                for c in _senses(body) or []
            ],
            card_type=body.card_type,
            issues=issues,
            group=group,
            position=position,
            # Made again from a saved draft: saving updates the same note.
            saved=replaced.saved if replaced else None,
        )
        store().put(draft)
        notes.append(_draft_out(draft, _for_draft(draft)))
    return {"notes": notes, "issues": issues}


class SensesIn(BaseModel):
    text: str = Field(min_length=1, max_length=_TEXT_LIMIT)
    as_typed: bool = Field(
        default=False, description="The spelling is meant; don't correct it."
    )


@router.post("/{kind}/senses")
async def senses(kind: Kind, body: SensesIn) -> dict:
    """The senses of a word or phrase, for the learner to choose before making it.

    ``senses`` are in order, a word's grouped by part of speech; ``pick``
    marks the ones a card made without a choice would cover. Empty when the
    input isn't one word or phrase: make the card as usual, which reports
    the problem. 422 ``senses_not_supported`` for a sentence or STEM.
    """
    if kind not in _CONTEXT_KINDS:
        raise _fail(422, "senses_not_supported")
    settings = load_settings()
    apply_env(settings)
    native, target = _languages(kind, settings)
    source = body.text.strip()
    if not source:
        raise _fail(422, "empty")
    text = active_profile(settings, "text")
    if text is None:
        raise _fail(409, "no_text_model")
    try:
        async with asyncio.timeout(SENSES_TIMEOUT_SECONDS):
            listed = await list_senses(
                source,
                kind,
                target=target,
                native=native,
                text_service=build_text_service(text),
                model=text.model,
                as_typed=body.as_typed,
            )
    except TimeoutError as exc:
        raise _fail(504, "timeout") from exc
    except BadSenses as exc:
        logger.warning("Listing senses failed: {}", exc)
        raise _fail(502, "bad_output", str(exc)[:300]) from exc
    except Exception as exc:
        logger.warning("Listing senses failed: {}", exc)
        raise _generation_error(exc, text.model) from exc
    return {
        "lemma": listed.lemma,
        "senses": [
            {"gloss": s.gloss, "part_of_speech": s.part_of_speech, "pick": s.pick}
            for s in listed.senses
        ],
    }


class _FixedAnswer:
    """A text model that always gives the same answer: sample notes."""

    def __init__(self, answer: str) -> None:
        self._answer = answer

    async def generate_text(
        self,
        *,
        model: str,
        messages: Sequence[TextMessage],
        temperature: float | None = None,
        reasoning_effort: str | None = None,
    ) -> str:
        return self._answer


async def sample_note(
    kind: Kind, source: str, answer: Any, card_type: CardType | None = None
) -> dict:
    """A note made from a fixed model ``answer``, shaped like a draft but not kept.

    It goes through the same parsing and field formatting as a generated note,
    with no audio or pictures, and never touches Anki.
    """
    collection = _build(
        kind,
        None,
        native=Language.CHINESE_S,
        target=Language.ENGLISH,
        text_service=_FixedAnswer(json.dumps(answer)),
        card_type=card_type,
    )
    card = (await collection.generate_cards(source))[0]
    draft = Draft(
        id=f"sample-{kind}-{card_type or ''}".rstrip("-"),
        kind=kind,
        native=Language.CHINESE_S,
        target=Language.ENGLISH,
        card=card,
        fields=collection.note_fields(card),
        files={},
    )
    return _draft_out(draft, collection)


def _languages(kind: Kind, settings: Settings) -> tuple[Language, Language]:
    """The saved native and target languages, if ``kind`` can use them.

    STEM cards use neither, so they work with any saved pair.

    :raises HTTPException: 409 ``language_pair`` for a pair that is no longer
        offered (saved before it was taken out); 409 ``monolingual_sentence``.
    """
    native = Language(settings.defaults.native_language)
    target = Language(settings.defaults.target_language)
    if kind != "stem" and language_pair_error(native, target):
        raise _fail(409, "language_pair")
    if kind == "sentence" and is_monolingual(native, target):
        raise _fail(409, "monolingual_sentence")
    return native, target


def _timeout(kind: Kind) -> int:
    return STEM_TIMEOUT_SECONDS if kind == "stem" else GENERATE_TIMEOUT_SECONDS


def _saved_draft(draft_id: str | None) -> Draft | None:
    """The saved STEM draft a new one makes again; ``None`` if it was never
    saved, or is gone (only the last drafts are kept)."""
    draft = store().get(draft_id) if draft_id else None
    if draft is None or draft.kind != "stem" or draft.saved is None:
        return None
    return draft


def _card_type(draft: Draft) -> CardType | None:
    return draft.card.model.card_type if draft.kind == "stem" else None


def _for_draft(draft: Draft, client: AnkiCollectionClient | None = None, **services):
    """The collection that renders, edits and saves ``draft``."""
    return _build(
        draft.kind,
        client,
        native=draft.native,
        target=draft.target,
        card_type=_card_type(draft),
        **services,
    )


def _draft(draft_id: str) -> Draft:
    draft = store().get(draft_id)
    if draft is None:
        raise _fail(404, "draft_gone")
    return draft


class FieldsIn(BaseModel):
    values: dict[str, Any] = Field(
        description="Edited form values by field key; keys left out stay as they are."
    )


@router.put("/drafts/{draft_id}/fields")
async def edit_fields(draft_id: str, body: FieldsIn) -> dict:
    """Apply edited fields to a draft and return its new preview.

    422 ``blank`` / ``too_few`` / ``too_many`` / ``too_long`` / ``invalid``
    with the field's key as ``detail``; 502 ``audio_not_set_up`` /
    ``audio_failed`` when a changed sentence needs audio that can't be made.
    Either way the draft is left as it was.
    """
    draft = _draft(draft_id)
    model = _revised(draft, body.values)
    settings = load_settings()
    apply_env(settings)
    collection = _for_draft(
        draft,
        tts=configured_speech_service(settings, draft.target)
        if draft.kind != "stem"
        else None,
    )
    try:
        async with asyncio.timeout(GENERATE_TIMEOUT_SECONDS):
            card = await collection.revise_card(draft.card, model)
    except TimeoutError as exc:
        raise _fail(504, "timeout") from exc
    except AudioUnavailable as exc:
        raise _fail(502, f"audio_{exc.reason}", exc.detail) from exc
    draft.replace(collection, card)
    store().put(draft)
    return _draft_out(draft, collection)


def _revised(draft: Draft, values: dict[str, Any]) -> Any:
    try:
        return revise(draft.card.model, _form(draft.kind, draft.card), values)
    except EditError as exc:
        raise _fail(422, exc.code, exc.key) from exc


@router.post("/drafts/{draft_id}/preview")
async def preview_fields(draft_id: str, body: FieldsIn) -> dict:
    """The cards as they'd look with these edits, leaving the draft as it is.

    STEM only (409 ``not_supported`` otherwise): its edits make no media, so
    a preview needs no model. Refused values are 422s, as for an edit.
    """
    draft = _draft(draft_id)
    if draft.kind != "stem":
        raise _fail(409, "not_supported")
    collection = _for_draft(draft)
    card = await collection.revise_card(draft.card, _revised(draft, body.values))
    return {"cards": _render(draft, collection, card, collection.note_fields(card))}


class RewriteIn(BaseModel):
    instruction: str = Field(default="", max_length=500)
    card_type: CardType | None = Field(
        default=None, description="Another type to turn the card into."
    )


@router.post("/drafts/{draft_id}/rewrite")
async def rewrite_draft(draft_id: str, body: RewriteIn) -> dict:
    """Have the text model rewrite a STEM draft as the instruction asks.

    The whole card is replaced (undo brings it back); a new diagram is drawn
    only if the new card asks for a different one and pictures were on.
    409 ``not_supported`` for other kinds; 422 ``blank`` when there is
    neither an instruction nor another type; generation errors as for
    generating.
    """
    draft = _stem_draft(draft_id)
    instruction = body.instruction.strip()
    card_type = body.card_type if body.card_type != _card_type(draft) else None
    if not instruction and card_type is None:
        raise _fail(422, "blank", "instruction")

    async def rewrite(collection: StemCollection, picture: bytes | None) -> Any:
        card = await collection.rewrite_card(
            draft.card,
            draft.source,
            instruction,
            card_type=card_type,
            reference_image=picture,
            reference_image_mime=draft.picture_mime,
        )
        if not draft.image:
            card.media.gaps[:] = []
        return card

    return await _remake(draft, rewrite, draws=draft.image)


class LatexErrorIn(BaseModel):
    tex: str = Field(max_length=2000)
    message: str = Field(
        default="", max_length=500, description="Empty: the formula isn't closed."
    )


class FixLatexIn(BaseModel):
    errors: list[LatexErrorIn] = Field(min_length=1, max_length=20)


@router.post("/drafts/{draft_id}/fix-latex")
async def fix_latex(draft_id: str, body: FixLatexIn) -> dict:
    """Have the text model fix the formulas the preview couldn't typeset.

    ``errors`` are what the preview reported. Only those formulas should
    change; the type and diagram stay. Undo brings the card back. Errors as
    for a rewrite.
    """
    draft = _stem_draft(draft_id)
    problems = [LatexProblem(e.tex, e.message) for e in body.errors]
    return await _remake(
        draft,
        lambda collection, picture: collection.fix_latex(
            draft.card,
            draft.source,
            problems,
            reference_image=picture,
            reference_image_mime=draft.picture_mime,
        ),
        draws=False,
    )


def _stem_draft(draft_id: str) -> Draft:
    draft = _draft(draft_id)
    if draft.kind != "stem":
        raise _fail(409, "not_supported")
    return draft


async def _remake(
    draft: Draft,
    make: Callable[[StemCollection, bytes | None], Awaitable[Any]],
    *,
    draws: bool,
) -> dict:
    """Replace a STEM draft's card with what the text model ``make``s of it.

    ``make`` gets the collection and the picture the card was made from, which
    is left out once the model can no longer read one. ``draws``: whether the
    collection gets the image model, for a new diagram.
    """
    settings = load_settings()
    apply_env(settings)
    text = active_profile(settings, "text")
    if text is None:
        raise _fail(409, "no_text_model")
    image = active_profile(settings, "image") if draws else None
    collection = _for_draft(
        draft,
        text_model=text.model,
        text_service=build_text_service(text),
        image_service=build_image_service(image, image_size=settings.image_size)
        if image
        else None,
        reasoning_effort=stem_reasoning_effort(draft.thinking, text),
    )
    assert isinstance(collection, StemCollection)
    picture = None if vision_support(text) == "no" else draft.picture
    try:
        async with asyncio.timeout(STEM_TIMEOUT_SECONDS):
            card = await make(collection, picture)
    except TimeoutError as exc:
        raise _fail(504, "timeout") from exc
    except Exception as exc:
        logger.warning("STEM rewrite failed: {}", exc)
        raise _generation_error(
            exc, text.model, with_picture=picture is not None
        ) from exc
    draft.replace(collection, card)
    store().put(draft)
    return _draft_out(draft, _for_draft(draft))


@router.post("/drafts/{draft_id}/undo")
async def undo_draft(draft_id: str) -> dict:
    """Put back the card as it was before the last edit or rewrite.

    409 ``nothing_to_undo`` when there is none.
    """
    draft = _draft(draft_id)
    if not draft.history:
        raise _fail(409, "nothing_to_undo")
    draft.undo()
    store().put(draft)
    return _draft_out(draft, _for_draft(draft))


@router.get("/drafts")
async def kept_drafts() -> dict:
    """The rows of notes not saved yet, oldest first, to show again after a
    reload or a restart.

    A row is what one request made (a word: a note per part of speech), with
    what it was asked for, so it can be made again. It's listed while any of
    its notes has changes Anki doesn't have; then all of them come with it.
    """
    groups: dict[str, list[Draft]] = {}
    for draft in store().all():
        groups.setdefault(draft.group or draft.id, []).append(draft)
    return {
        "rows": [
            _row_out(sorted(group, key=lambda d: d.position))
            for group in groups.values()
            if any(d.unsaved for d in group)
        ]
    }


def _row_out(group: list[Draft]) -> dict:
    first = group[0]
    picture = None
    if first.picture is not None:
        data = base64.b64encode(first.picture).decode()
        picture = {"data": data, "mime": first.picture_mime}
    return {
        "kind": first.kind,
        "text": first.source,
        "context": first.context,
        "as_typed": first.as_typed,
        "senses": first.senses,
        "card_type": first.card_type,
        "thinking": first.thinking,
        "picture": picture,
        "issues": first.issues,
        "notes": [_draft_out(d, _for_draft(d)) for d in group],
    }


@router.delete("/drafts/{draft_id}")
async def discard_draft(draft_id: str) -> dict:
    """Drop a draft the page no longer shows; one already gone is fine."""
    return {"discarded": store().delete(draft_id)}


@router.get("/drafts/{draft_id}/media/{name}")
async def draft_media(draft_id: str, name: str) -> Response:
    data = _draft(draft_id).files.get(name)
    if data is None:
        raise _fail(404, "no_media")
    media_type = _MEDIA_TYPES.get(
        PurePosixPath(name).suffix, "application/octet-stream"
    )
    return Response(data, media_type=media_type, headers={"Cache-Control": "private"})


@router.post("/drafts/{draft_id}/save")
async def save_draft(draft_id: str) -> dict:
    """Write the draft's note to Anki; saving again updates the same note."""
    draft = _draft(draft_id)
    await anki_api.ready_backend()
    try:
        client = create_anki_client()
        collection = _for_draft(draft, client)
        if not await client.models.exists(collection.notetype_name):
            await collection.ensure_in_anki()
        if isinstance(collection, StemCollection):
            note_id = await collection.save_card(draft.card, replaces=draft.saved)
        else:
            note_id = await collection.save_card(draft.card)
        draft.mark_saved(note_id)
        store().put(draft)
    except HTTPException:
        raise
    except Exception as exc:
        raise anki_api.note_type_error(exc) from exc

    runtime = get_shared_runtime()
    service = runtime.sync_service if runtime else None
    return {
        "note_id": draft.note_id,
        "deck": collection.deck_name,
        "sync": anki_api.sync_out(service.status) if service else None,
    }
