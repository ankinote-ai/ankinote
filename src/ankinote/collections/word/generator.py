"""Word vocabulary card generator using AI."""

import asyncio
import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from functools import cache
from importlib.resources import files
from typing import cast

from loguru import logger
from pydantic import BaseModel, ValidationError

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
from ankinote.consts import (
    CHINESE_TARGETS,
    Language,
    native_note_line,
    target_language_line,
)
from ankinote.services.ai import (
    DISABLE_REASONING,
    ImageGenerationService,
    TextGenerationService,
)
from ankinote.services.tts import SpeechSynthesizer

from .models import MonolingualSense, MonolingualWordModel, Sense, WordModel

type AnyWordModel = WordModel | MonolingualWordModel


@dataclass
class WordMediaFiles:
    """Media files generated for a single WordModel or MonolingualWordModel.

    Audio is all or nothing: ``headword_audio`` is None and
    ``example_audios`` empty when speech is off or failed; ``gaps`` says so.
    """

    headword_audio: bytes | None
    example_audios: list[bytes] = field(default_factory=list)
    images: dict[int, bytes] = field(default_factory=dict)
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
    "ankinote.collections.word",
    _LANGUAGE_TO_FILENAME,
)

# One prompt per member of consts.MONOLINGUAL_TARGETS: cards explained in the
# target language itself. "Simple" is set in each prompt.
_MONOLINGUAL_LANGUAGE_TO_FILENAME: dict[Language, str] = {
    Language.ENGLISH: "monolingual/english.md",
}

_load_monolingual_prompt_template = create_prompt_loader(
    "ankinote.collections.word",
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


def _records(loaded: object) -> list[object]:
    """The records of a word answer, whatever shape the model gave them.

    The prompt asks for a JSON array, but models also return a bare record,
    or (DeepSeek) an object holding the records under some key with
    ``input_issues`` beside them, or the array with ``input_issues`` as an
    item of its own after the records; that ``input_issues`` belongs to the
    first record.
    """
    if isinstance(loaded, list):
        only_issues = lambda item: (
            isinstance(item, dict) and set(item) == {"input_issues"}
        )
        issues = [item for item in loaded if only_issues(item)]
        records = [item for item in loaded if not only_issues(item)]
        if issues and records and isinstance(records[0], dict):
            records[0] = {"input_issues": issues[0]["input_issues"], **records[0]}
        return cast(list[object], records)
    if not isinstance(loaded, dict):
        return cast(list[object], loaded)
    wrapped = [
        value
        for key, value in loaded.items()
        if key != "input_issues"
        and isinstance(value, list)
        and value
        and all(isinstance(item, dict) for item in value)
    ]
    if "lemma" in loaded or len(wrapped) != 1:
        return [loaded]
    records = [dict(item) for item in wrapped[0]]
    if "input_issues" in loaded:
        records[0].setdefault("input_issues", loaded["input_issues"])
    return cast(list[object], records)


def _fit_lists(model_type: type[BaseModel], item: object) -> object:
    """Cut lists the model made longer than the card allows to their first items.

    Models now and then give one item too many (Claude Haiku: five
    collocations); that shouldn't lose the whole card. Only model output is
    cut: a user's edit over the limit still fails validation.
    """
    if not isinstance(item, dict):
        return item
    fitted = dict(item)
    for name, info in model_type.model_fields.items():
        limits = [getattr(m, "max_length", None) for m in info.metadata]
        limit = next((n for n in limits if isinstance(n, int)), None)
        value = fitted.get(name)
        if limit is not None and isinstance(value, list) and len(value) > limit:
            fitted[name] = value[:limit]
    return fitted


def _reading(model: AnyWordModel) -> str:
    """A record's pinyin, compared without case, spaces or apostrophes."""
    return re.sub(r"[\s']", "", (model.pronunciation or "").lower())


def _validated_records(
    model_type: type[WordModel | MonolingualWordModel],
    data: list[object],
    one_reading: bool = False,
) -> list[AnyWordModel]:
    """Validate the records; a broken one after the first is left out.

    Claude Haiku now and then follows a good record with a nearly empty one
    (Spanish "dejar": a verb, then a noun with no examples); that shouldn't
    lose the card. A broken first record still fails it. So is a record
    repeating an earlier one's lemma and part of speech (DeepSeek, French
    "suis": être, then suivre, both verbs): media names derive from those two,
    so its audio would replace the earlier card's.

    :param one_reading: Chinese: a record read differently from the first is
        another word (行 háng after 行 xíng) and is left out; DeepSeek made
        one whatever the prompt said (docs/roadmap.md, Chinese).
    """
    models: list[AnyWordModel] = []
    for index, item in enumerate(data):
        try:
            model = model_type.model_validate(_fit_lists(model_type, item))
        except ValidationError as exc:
            if index == 0:
                raise
            logger.warning(f"Dropped word record {index + 1}: {exc}")
            continue
        key = (model.lemma, model.part_of_speech)
        if any((m.lemma, m.part_of_speech) == key for m in models):
            logger.warning(f"Dropped word record {index + 1}: repeats {key}")
            continue
        if one_reading and models and _reading(model) != _reading(models[0]):
            logger.warning(
                f"Dropped word record {index + 1}: read {model.pronunciation}"
            )
            continue
        models.append(model)
    return models


@cache
def _image_style() -> str:
    return (
        files("ankinote.collections.word.prompts")
        .joinpath("image.md")
        .read_text(encoding="utf-8")
        .strip()
    )


def build_image_prompt(sense: Sense | MonolingualSense) -> str | None:
    """Return the image-model prompt for a sense, or None when it has no scene.

    The prompt is a plain visual description followed by a fixed style suffix.
    Neither the lemma nor any instruction text is included: Flux-style models
    render words they see and cannot follow negations like "no text".
    """
    scene = (sense.image_prompt or "").strip().rstrip(".")
    if not scene:
        return None
    return f"{scene}. {_image_style()}"


async def generate_word_data(
    word: str,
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
) -> list[AnyWordModel]:
    """Generate vocabulary card data for a word using AI.

    Extended model "thinking" is disabled by default: the prompt is tightly
    specified and the output is short, so it adds little but costs tokens.

    :param context: the sentence the learner met the word in; the model then
        returns one record for the sense used there, with that sentence as
        the first example. ``None`` sends the usual prompt unchanged.
    :param as_typed: the learner confirmed the spelling; the model makes the
        card for it rather than for a correction.
    :param monolingual: explain the word in the target language itself
        (``MonolingualWordModel``s) instead of translating it.
    :param senses: the senses the learner chose; the model then makes one
        record per part of speech among them, covering exactly those senses.
        ``None`` sends the usual prompt unchanged.
    """
    package = "ankinote.collections.word"
    if monolingual:
        prompt = _load_monolingual_prompt_template(target_language)
        card_language = f"Card language: {target_language.value} (no translation)"
        context_rules = "monolingual/context.md"
        senses_rules = "monolingual/senses.md"
    else:
        prompt = _load_prompt_template(target_language)
        # Each field's language, named next to the answer: without it models
        # keep writing the confusions and memory hook in the target language
        # once the definition is in it (DeepSeek, English speakers learning
        # Spanish: two thirds of them).
        native, target = native_language.value, target_language.value
        card_language = (
            f"Native language: {native}\n"
            f"Write in {native}, the language the learner reads explanations "
            "in, even when they are about target-language words: native_text, "
            "example translations, confusions, etymology_or_memory, "
            "input_issues notes.\n"
            f"Write in {target}: target_text, morphology, example sentences, "
            "collocations."
        )
        if target_language is Language.JAPANESE:
            # Stated only in the system prompt, DeepSeek left about one card
            # in twelve without any reading (docs/roadmap.md, Japanese).
            card_language += (
                "\nReadings: in those fields, every kanji carries its reading "
                "as <kanji:reading>; lemma stays plain."
            )
        if note := native_note_line(native_language, target_language):
            card_language += f"\n{note}"
        context_rules = "context.md"
        senses_rules = "senses.md"
    system_prompt = with_input_issues(package, prompt)
    user_message = (
        f"Word: {word}\n"
        f"{target_language_line(target_language)}\n"
        f"{card_language}\n"
        "Goal: Create concise Anki cards optimized for recognition, recall, and spelling."
    )
    user_message = with_as_typed(user_message, as_typed)
    system_prompt, user_message = with_context(
        package, system_prompt, user_message, context, rules=context_rules
    )
    system_prompt, user_message = with_senses(
        package, system_prompt, user_message, senses, rules=senses_rules
    )

    logger.info(
        f"Generating word data for '{word}' "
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
            loaded = loads_model_json(_extract_json_payload(content))
        except json.JSONDecodeError as exc:
            logger.exception("Failed to parse JSON response")
            logger.debug(f"Response content: {content[:500]}...")
            raise RuntimeError(f"AI returned invalid JSON: {exc}") from exc

        data = _records(loaded)

        model_type = MonolingualWordModel if monolingual else WordModel
        word_models = _validated_records(
            model_type, data, one_reading=target_language in CHINESE_TARGETS
        )

        logger.success(
            f"Generated {len(word_models)} word model(s) for '{word}' "
            f"with part(s) of speech: {[m.part_of_speech for m in word_models]}"
        )
        return word_models
    except Exception as exc:
        logger.error(f"Failed to generate word data for '{word}': {exc}")
        raise


class WordGenerator:
    """Unified generator for word text data and associated media."""

    def __init__(
        self,
        tts_service: SpeechSynthesizer | None,
        text_service: TextGenerationService,
        image_service: ImageGenerationService | None,
        text_model: str,
    ) -> None:
        self._text_service = text_service
        self._image_service = image_service
        self._text_model = text_model
        self._tts_service = tts_service

    async def generate_word_data(
        self,
        word: str,
        target_lang: Language,
        native_lang: Language,
        temperature: float = 0.3,
        reasoning_effort: str | None = DISABLE_REASONING,
        context: str | None = None,
        as_typed: bool = False,
        monolingual: bool = False,
        senses: Sequence[ChosenSense] | None = None,
    ) -> list[AnyWordModel]:
        """Generate structured word data via LLM."""
        return await generate_word_data(
            word=word,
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
        word_model: AnyWordModel,
        target_lang: Language,
    ) -> WordMediaFiles:
        """Generate audio and optional images for a WordModel.

        Media never fails the card: what can't be made is left out and
        recorded in ``gaps``.
        """
        logger.info(
            f"Generating media for '{word_model.lemma}' ({word_model.part_of_speech})"
        )
        texts = [
            word_model.lemma,
            *(example.sentence for example in word_model.examples),
        ]
        (audios, audio_gaps), (images, image_gaps) = await asyncio.gather(
            synthesize_all(self._tts_service, texts, target_lang),
            self._generate_images(word_model),
        )
        logger.success(
            f"Media ready for '{word_model.lemma}': "
            f"{len(audios)} audio clip(s), {len(images)} image(s)"
        )
        return WordMediaFiles(
            headword_audio=audios[0] if audios else None,
            example_audios=audios[1:],
            images=images,
            gaps=[*audio_gaps, *image_gaps],
        )

    async def _generate_images(
        self, word_model: AnyWordModel
    ) -> tuple[dict[int, bytes], list[MediaGap]]:
        image_service = self._image_service
        if image_service is None:
            return {}, []
        prompts: dict[int, str] = {}
        for idx, sense in enumerate([word_model.core_meaning]):
            if not sense.is_visualizable:
                continue
            prompt = build_image_prompt(sense)
            if prompt is None:
                logger.warning(
                    f"Skipping image for '{word_model.lemma}' sense[{idx}]: no image_prompt"
                )
                continue
            prompts[idx] = prompt
        results = await asyncio.gather(
            *(image_service.generate_image(prompt=p) for p in prompts.values()),
            return_exceptions=True,
        )
        images: dict[int, bytes] = {}
        gaps: list[MediaGap] = []
        for idx, result in zip(prompts, results, strict=True):
            if isinstance(result, BaseException):
                if not isinstance(result, Exception):
                    raise result
                logger.warning(
                    f"Image failed for '{word_model.lemma}' sense[{idx}]: {result}"
                )
                gap = MediaGap("image", "failed", str(result))
                if gap not in gaps:
                    gaps.append(gap)
            else:
                images[idx] = result
        return images, gaps
