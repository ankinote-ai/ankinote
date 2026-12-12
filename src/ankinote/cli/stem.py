"""CLI commands for knowledge cards (``knowledge``; ``stem`` is the old name)."""

import mimetypes
from collections.abc import Awaitable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import TextIO

import click

from ankinote.cli.batch import (
    add_many,
    add_one,
    batch_options,
    json_option,
    read_items,
    run,
)
from ankinote.cli.factory import (
    StemCollectionOptions,
    anki_client_scope,
    build_stem_collection,
    model_options,
)
from ankinote.collections.stem import CardType, StemCollection
from ankinote.services.ai import Thinking


def collection_options(cmd):
    cmd = click.option(
        "--type",
        "card_type",
        type=click.Choice(["auto", *(str(kind) for kind in CardType)]),
        default="auto",
        show_default=True,
        help="Card type; auto lets the AI choose per topic.",
    )(cmd)
    return model_options(
        thinking_default="medium for knowledge cards; a custom endpoint's own default",
        images=True,
    )(cmd)


def build_options(
    llm: str | None,
    image_model: str | None,
    image_size: int | None,
    profile: str | None = None,
    image_profile: str | None = None,
    thinking: Thinking | None = None,
    card_type: str = "auto",
) -> StemCollectionOptions:
    """Convert CLI parameters to typed collection options."""
    return StemCollectionOptions(
        llm_model=llm,
        image_model=image_model,
        image_size=image_size,
        thinking=thinking,
        card_type=None if card_type == "auto" else CardType(card_type),
        profile=profile,
        image_profile=image_profile,
    )


@dataclass(frozen=True, slots=True)
class _WithReferenceImage:
    """Makes every card from the topic plus one reference image."""

    collection: StemCollection
    image: bytes
    mime: str

    def generate_and_add_note(self, text: str, /) -> Awaitable[int]:
        return self.collection.generate_and_add_note(
            text, reference_image=self.image, reference_image_mime=self.mime
        )


def _scope(options: StemCollectionOptions, image_path: Path | None = None):
    @asynccontextmanager
    async def scope():
        async with (
            anki_client_scope() as client,
            build_stem_collection(client, options) as collection,
        ):
            if image_path is None:
                yield collection
            else:
                mime = mimetypes.guess_type(image_path.name)[0] or "image/png"
                yield _WithReferenceImage(collection, image_path.read_bytes(), mime)

    return scope


# -- knowledge group ----------------------------------------------------------


@click.group("knowledge")
def knowledge():
    """Knowledge cards: concepts, formulas, methods and problems on any subject."""


@knowledge.command("init")
@collection_options
def init(llm, profile, thinking, image_model, image_size, image_profile, card_type):
    """Create or update the note types and deck (only --type's if given).

    Updates an existing note type to this version's fields, templates and
    styling, which can make AnkiWeb ask for a full sync; `add` and `batch`
    only create what is missing.
    """
    options = build_options(
        llm, image_model, image_size, profile, image_profile, thinking, card_type
    )

    async def _run():
        async with _scope(options)() as collection:
            await collection.ensure_in_anki()
            return collection.deck_name

    deck_name = run(_run())
    click.echo(f"✓ Ready (knowledge cards: {deck_name})")


@knowledge.command("add")
@click.argument("topic")
@json_option
@click.option(
    "--image",
    "image_path",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=None,
    help=(
        "Reference image (e.g. a photographed problem) for the AI to solve "
        "from. Requires a vision-capable --llm model."
    ),
)
@collection_options
def add(
    topic,
    image_path: Path | None,
    as_json: bool,
    llm,
    profile,
    thinking,
    image_model,
    image_size,
    image_profile,
    card_type,
):
    """Generate and push a single knowledge card.

    TOPIC is any question or concept (e.g. "What is a derivative?",
    "请解释平行线的概念", "State Bayes' theorem").
    """
    options = build_options(
        llm, image_model, image_size, profile, image_profile, thinking, card_type
    )
    add_one(_scope(options, image_path), topic, kind="stem", as_json=as_json)


@knowledge.command("batch")
@click.argument("topics", nargs=-1, metavar="[TOPIC ...]")
@batch_options(
    rpm_default=10,
    rpm_note="Knowledge cards default lower: each thinks and may draw a diagram.",
)
@collection_options
def batch(
    topics: tuple[str, ...],
    file: TextIO | None,
    rpm: int,
    as_json: bool,
    llm,
    profile,
    thinking,
    image_model,
    image_size,
    image_profile,
    card_type,
):
    """Generate and push multiple knowledge cards.

    \b
    Topics can be passed as arguments, read from a file (one per line),
    or both at the same time.

    \b
    Examples:
      ankinote knowledge batch "What is entropy?" "State Bayes' theorem"
      ankinote knowledge batch --file topics.txt
      cat topics.txt | ankinote knowledge batch --file - --json
      ankinote knowledge batch --file problems.txt --type example
    """
    items = read_items(topics, file, noun="topics")
    options = build_options(
        llm, image_model, image_size, profile, image_profile, thinking, card_type
    )
    add_many(
        _scope(options), items, kind="stem", noun="topics", rpm=rpm, as_json=as_json
    )


# The old name keeps working for scripts and agents' skills written before.
stem = click.Group(
    "stem",
    commands=knowledge.commands,
    hidden=True,
    help="Old name of `knowledge`.",
)
