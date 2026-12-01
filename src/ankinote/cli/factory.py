"""CLI assembly helpers for application and collection wiring."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass

import click

from ankinote.app import Application
from ankinote.collections.phrase import PhraseCollection
from ankinote.collections.sentence import SentenceCollection
from ankinote.collections.stem import CardType, StemCollection
from ankinote.collections.word import WordCollection
from ankinote.consts import (
    LANGUAGE_PAIRS,
    Language,
    language_pair_error,
    native_languages,
    offered_targets,
)
from ankinote.decks import deck_for
from ankinote.services.ai import (
    DEFAULT_AI_SERVICE_CONFIG,
    DISABLE_REASONING,
    THINKING_CHOICES,
    Thinking,
    resolve_thinking,
)
from ankinote.services.anki import AnkiCollectionClient
from ankinote.services.anki_factory import anki_backend_scope, create_anki_client
from ankinote.services.provider_factory import (
    build_image_service,
    build_text_service,
    optional_speech_service,
    stem_reasoning_effort,
)
from ankinote.settings import ProviderProfile, Settings, load_settings

# ``THINKING_CHOICES`` / ``resolve_thinking`` moved to ``ankinote.services.ai``
# (shared with the GUI); re-exported here for the CLI modules that import them.
__all__ = ["THINKING_CHOICES", "resolve_thinking"]


def resolve_profile(
    name: str | None, providers: dict[str, ProviderProfile], active: str
) -> ProviderProfile:
    """Look up a named provider profile, defaulting to the active one.

    Raises ``click.UsageError`` listing the available profile names when
    ``name`` does not match any configured profile.
    """
    key = name or active
    try:
        return providers[key]
    except KeyError:
        available = ", ".join(sorted(providers)) or "(none configured)"
        raise click.UsageError(
            f"Unknown provider profile {key!r}. Available profiles: {available}"
        ) from None


def language_options(cmd):
    """Add ``--native``/``--target``, which default to the saved languages.

    Each lists only what can be chosen (``consts.LANGUAGE_PAIRS``); whether
    the two make a pair is checked with the saved half filled in.
    """
    choices = {
        "--target": [lang.value for lang in offered_targets()],
        "--native": [lang.value for lang in native_languages()],
    }
    for flag, values in choices.items():
        cmd = click.option(
            flag,
            default=None,
            show_default="from settings",
            type=click.Choice(values),
        )(cmd)
    return cmd


def model_options(*, thinking_default: str, images: bool):
    """Add the model choices every card command shares.

    ``--llm``, ``--profile`` and ``--thinking``; with ``images``, also
    ``--image-model``, ``--image-size`` and ``--image-profile``.

    :param thinking_default: how ``--thinking``'s help names the default
        ("off for word cards").
    """
    options = [
        click.option(
            "--llm",
            default=None,
            show_default=DEFAULT_AI_SERVICE_CONFIG.text_model,
            help="Text model ID for the card's content.",
        ),
        click.option(
            "--profile",
            default=None,
            help="Named text provider profile (default: the active one in settings).",
        ),
        click.option(
            "--thinking",
            default=None,
            type=click.Choice(THINKING_CHOICES),
            help=(
                "Override the model's extended-thinking level for this run "
                f"(default: {thinking_default})."
            ),
        ),
    ]
    if images:
        options += [
            click.option(
                "--image-model",
                default=None,
                show_default=DEFAULT_AI_SERVICE_CONFIG.image_model,
                help="Image model ID for the card's picture.",
            ),
            click.option(
                "--image-size",
                default=None,
                show_default=DEFAULT_AI_SERVICE_CONFIG.image_size,
                type=int,
                help="Image size in pixels (square).",
            ),
            click.option(
                "--image-profile",
                default=None,
                help=(
                    "Named image provider profile "
                    "(default: the active one in settings)."
                ),
            ),
        ]

    def decorate(cmd):
        for option in reversed(options):
            cmd = option(cmd)
        return cmd

    return decorate


def resolve_languages(
    native: str | None, target: str | None
) -> tuple[Language, Language]:
    """Fill unset ``--native``/``--target`` from the languages in settings."""
    if native is None or target is None:
        defaults = load_settings().defaults
        native = native or defaults.native_language
        target = target or defaults.target_language
    return Language(native), Language(target)


@dataclass(frozen=True, slots=True)
class LanguageCollectionOptions:
    """Shared CLI options for language-learning collections."""

    native_language: Language
    target_language: Language
    llm_model: str | None = None
    reasoning_effort: str | None = DISABLE_REASONING
    profile: str | None = None

    def __post_init__(self) -> None:
        native, target = self.native_language, self.target_language
        # A saved pair that is no longer offered fails here too.
        match language_pair_error(native, target):
            case "same_language":
                raise click.UsageError(
                    f"{target} is your native language; choose another --target."
                )
            case "not_target":
                choices = ", ".join(LANGUAGE_PAIRS[native])
                raise click.UsageError(
                    f"{target} can't be learned from {native} yet. "
                    f"--target is one of: {choices}"
                )
            case "not_native":
                choices = ", ".join(native_languages())
                raise click.UsageError(
                    f"Cards can't be explained in {native} yet. "
                    f"--native is one of: {choices}"
                )


@dataclass(frozen=True, slots=True)
class WordCollectionOptions(LanguageCollectionOptions):
    """CLI options for the word collection."""

    image_model: str | None = None
    image_size: int | None = None
    image_profile: str | None = None


@dataclass(frozen=True, slots=True)
class StemCollectionOptions:
    """CLI options for the STEM collection."""

    llm_model: str | None = None
    image_model: str | None = None
    image_size: int | None = None
    # The --thinking choice; None picks the STEM default for the provider.
    thinking: Thinking | None = None
    card_type: CardType | None = None
    profile: str | None = None
    image_profile: str | None = None


def _resolve_text_model(llm_model: str | None, profile: ProviderProfile) -> str:
    """``--llm`` override > the profile's own model > the built-in default."""
    return llm_model or profile.model or DEFAULT_AI_SERVICE_CONFIG.text_model


def _resolve_image_model(image_model: str | None, profile: ProviderProfile) -> str:
    """``--image-model`` override > the profile's own model > the built-in default."""
    return image_model or profile.model or DEFAULT_AI_SERVICE_CONFIG.image_model


def _resolve_image_size(image_size: int | None, settings: Settings) -> int:
    """``--image-size`` override > the shared setting persisted for the GUI."""
    return settings.image_size if image_size is None else image_size


def build_word_collection(
    client: AnkiCollectionClient,
    options: WordCollectionOptions,
) -> WordCollection:
    """Build a word collection from typed CLI options."""
    settings = load_settings()
    text_profile = resolve_profile(
        options.profile, settings.text_providers, settings.active_text_provider
    )
    image_profile = resolve_profile(
        options.image_profile, settings.image_providers, settings.active_image_provider
    )
    image_model = _resolve_image_model(options.image_model, image_profile)
    return WordCollection(
        client,
        native_language=options.native_language,
        target_language=options.target_language,
        deck_name=deck_for(settings.deck_root, "word"),
        text_model=_resolve_text_model(options.llm_model, text_profile),
        text_service=build_text_service(text_profile),
        image_service=build_image_service(
            image_profile,
            image_size=_resolve_image_size(options.image_size, settings),
            model=image_model,
        ),
        reasoning_effort=options.reasoning_effort,
        tts_service=optional_speech_service(settings, options.target_language),
    )


def build_phrase_collection(
    client: AnkiCollectionClient,
    options: LanguageCollectionOptions,
) -> PhraseCollection:
    """Build a phrase collection from typed CLI options."""
    settings = load_settings()
    text_profile = resolve_profile(
        options.profile, settings.text_providers, settings.active_text_provider
    )
    return PhraseCollection(
        client,
        native_language=options.native_language,
        target_language=options.target_language,
        deck_name=deck_for(settings.deck_root, "phrase"),
        text_model=_resolve_text_model(options.llm_model, text_profile),
        text_service=build_text_service(text_profile),
        reasoning_effort=options.reasoning_effort,
        tts_service=optional_speech_service(settings, options.target_language),
    )


def build_sentence_collection(
    client: AnkiCollectionClient,
    options: LanguageCollectionOptions,
) -> SentenceCollection:
    """Build a sentence collection from typed CLI options."""
    settings = load_settings()
    text_profile = resolve_profile(
        options.profile, settings.text_providers, settings.active_text_provider
    )
    return SentenceCollection(
        client,
        native_language=options.native_language,
        target_language=options.target_language,
        deck_name=deck_for(settings.deck_root, "sentence"),
        text_model=_resolve_text_model(options.llm_model, text_profile),
        text_service=build_text_service(text_profile),
        reasoning_effort=options.reasoning_effort,
        tts_service=optional_speech_service(settings, options.target_language),
    )


def build_stem_collection(
    client: AnkiCollectionClient,
    options: StemCollectionOptions,
) -> StemCollection:
    """Build a STEM collection from typed CLI options."""
    settings = load_settings()
    text_profile = resolve_profile(
        options.profile, settings.text_providers, settings.active_text_provider
    )
    image_profile = resolve_profile(
        options.image_profile, settings.image_providers, settings.active_image_provider
    )
    image_model = _resolve_image_model(options.image_model, image_profile)
    image_service = build_image_service(
        image_profile,
        image_size=_resolve_image_size(options.image_size, settings),
        model=image_model,
    )
    return StemCollection(
        client,
        card_type=options.card_type,
        deck_name=deck_for(settings.deck_root, "stem"),
        text_model=_resolve_text_model(options.llm_model, text_profile),
        text_service=build_text_service(text_profile),
        image_service=image_service,
        reasoning_effort=stem_reasoning_effort(options.thinking, text_profile),
    )


@asynccontextmanager
async def anki_client_scope() -> AsyncIterator[AnkiCollectionClient]:
    """Create the application and transport client together."""
    async with Application(), anki_backend_scope():
        yield create_anki_client()
