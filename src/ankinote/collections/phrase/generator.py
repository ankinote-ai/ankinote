"""Phrase card generator using AI."""

import json
from collections.abc import Sequence
from dataclasses import dataclass, field

from loguru import logger

from ankinote.collections.common import (
    ChosenSense,
    MediaGap,
    create_prompt_loader,
    loads_model_json,
    synthesize_all,
    with_as_typed,
    with_context,
    with_input_issues,
    with_senses,
)
from ankinote.consts import Language, phrase_note_line, target_language_line
from ankinote.services.ai import DISABLE_REASONING, TextGenerationService
from ankinote.services.tts import SpeechSynthesizer

from .models import MonolingualPhraseModel, PhraseModel

type AnyPhraseModel = PhraseModel | MonolingualPhraseModel


@dataclass
class PhraseMediaFiles:
    """Media files generated for a single PhraseModel.

    Attributes:
        phrase_audio: MP3 bytes of the phrase itself; None without audio.
        example_audios: MP3 bytes for each example sentence, ordered to match
            PhraseModel.examples 1-to-1; empty without audio.
        gaps: why audio is missing, when it is.
    """

    phrase_audio: bytes | None
    example_audios: list[bytes] = field(default_factory=list)
    gaps: list[MediaGap] = field(default_factory=list)


# One prompt per target language, so tuning one never changes another's
# cards.
_LANGUAGE_TO_FILENAME: dict[Language, str] = {
    Language.ENGLISH: "english.md",
    Language.FRENCH: "french.md",
    Language.SPANISH: "spanish.md",
    Language.GERMAN: "german.md",
    Language.JAPANESE: "japanese.md",
    Language.CHINESE_S: "chinese.md",
    Language.CHINESE_T: "chinese.md",
    Language.KOREAN: "korean.md",
}

_load_prompt_template = create_prompt_loader(
    "ankinote.collections.phrase",
    _LANGUAGE_TO_FILENAME,
)

# One prompt per member of consts.MONOLINGUAL_TARGETS: cards explained in the
# target language itself. "Simple" is set in each prompt.
_MONOLINGUAL_LANGUAGE_TO_FILENAME: dict[Language, str] = {
    Language.ENGLISH: "monolingual/english.md",
}

_load_monolingual_prompt_template = create_prompt_loader(
    "ankinote.collections.phrase",
    _MONOLINGUAL_LANGUAGE_TO_FILENAME,
)


def _extract_json_payload(content: str) -> str:
    """Extract a JSON payload from common fenced LLM output."""
    stripped = content.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        return "\n".join(lines).strip()
    return stripped


async def generate_phrase_data(
    phrase: str,
    target_language: Language,
    native_language: Language,
    text_service: TextGenerationService,
    model: str,
    temperature: float = 0.3,
    reasoning_effort: str | None = DISABLE_REASONING,
    context: str | None = None,
    as_typed: bool = False,
    monolingual: bool = False,
    senses: Sequence[ChosenSense] | None = None,
) -> AnyPhraseModel:
    """Generate phrase card data via LLM.

    Args:
        phrase: The phrase to generate data for.
        target_language: The language being learned.
        native_language: The user's native language.
        model: The LLM model to use.
        temperature: Sampling temperature for generation.
        reasoning_effort: Forwarded to the provider; defaults to disabling the
            model's extended thinking pass, which adds little for this prompt.
        context: The sentence the learner met the phrase in; the card then
            covers the sense used there, with that sentence as the first
            example. None sends the usual prompt unchanged.
        as_typed: The learner confirmed the spelling; the model makes the
            card for it rather than for a correction.
        monolingual: Explain the phrase in the target language itself (a
            MonolingualPhraseModel) instead of translating it.
        senses: The senses the learner chose; the card covers exactly those.
            None sends the usual prompt unchanged.

    Returns:
        A PhraseModel (MonolingualPhraseModel) describing the phrase.

    Raises:
        FileNotFoundError: If no prompt template exists for the target language.
        RuntimeError: If AI generation or JSON parsing fails.
    """

    package = "ankinote.collections.phrase"
    if monolingual:
        prompt = _load_monolingual_prompt_template(target_language)
        card_language = f"Card language: {target_language.value} (no translation)"
        context_rules = "monolingual/context.md"
        senses_rules = "monolingual/senses.md"
    else:
        prompt = _load_prompt_template(target_language)
        # Each field's language, named next to the answer, as on word cards:
        # without it models drift into the target language once the
        # definition is in it.
        native, target = native_language.value, target_language.value
        card_language = (
            f"Native language: {native}\n"
            f"Write in {native}, the language the learner reads explanations "
            "in, even when they are about target-language words: native_text, "
            "example translations, production_hint, confusions, "
            "etymology_or_memory, input_issues notes.\n"
            f"Write in {target}: phrase, target_text, example sentences, "
            "usage_pattern, associations."
        )
        if target_language is Language.JAPANESE:
            # As on word cards: stated only in the system prompt, DeepSeek
            # left whole cards without readings (docs/roadmap.md, Japanese).
            card_language += (
                "\nReadings: in those fields, every kanji carries its reading "
                "as <kanji:reading>; phrase stays plain."
            )
        if note := phrase_note_line(native_language, target_language):
            card_language += f"\n{note}"
        context_rules = "context.md"
        senses_rules = "senses.md"
    system_prompt = with_input_issues(package, prompt)
    user_message = (
        f"Phrase: {phrase}\n{target_language_line(target_language)}\n{card_language}"
    )
    user_message = with_as_typed(user_message, as_typed)
    system_prompt, user_message = with_context(
        package, system_prompt, user_message, context, rules=context_rules
    )
    system_prompt, user_message = with_senses(
        package, system_prompt, user_message, senses, rules=senses_rules
    )

    logger.info(
        f"Generating phrase data for '{phrase}' "
        f"(target: {target_language.value}, native: {native_language.value})"
    )

    try:
        content = await text_service.generate_text(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=temperature,
            reasoning_effort=reasoning_effort,
        )

        logger.debug(content)
        logger.info(f"Raw AI response length: {len(content)} characters")

        try:
            data = loads_model_json(_extract_json_payload(content))
        except json.JSONDecodeError as e:
            logger.exception("Failed to parse JSON response")
            logger.debug(f"Response content: {content[:500]}...")
            raise RuntimeError(f"AI returned invalid JSON: {e}") from e

        model_type = MonolingualPhraseModel if monolingual else PhraseModel
        phrase_model = model_type.model_validate(data)
        logger.success(f"Generated phrase model for '{phrase}'")
        return phrase_model

    except Exception as e:
        logger.error(f"Failed to generate phrase data for '{phrase}': {e}")
        raise


class PhraseGenerator:
    """Generator for phrase text data and associated audio."""

    def __init__(
        self,
        tts_service: SpeechSynthesizer | None,
        text_service: TextGenerationService,
        text_model: str,
    ) -> None:
        # None: cards are made without audio.
        self._text_service = text_service
        self._text_model = text_model
        self._tts_service = tts_service

    async def generate_phrase_data(
        self,
        phrase: str,
        target_lang: Language,
        native_lang: Language,
        temperature: float = 0.3,
        reasoning_effort: str | None = DISABLE_REASONING,
        context: str | None = None,
        as_typed: bool = False,
        monolingual: bool = False,
        senses: Sequence[ChosenSense] | None = None,
    ) -> AnyPhraseModel:
        """Generate structured phrase data via LLM."""
        return await generate_phrase_data(
            phrase=phrase,
            target_language=target_lang,
            native_language=native_lang,
            text_service=self._text_service,
            model=self._text_model,
            temperature=temperature,
            reasoning_effort=reasoning_effort,
            context=context,
            as_typed=as_typed,
            monolingual=monolingual,
            senses=senses,
        )

    async def generate_media(
        self,
        phrase_model: AnyPhraseModel,
        target_lang: Language,
    ) -> PhraseMediaFiles:
        """Generate all audio assets for a PhraseModel.

        Args:
            phrase_model: The phrase model to generate media for.
            target_lang: Target language, used to select the TTS voice.

        Returns:
            PhraseMediaFiles; audio that can't be made is left out and
            recorded in ``gaps``.
        """
        logger.info(f"Generating media for phrase '{phrase_model.phrase}'")
        texts = [
            phrase_model.phrase,
            *(example.sentence for example in phrase_model.examples),
        ]
        audios, gaps = await synthesize_all(self._tts_service, texts, target_lang)
        logger.success(
            f"Media ready for '{phrase_model.phrase}': {len(audios)} audio clip(s)"
        )
        return PhraseMediaFiles(
            phrase_audio=audios[0] if audios else None,
            example_audios=audios[1:],
            gaps=gaps,
        )
