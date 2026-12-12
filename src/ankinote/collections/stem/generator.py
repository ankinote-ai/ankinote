"""Knowledge (formerly STEM) card generator using AI."""

import base64
import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal, cast, get_args

from loguru import logger

from ankinote.collections import common
from ankinote.collections.common import InputIssue, loads_model_json
from ankinote.consts import Language
from ankinote.services.ai import (
    ImageGenerationService,
    TextGenerationService,
    TextMessage,
)

from .models import MODEL_TYPES, CardType, StemCard

_PACKAGE = "ankinote.collections.stem"


def _load_system_prompt(card_type: CardType) -> str:
    """Load the system prompt for a knowledge card of ``card_type``."""
    shared = common.read_prompt(_PACKAGE, "_system.md")
    specific = common.read_prompt(_PACKAGE, f"{card_type}.md")
    schema = json.dumps(MODEL_TYPES[card_type].model_json_schema())
    return f"{shared}\n\n{specific}\n\nReturn JSON matching this schema:\n{schema}"


type PictureProblem = Literal["unreadable", "no_question", "several"]

_PICTURE_PROBLEMS: dict[str, str] = {
    "unreadable": "the question in it can't be read; retake it sharp and whole",
    "no_question": "there is no question in it to make a card of",
    "several": "it holds several questions; say in the topic which one to take",
}
assert set(_PICTURE_PROBLEMS) == set(get_args(PictureProblem.__value__))


class PictureUnusable(Exception):
    """The model turned down the picture a new card was to be made from."""

    def __init__(self, reason: PictureProblem) -> None:
        self.reason: PictureProblem = reason
        super().__init__(f"The picture can't be used: {_PICTURE_PROBLEMS[reason]}.")


def _picture_problem(data: object) -> PictureProblem | None:
    """The reason in a refusal (``{"picture_problem": …}``); None for a card."""
    if not isinstance(data, dict):
        return None
    reason = cast(dict[str, object], data).get("picture_problem")
    if isinstance(reason, str) and reason in _PICTURE_PROBLEMS:
        return cast(PictureProblem, reason)
    return None


def _classify_prompt(target_language: Language | None) -> str:
    """The classifier's system prompt; with a target, it also spots a word to learn."""
    prompt = common.read_prompt(_PACKAGE, "_classify.md")
    if target_language is None:
        return prompt
    # "Chinese(Simplified)" → "Chinese": the script doesn't matter here.
    target = target_language.value.split("(")[0]
    extra = common.read_prompt(_PACKAGE, "_language_item.md").replace(
        "{target}", target
    )
    return f"{prompt}\n\n{extra}"


def _language_item(data: dict[str, object]) -> list[InputIssue]:
    """The ``word_card``/``phrase_card`` issue for the classifier's ``language_item``."""
    item = data.get("language_item")
    if not isinstance(item, dict):
        return []
    fields = cast(dict[str, object], item)
    kind, text = fields.get("kind"), fields.get("text")
    if kind not in ("word", "phrase") or not isinstance(text, str) or not text.strip():
        return []
    return [InputIssue(kind=f"{kind}_card", correction=text.strip())]


def _load_image_prompt() -> str:
    """Load the image generation prompt template."""
    return common.read_prompt(_PACKAGE, "image.md")


# A JSON escape (`\\`, `\n`, `\u00e9`...) or else a lone backslash.
_ESCAPE_OR_LONE = re.compile(r'\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4})|\\')


def _loads(content: str) -> object:
    r"""``json.loads`` that forgives LaTeX backslashes JSON has no escape for.

    Models write `\max\_left` inside a JSON string. A lone backslash is read as
    a literal one, so the formula survives; valid escapes, and so valid JSON,
    pass through unchanged.
    """
    fixed = _ESCAPE_OR_LONE.sub(
        lambda m: m.group(0) if len(m.group(0)) > 1 else "\\\\", content
    )
    return loads_model_json(fixed)


# In LaTeX `\\` before a letter is a line break then plain text, never meant:
# Gemini writes `\\sigma` for `\sigma` (escaping twice once too often).
_DOUBLED = re.compile(r"(?<!\\)\\\\(?=[A-Za-z])")
_MATH = re.compile(r"\\\(.*?\\\)|\\\[.*?\\\]", re.DOTALL)
# Only doubled math delimiters: the whole field was escaped once too often.
_DOUBLED_OPEN = re.compile(r"(?<!\\)\\\\[(\[]")
_SINGLE_OPEN = re.compile(r"(?<!\\)\\[(\[]")
_CODE = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)


def _unescaped(latex: str) -> str:
    return _DOUBLED.sub(r"\\", latex)


def _halved(prose: str) -> str:
    """``prose`` with each backslash pair outside code made one."""
    parts = _CODE.split(prose)
    codes = _CODE.findall(prose)
    out = [parts[0].replace("\\\\", "\\")]
    for code, part in zip(codes, parts[1:], strict=True):
        out += [code, part.replace("\\\\", "\\")]
    return "".join(out)


def _single_escaped(data: object, key: str = "") -> object:
    """``data`` with every formula's doubled command backslashes made single.

    A formula field or symbol is all LaTeX; in prose only the parts between
    math delimiters are, so code (``"\\n"``) keeps its backslashes.
    """
    if isinstance(data, dict):
        return {k: _single_escaped(v, k) for k, v in data.items()}
    if isinstance(data, list):
        return [_single_escaped(v, key) for v in data]
    if not isinstance(data, str):
        return data
    if key in ("latex", "symbol"):
        return _unescaped(data)
    if _DOUBLED_OPEN.search(data) and not _SINGLE_OPEN.search(data):
        data = _halved(data)
    return _MATH.sub(lambda m: _unescaped(m.group(0)), data)


def _without_empty_extras(data: dict[str, object], card_type: CardType) -> dict:
    """``data`` less empty keys its type doesn't have.

    Models sometimes add one (``"latex": ""`` on a concept card, an invented
    ``…_placeholder: null``), and Gemini copies the schema's own
    ``"additionalProperties": false``; one with content is still refused.
    """
    known = MODEL_TYPES[card_type].model_fields
    return {
        key: value
        for key, value in data.items()
        if key in known
        or (value not in (None, "", [], {}) and key != "additionalProperties")
    }


def _strip_json_fences(content: str) -> str:
    """Strip markdown code fences (```json ... ```) from AI response."""
    content = content.strip()
    if content.startswith("```"):
        # Remove opening fence
        first_newline = content.find("\n")
        if first_newline != -1:
            content = content[first_newline + 1 :]
        # Remove closing fence
        if content.endswith("```"):
            content = content[:-3].rstrip()
        elif "\n```" in content:
            content = content[: content.rindex("\n```")]
    return content.strip()


def _rewrite_request(current: StemCard, instruction: str, card_type: CardType) -> str:
    """What to change in ``current``, appended to the topic for a rewrite."""
    data = current.model_dump(mode="json", exclude={"card_type"})
    lines = [
        f"Current {current.card_type} card (JSON):",
        json.dumps(data, ensure_ascii=False, indent=2),
        "",
        "Rewrite this card.",
    ]
    if card_type != current.card_type:
        lines.append(f"Turn it into a {card_type} card.")
    if instruction:
        lines.append(f"Instruction: {instruction}")
    lines.append(
        "Keep whatever the instruction doesn't ask to change, and keep the "
        "card's language unless the instruction asks for another."
    )
    return "\n".join(lines)


@dataclass(frozen=True)
class LatexProblem:
    """A formula the preview couldn't typeset, and MathJax's reason.

    ``message`` is empty for a formula that was never found because it isn't
    closed (unbalanced braces or no closing delimiter): MathJax shows those as
    source without complaint.
    """

    tex: str
    message: str


def _latex_fix_request(current: StemCard, problems: Sequence[LatexProblem]) -> str:
    """Ask for ``current`` back with only the broken formulas fixed."""
    data = current.model_dump(mode="json", exclude={"card_type"})
    lines = [
        f"Current {current.card_type} card (JSON):",
        json.dumps(data, ensure_ascii=False, indent=2),
        "",
        "The card preview (MathJax 3, as in Anki) can't show these formulas:",
    ]
    for problem in problems:
        reason = (
            f"MathJax: {problem.message}"
            if problem.message
            else "not closed: its braces don't balance, or it lacks the "
            "closing \\) or \\]"
        )
        lines.append(f"- `{problem.tex}` ({reason})")
    lines += [
        "",
        (
            "Fix the LaTeX of these formulas so MathJax can typeset them, "
            "keeping what each one says. Change nothing else: the same type, "
            "wording, fields and image_description."
        ),
    ]
    return "\n".join(lines)


def _build_user_message(
    topic: str,
    reference_image: bytes | None,
    reference_image_mime: str,
    rewrite: str = "",
) -> TextMessage:
    """Build the user message, attaching a reference image when supplied.

    A new card from a picture may be refused (``_picture.md``); a rewrite
    starts from a card already made, so it may not.
    """
    # A picture alone is a request: its problem or topic is what to make a card of.
    shown = topic or "(see the attached picture)"
    text = f"Flashcard request:\n\nTopic: {shown}"
    if rewrite:
        text = f"{text}\n\n{rewrite}"
    if reference_image is None:
        return {"role": "user", "content": text}
    if not rewrite:
        text = f"{text}\n\n{common.read_prompt(_PACKAGE, '_picture.md')}"

    b64 = base64.b64encode(reference_image).decode("ascii")
    return {
        "role": "user",
        "content": [
            {"type": "text", "text": text},
            {
                "type": "image_url",
                "image_url": {"url": f"data:{reference_image_mime};base64,{b64}"},
            },
        ],
    }


async def generate_stem_data(
    topic: str,
    text_service: TextGenerationService,
    model: str,
    reasoning_effort: str | None = None,
    reference_image: bytes | None = None,
    reference_image_mime: str = "image/png",
    card_type: CardType | None = None,
    rewrite: str = "",
    target_language: Language | None = None,
) -> StemCard:
    """Generate knowledge card data via LLM.

    The *topic* is the user's natural language question or concept
    (e.g. "What is a derivative?", "请解释平行线的概念", "State Newton's second law").
    The AI automatically determines the card type (concept, formula,
    procedure, or example).

    ``reference_image``, when supplied, is source material for the AI to read
    and solve from (e.g. a photographed textbook problem) — it requires a
    vision-capable text model. It is unrelated to the AI's own
    ``image_description`` output, which requests a generated diagram.

    ``target_language``, the language the learner is learning, lets Auto
    mode's classifier flag a word or phrase of it that a word or phrase card
    teaches better (the card's ``input_issues``).

    :raises PictureUnusable: a new card's picture can't be used (blurred, no
        question in it, several questions and the topic doesn't say which).
    """
    issues: list[InputIssue] = []
    may_refuse = reference_image is not None and not rewrite
    user_message = _build_user_message(
        topic, reference_image, reference_image_mime, rewrite
    )
    if card_type is None:
        classification = await text_service.generate_text(
            model=model,
            messages=[
                {"role": "system", "content": _classify_prompt(target_language)},
                user_message,
            ],
            reasoning_effort=reasoning_effort,
        )
        classification_data = cast(
            dict[str, object], _loads(_strip_json_fences(classification))
        )
        if may_refuse and (reason := _picture_problem(classification_data)):
            raise PictureUnusable(reason)
        card_type = CardType(str(classification_data["card_type"]))
        issues = _language_item(classification_data)
    system_prompt = _load_system_prompt(card_type)

    logger.info(f"Generating a knowledge card for '{topic}'")

    try:
        content = await text_service.generate_text(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                user_message,
            ],
            reasoning_effort=reasoning_effort,
        )
        content = _strip_json_fences(content)

        logger.debug(content)
        logger.info(f"Raw AI response length: {len(content)} characters")

        try:
            data = cast(dict[str, object], _loads(content))
        except json.JSONDecodeError as e:
            logger.exception("Failed to parse JSON response")
            logger.debug(f"Response content: {content[:500]}...")
            raise RuntimeError(f"AI returned invalid JSON: {e}") from e

        if may_refuse and (reason := _picture_problem(data)):
            raise PictureUnusable(reason)
        stem_model = MODEL_TYPES[card_type].model_validate(
            _single_escaped(_without_empty_extras(data, card_type))
        )
        stem_model.input_issues = issues
        logger.success(f"Generated {stem_model.card_type} card for '{topic}'")
        return stem_model

    except PictureUnusable as e:
        logger.info(f"Picture turned down for '{topic}': {e.reason}")
        raise
    except Exception as e:
        logger.error(f"Failed to generate a knowledge card for '{topic}': {e}")
        raise


class StemGenerator:
    """Generator for knowledge card data, with optional image generation."""

    def __init__(
        self,
        text_service: TextGenerationService,
        text_model: str,
        image_service: ImageGenerationService | None = None,
    ) -> None:
        self._text_service = text_service
        self._text_model = text_model
        self._image_service = image_service

    async def generate(
        self,
        topic: str,
        reasoning_effort: str | None = None,
        reference_image: bytes | None = None,
        reference_image_mime: str = "image/png",
        card_type: CardType | None = None,
        target_language: Language | None = None,
    ) -> StemCard:
        """Generate structured knowledge card data via LLM.

        The AI automatically determines the card type and decides
        whether a diagram is needed. ``reasoning_effort`` is forwarded to the
        provider; ``None`` sends none, so the provider's default applies.

        ``reference_image``, when supplied, is source material for the AI to
        solve from (e.g. a photographed problem); it requires a
        vision-capable ``text_model``.
        """
        return await generate_stem_data(
            topic=topic,
            text_service=self._text_service,
            model=self._text_model,
            reasoning_effort=reasoning_effort,
            reference_image=reference_image,
            reference_image_mime=reference_image_mime,
            card_type=card_type,
            target_language=target_language,
        )

    async def rewrite(
        self,
        topic: str,
        current: StemCard,
        instruction: str,
        *,
        card_type: CardType | None = None,
        reasoning_effort: str | None = None,
        reference_image: bytes | None = None,
        reference_image_mime: str = "image/png",
    ) -> StemCard:
        """``current`` rewritten as ``instruction`` asks, as ``card_type``.

        ``topic`` is what the card was generated from, and ``reference_image``
        the picture that came with it. The type stays unless ``card_type``
        names another; the new type's prompt and schema apply.
        """
        card_type = card_type or current.card_type
        return await generate_stem_data(
            topic=topic,
            text_service=self._text_service,
            model=self._text_model,
            reasoning_effort=reasoning_effort,
            reference_image=reference_image,
            reference_image_mime=reference_image_mime,
            card_type=card_type,
            rewrite=_rewrite_request(current, instruction.strip(), card_type),
        )

    async def fix_latex(
        self,
        topic: str,
        current: StemCard,
        problems: Sequence[LatexProblem],
        *,
        reasoning_effort: str | None = None,
        reference_image: bytes | None = None,
        reference_image_mime: str = "image/png",
    ) -> StemCard:
        """``current`` with the formulas in ``problems`` fixed, nothing else.

        The type and the diagram it asks for are kept whatever the model says.
        """
        fixed = await generate_stem_data(
            topic=topic,
            text_service=self._text_service,
            model=self._text_model,
            reasoning_effort=reasoning_effort,
            reference_image=reference_image,
            reference_image_mime=reference_image_mime,
            card_type=current.card_type,
            rewrite=_latex_fix_request(current, problems),
        )
        return fixed.model_copy(update={"image_description": current.image_description})

    async def generate_image(self, description: str) -> bytes:
        """Generate an image from a description.

        Args:
            description: The image_description from the StemCard.

        Returns:
            PNG image bytes.

        Raises:
            RuntimeError: If no image service is configured.
        """
        if self._image_service is None:
            raise RuntimeError(
                "Image generation requested but no image service configured"
            )

        system_prompt = _load_image_prompt()
        prompt = f"{system_prompt}\n\n{description}"

        return await self._image_service.generate_image(prompt=prompt)
