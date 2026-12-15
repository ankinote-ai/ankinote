"""Knowledge (formerly STEM) collection management for Anki."""

import hashlib
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Self

from loguru import logger

from ankinote.card_labels import card_language, template_name
from ankinote.collections.common import (
    MediaGap,
    replaces_ankiweb,
    store_card_fonts,
    template_upserts,
)
from ankinote.consts import Language
from ankinote.decks import knowledge_deck_before
from ankinote.services.ai import ImageGenerationService, TextGenerationService
from ankinote.services.anki import AnkiCollectionClient
from ankinote.services.anki_batch import anki_write_batch

from .generator import LatexProblem, StemGenerator
from .markup import escape_math, render, render_lines
from .models import (
    NOTE_FIELDS,
    CardType,
    ExampleModel,
    FormulaModel,
    ProcedureModel,
    StemCard,
    note_type_name,
)
from .templates import load_card_style, load_template


@dataclass
class StemMedia:
    """A card's diagram, or the gap that says why it has none."""

    image: bytes | None = None
    gaps: list[MediaGap] = field(default_factory=list)


@dataclass
class StemCardData:
    """A generated (possibly edited) card and its media, not yet in Anki."""

    model: StemCard
    media: StemMedia


def anki_tags(tags: list[str]) -> list[str]:
    """``tags`` as Anki keeps them: it splits on spaces, so words join with ``_``."""
    joined = ("_".join(tag.split()) for tag in tags)
    return list(dict.fromkeys(tag for tag in joined if tag))


async def knowledge_deck(client: AnkiCollectionClient, deck_name: str) -> str:
    """The deck knowledge cards go into, once the deck from before is settled.

    Older releases used ``<root>::STEM`` (:func:`decks.knowledge_deck_before`).
    While only that deck exists, Built-in Anki renames it to ``deck_name``
    (cards, scheduling and deck options stay, no full sync); AnkiConnect can't
    rename a deck, so with Anki Desktop it stays the deck until the learner
    renames it in Anki.
    """
    before = knowledge_deck_before(deck_name)
    if (
        before is None
        or await client.decks.exists(deck_name)
        or not await client.decks.exists(before)
    ):
        return deck_name
    from ankinote.services.anki_direct import DirectCollectionClient

    if isinstance(client, DirectCollectionClient):
        await client.rename_deck(before, deck_name)
        logger.info(f"Renamed deck {before} to {deck_name}")
        return deck_name
    return before


def _image_name(image: bytes) -> str:
    """Named by content, so a diagram keeps its name when the card is edited."""
    return f"stem_{hashlib.md5(image).hexdigest()[:12]}.png"


def stem_card_templates(
    card_type: CardType, language: Language | None = None
) -> list[dict[str, str]]:
    """A STEM type's one card template, as Anki stores it.

    Its name and labels are in ``language``, or the card language in settings.
    """
    language = language or card_language()
    return [
        {
            "Name": template_name("card", language),
            "Front": load_template(f"{card_type}/front.html", language),
            "Back": load_template(f"{card_type}/back.html", language),
        }
    ]


class StemCollection:
    """Manages knowledge notes (formerly STEM) in Anki.

    Concepts, formulas, procedures and worked problems on any subject; the
    note types keep their ``AINote STEM …`` names.
    """

    def __init__(
        self,
        anki_client: AnkiCollectionClient | None,
        *,
        card_type: CardType | None = None,
        deck_name: str = "AnkiNote::Knowledge",
        text_model: str,
        text_service: TextGenerationService,
        image_service: ImageGenerationService | None = None,
        reasoning_effort: str | None = None,
        target_language: Language | None = None,
    ) -> None:
        """Initialize StemCollection.

        Args:
            anki_client: Anki client; None for a collection that only
                generates (writing to Anki then fails)
            card_type: Selected type, or None for automatic classification
            deck_name: Name of the Anki deck to add notes to
            text_model: The LLM model used to generate content
            text_service: Shared text generation service
            image_service: Optional image generation service for diagrams
            reasoning_effort: Extended-thinking level forwarded to the provider;
                ``None`` sends none, so the provider's default applies. The CLI
                and the web app pick it with ``stem_reasoning_effort``
                (medium unless chosen otherwise).
            target_language: The language the learner is learning; Auto mode
                then flags a word or phrase of it that a word or phrase card
                teaches better (the card's ``input_issues``).
        """
        self.card_type = card_type
        self._target_language = target_language
        self.deck_name = deck_name
        self._anki_client = anki_client
        self._reasoning_effort = reasoning_effort
        self._generator = StemGenerator(
            text_service=text_service,
            text_model=text_model,
            image_service=image_service,
        )

    @property
    def _anki(self) -> AnkiCollectionClient:
        if self._anki_client is None:
            raise RuntimeError("This StemCollection was built without an Anki client")
        return self._anki_client

    @property
    def notetype_name(self) -> str:
        """The selected type's note type; a collection for drafts has one type."""
        if self.card_type is None:
            raise ValueError("No card type selected")
        return note_type_name(self.card_type)

    def card_templates(self) -> list[dict[str, str]]:
        """The selected type's one card template, as Anki stores it."""
        if self.card_type is None:
            raise ValueError("No card type selected")
        return stem_card_templates(self.card_type)

    async def __aenter__(self) -> Self:
        """Async context manager entry: ensure note type and deck exist."""
        await self._ensure_note_type_exists()
        await self._ensure_deck_exists()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""

    async def ensure_in_anki(self) -> None:
        """Create or update this note type and its deck in Anki.

        What the CLI ``init`` command runs: creates the note type with the
        current fields, templates and styling when missing, or refreshes
        templates, styling and missing fields when it already exists (which
        can require a full sync), then ensures the deck is present. Does not
        start TTS or LLM services, so it is safe to call from the GUI setup
        flow. Entering the collection only creates what is missing.
        """
        kinds = [self.card_type] if self.card_type else list(CardType)
        planned = [
            (note_type_name(k), NOTE_FIELDS[k], stem_card_templates(k)) for k in kinds
        ]
        fresh = await replaces_ankiweb(self._anki, planned)
        async with anki_write_batch(self._anki, fresh=fresh):
            await self._ensure_note_type_exists(update=True)
            await self._ensure_deck_exists()

    async def _ensure_note_type_exists(self, *, update: bool = False) -> None:
        """Initialize the selected type, or all four for the automatic entrypoint."""
        for card_type in [self.card_type] if self.card_type else list(CardType):
            await self._sync_note_type(card_type, update=update)

    async def _sync_note_type(self, card_type: CardType, *, update: bool) -> None:
        """Create the note type when missing; with ``update``, refresh it too."""
        notetype_name = note_type_name(card_type)
        exists = await self._anki.models.exists(notetype_name)
        if exists and not update:
            return
        fields = list(NOTE_FIELDS[card_type])
        templates = stem_card_templates(card_type)
        style = load_card_style()
        await store_card_fonts(self._anki)
        if not exists:
            await self._anki.models.create(
                model_name=notetype_name,
                fields=fields,
                templates=templates,
                css=style,
                is_cloze=False,
            )
            logger.success(f"Created note type: {notetype_name}")
            return

        await self._anki.models.ensure_fields(notetype_name, fields)
        await self._anki.models.update_templates(
            notetype_name, template_upserts(templates)
        )
        await self._anki.models.update_styling(notetype_name, style)
        logger.success(f"Updated note type: {notetype_name}")

    async def _ensure_deck_exists(self) -> int:
        """Ensure the deck exists in Anki, create it if it doesn't."""
        self.deck_name = await knowledge_deck(self._anki, self.deck_name)
        deck_id = await self._anki.decks.create(self.deck_name)
        logger.success(f"Ensured deck exists: {self.deck_name}")
        return deck_id

    async def generate_and_add_note(
        self,
        topic: str,
        tags: list[str] | None = None,
        reference_image: bytes | None = None,
        reference_image_mime: str = "image/png",
    ) -> int:
        """Generate a STEM card and add/update note in Anki.

        This method:
        1. Uses LLM to generate structured card data (auto-detects card type)
        2. Generates a diagram if the AI determines one is needed
        3. Creates or updates the note in Anki

        Args:
            topic: The user's question or concept (e.g. "What is a derivative?")
            tags: Optional additional tags to apply
            reference_image: Optional source material (e.g. a photographed
                problem) for the AI to read and solve from; requires a
                vision-capable text model.
            reference_image_mime: MIME type of ``reference_image``.

        Returns:
            Note ID
        """
        logger.info(f"Starting generation for STEM card: {topic[:50]}...")
        stem_model = await self.generate_model(
            topic,
            reference_image=reference_image,
            reference_image_mime=reference_image_mime,
        )
        return await self.add_note(stem_model, topic=topic, tags=tags)

    async def generate_model(
        self,
        topic: str,
        reference_image: bytes | None = None,
        reference_image_mime: str = "image/png",
    ) -> StemCard:
        """Generate structured STEM card data via the LLM (no Anki write).

        The card type (concept, formula, procedure, example) is auto-detected.
        Callers that want a preview/edit step run this, let the user adjust
        the result, then pass the model to :meth:`add_note`.

        ``reference_image``, when supplied, is source material for the AI to
        solve from (e.g. a photographed problem); it requires a
        vision-capable text model.
        """
        return await self._generator.generate(
            topic,
            reasoning_effort=self._reasoning_effort,
            reference_image=reference_image,
            reference_image_mime=reference_image_mime,
            card_type=self.card_type,
            target_language=self._target_language,
        )

    async def generate_diagram(self, description: str) -> bytes:
        """Generate a diagram image from a description.

        Raises:
            RuntimeError: if no image service was configured.
        """
        return await self._generator.generate_image(description)

    async def add_note(
        self,
        stem_model: StemCard,
        *,
        topic: str | None = None,
        image_bytes: bytes | None = None,
        tags: list[str] | None = None,
        on_image_error: Callable[[Exception], None] | None = None,
    ) -> int:
        """Add or update an Anki note from a (possibly edited) ``StemCard``.

        Args:
            stem_model: The card data to store.
            topic: Original prompt, used only to derive the image filename;
                falls back to ``stem_model.front``.
            image_bytes: A pre-generated diagram to store as-is. When omitted, a
                diagram is generated from ``stem_model.image_description`` if that
                is set and an image service is configured.
            tags: Optional additional tags to apply.
            on_image_error: Optional callback for a non-fatal diagram failure.

        Returns:
            Note ID
        """
        if self.card_type is not None and stem_model.card_type != self.card_type:
            raise ValueError("Card type does not match the selected collection")
        notetype_name = note_type_name(stem_model.card_type)
        image_key = f"{stem_model.card_type}:{topic or stem_model.front}"
        image_bytes = await self._resolve_image_bytes(
            stem_model, image_bytes, on_image_error
        )

        async with anki_write_batch(self._anki):
            image_filename: str | None = None
            if image_bytes is not None:
                card_hash = hashlib.md5(image_key.encode()).hexdigest()[:12]
                image_filename = f"stem_{card_hash}.png"
                await self._anki.media.store_file(image_filename, image_bytes)
                logger.info(f"Stored diagram: {image_filename}")

            note_data = self._build_note_data(stem_model, image_filename)
            all_tags = anki_tags([*(tags or []), *stem_model.tags, "AI-generated"])
            return await self._upsert_note(
                notetype_name, note_data, all_tags, note_data["front"]
            )

    # -- Drafts: generate, edit or rewrite, preview, then save -----------------

    async def generate_cards(
        self,
        topic: str,
        reference_image: bytes | None = None,
        reference_image_mime: str = "image/png",
    ) -> list[StemCardData]:
        """One card for ``topic`` and its picture, with a diagram if it wants one."""
        model = await self.generate_model(
            topic,
            reference_image=reference_image,
            reference_image_mime=reference_image_mime,
        )
        return [StemCardData(model=model, media=await self._diagram(model))]

    async def rewrite_card(
        self,
        card: StemCardData,
        topic: str,
        instruction: str,
        *,
        card_type: CardType | None = None,
        reference_image: bytes | None = None,
        reference_image_mime: str = "image/png",
    ) -> StemCardData:
        """``card`` rewritten by the model as ``instruction`` asks.

        The diagram is kept while the new card asks for the same one.
        """
        model = await self._generator.rewrite(
            topic,
            card.model,
            instruction,
            card_type=card_type,
            reasoning_effort=self._reasoning_effort,
            reference_image=reference_image,
            reference_image_mime=reference_image_mime,
        )
        return StemCardData(model=model, media=await self._diagram(model, card))

    async def fix_latex(
        self,
        card: StemCardData,
        topic: str,
        problems: Sequence[LatexProblem],
        *,
        reference_image: bytes | None = None,
        reference_image_mime: str = "image/png",
    ) -> StemCardData:
        """``card`` with the formulas the preview couldn't show fixed by the model."""
        model = await self._generator.fix_latex(
            topic,
            card.model,
            problems,
            reasoning_effort=self._reasoning_effort,
            reference_image=reference_image,
            reference_image_mime=reference_image_mime,
        )
        return StemCardData(model=model, media=card.media)

    async def revise_card(self, card: StemCardData, model: StemCard) -> StemCardData:
        """``card`` with edited fields; edits never touch the diagram."""
        return StemCardData(model=model, media=card.media)

    async def _diagram(
        self, model: StemCard, previous: StemCardData | None = None
    ) -> StemMedia:
        description = model.image_description
        if not description:
            return StemMedia()
        if (
            previous is not None
            and previous.media.image is not None
            and previous.model.image_description == description
        ):
            return StemMedia(image=previous.media.image)
        if self._generator._image_service is None:
            return StemMedia(gaps=[MediaGap("image", "not_set_up")])
        try:
            return StemMedia(image=await self._generator.generate_image(description))
        except Exception as exc:
            logger.warning(f"Diagram failed, card made without it: {exc}")
            return StemMedia(gaps=[MediaGap("image", "failed", str(exc))])

    def note_fields(self, card: StemCardData) -> dict[str, str]:
        image = card.media.image
        return self._build_note_data(
            card.model, _image_name(image) if image is not None else None
        )

    def note_tags(self, card: StemCardData) -> list[str]:
        return anki_tags([*card.model.tags, "AI-generated"])

    def media_files(self, card: StemCardData) -> dict[str, bytes]:
        image = card.media.image
        return {_image_name(image): image} if image is not None else {}

    async def save_card(
        self, card: StemCardData, /, *, replaces: StemCardData | None = None
    ) -> int:
        """Write ``card`` to Anki; returns the note id.

        ``replaces`` is the card saved from the same draft before: its note
        is updated even if the front has changed since. Otherwise a note with
        the same front (and type) is updated, else a new one is added.
        """
        model = card.model
        notetype_name = note_type_name(model.card_type)
        async with anki_write_batch(self._anki):
            image_name = None
            if card.media.image is not None:
                # Anki may keep it under another name if that one is taken.
                image_name = await self._anki.media.store_file(
                    _image_name(card.media.image), card.media.image
                ) or _image_name(card.media.image)
            fields = self._build_note_data(model, image_name)
            tags = self.note_tags(card)
            if (
                replaces is not None
                and replaces.model.card_type == model.card_type
                and replaces.model.front != model.front
            ):
                note_id = await self._anki.notes.find(
                    deck_name=self.deck_name,
                    unique_fields={"front": render(replaces.model.front)},
                    model_name=notetype_name,
                )
                if note_id is not None:
                    await self._anki.notes.update_fields(note_id, fields)
                    await self._anki.notes.update_tags(note_id, tags)
                    return note_id
            return await self._upsert_note(notetype_name, fields, tags, fields["front"])

    async def _resolve_image_bytes(
        self,
        stem_model: StemCard,
        image_bytes: bytes | None,
        on_image_error: Callable[[Exception], None] | None,
    ) -> bytes | None:
        """Use the caller's bytes as-is, else generate a diagram from the model."""
        if image_bytes is not None or not (
            stem_model.image_description and self._generator._image_service
        ):
            return image_bytes
        try:
            return await self._generator.generate_image(stem_model.image_description)
        except Exception as exc:
            logger.warning(f"Image generation failed: {exc}")
            if on_image_error is not None:
                on_image_error(exc)
            return None

    async def _upsert_note(
        self,
        notetype_name: str,
        note_data: dict[str, str],
        tags: list[str],
        front: str,
    ) -> int:
        """Update the note with a matching front, else create a new one."""
        note_id = await self._anki.notes.find(
            deck_name=self.deck_name,
            unique_fields={"front": front},
            model_name=notetype_name,
        )
        if note_id is not None:
            await self._anki.notes.update_fields(note_id, note_data)
            await self._anki.notes.update_tags(note_id, tags)
            logger.info(f"Updated note {note_id}")
            return note_id
        note_id = await self._anki.notes.add(
            deck_name=self.deck_name,
            model_name=notetype_name,
            fields=note_data,
            tags=tags,
            allow_duplicate=False,
        )
        logger.info(f"Created note {note_id}")
        return note_id

    def _build_note_data(
        self,
        stem_model: StemCard,
        image_filename: str | None,
    ) -> dict[str, str]:
        """Render each structured value into its own Anki field.

        Prose is Markdown (see :mod:`.markup`); the formula is MathJax only.
        """
        values = stem_model.model_dump()
        fields = {
            name: render(str(values[name]))
            for name in NOTE_FIELDS[stem_model.card_type]
            if name not in {"image", "variables", "steps", "latex"}
        }
        if isinstance(stem_model, FormulaModel):
            fields["latex"] = escape_math(stem_model.latex)
            rows = "".join(
                f"<tr><td class='symbol-cell'>\\({escape_math(v.symbol)}\\)</td>"
                + f"<td>{render(v.description)}</td></tr>"
                for v in stem_model.variables
            )
            fields["variables"] = (
                f"<table class='symbol-table'>{rows}</table>" if rows else ""
            )
        if isinstance(stem_model, (ProcedureModel, ExampleModel)):
            items = "".join(f"<li>{render(step)}</li>" for step in stem_model.steps)
            fields["steps"] = f"<ol class='step-list'>{items}</ol>"
        if isinstance(stem_model, ExampleModel):
            # One thinking step per line (see prompts/example.md).
            fields["explanation"] = render_lines(stem_model.explanation)
        fields["image"] = (
            f"<img src='{image_filename}' class='diagram'>" if image_filename else ""
        )
        return {name: fields[name] for name in NOTE_FIELDS[stem_model.card_type]}
