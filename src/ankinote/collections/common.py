"""Common utilities for collection modules."""

import asyncio
import functools
import itertools
import json
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from importlib.resources import files
from typing import Annotated, Any, Literal, TypeVar, cast

from loguru import logger
from pydantic import (
    BaseModel,
    BeforeValidator,
    Field,
    ValidationError,
    ValidationInfo,
    field_validator,
)

from ankinote import card_labels, card_theme
from ankinote.card_theme import CardTheme
from ankinote.consts import RUBY_ANNOTATION_LANGUAGES, Language
from ankinote.services.anki import AnkiCollectionClient, TemplateUpsert
from ankinote.services.tts import SpeechSynthesizer


@dataclass(frozen=True)
class MediaGap:
    """Media a card goes without, and why; the card is still made.

    ``not_set_up``: no model for it. ``failed``: the model was asked and
    errored; ``detail`` carries its message.
    """

    kind: Literal["audio", "image"]
    reason: Literal["not_set_up", "failed"]
    detail: str = ""


type IssueKind = Literal[
    "several",
    "typo",
    "corrected",
    "wrong_language",
    "fragment",
    "context_mismatch",
    "word_card",
    "phrase_card",
]


class InputIssue(BaseModel):
    """A problem the model sees in the input of a language card.

    The card still follows the input, except for ``corrected``; the user (or
    the agent) decides. ``kind``: ``several`` (separate items on one line;
    ``parts`` lists them), ``typo`` (sentences: the card keeps the mistake;
    ``correction`` is the whole input fixed), ``corrected`` (words and
    phrases: a misspelling the card was made without; ``correction`` is what
    it was made from),
    ``wrong_language`` (``correction`` is the input in the target language,
    if the model could give it), ``fragment`` (a cut-off sentence),
    ``context_mismatch`` (the context sentence doesn't contain the item).
    On a knowledge card, ``word_card`` / ``phrase_card``: the input only asks
    about a word or phrase of the language being learned, which a word or
    phrase card teaches better; ``correction`` is that word or phrase.
    ``note`` says what's wrong in the learner's native language.
    """

    kind: IssueKind
    note: str = ""
    correction: str | None = None
    parts: list[str] = Field(default_factory=list)

    @field_validator("kind", mode="before")
    @classmethod
    def _lower_kind(cls, value: object) -> object:
        return value.strip().lower() if isinstance(value, str) else value

    @field_validator("note", "parts", mode="before")
    @classmethod
    def _null_is_empty(cls, value: object, info: ValidationInfo) -> object:
        # Models write null for a field that doesn't apply.
        if value is None:
            return [] if info.field_name == "parts" else ""
        return value


# The kinds each card type's ``input_issues.md`` (and ``context.md``) asks
# for: words and phrases share one set, sentences have their own.
WORD_ISSUE_KINDS: frozenset[IssueKind] = frozenset(
    {"corrected", "wrong_language", "several", "context_mismatch"}
)
SENTENCE_ISSUE_KINDS: frozenset[IssueKind] = frozenset(
    {"typo", "several", "fragment", "wrong_language"}
)


def _valid_issues(value: object) -> list[InputIssue]:
    """The issues that parse; a malformed one never fails the card."""
    if isinstance(value, dict):
        value = [value]
    if not isinstance(value, list):
        if value is not None:
            logger.warning(f"Ignoring input issues that aren't a list: {value!r}")
        return []
    issues: list[InputIssue] = []
    for item in cast(list[Any], value):
        try:
            issues.append(InputIssue.model_validate(item))
        except ValidationError as exc:
            logger.warning(f"Ignoring a malformed input issue {item!r}: {exc}")
    return issues


InputIssues = Annotated[list[InputIssue], BeforeValidator(_valid_issues)]
"""A language model's ``input_issues``: lenient, never stored on the note."""


def _item_text(item: object) -> object:
    """An object item as text: its ``phrase``, else its strings joined."""
    if not isinstance(item, dict):
        return item
    fields = cast(dict[str, Any], item)
    if isinstance(fields.get("phrase"), str):
        return fields["phrase"]
    texts = [v for v in fields.values() if isinstance(v, str) and v]
    return ": ".join(texts) if texts else item


def _item_texts(value: object) -> object:
    if not isinstance(value, list):
        return value
    return [_item_text(item) for item in cast(list[Any], value)]


Texts = Annotated[list[str], BeforeValidator(_item_texts)]
"""A list of strings, where a model may wrap an item in an object.

Gemini flash-lite sometimes answers ``{"phrase": …, "translation": …}`` for
a collocation: the phrase is kept, its translation dropped.
"""


def _note_text(item: object) -> object:
    """An object item as text: all its strings joined."""
    if not isinstance(item, dict):
        return item
    texts = [v for v in cast(dict[str, Any], item).values() if isinstance(v, str) and v]
    return ": ".join(texts) if texts else item


def _note_texts(value: object) -> object:
    if not isinstance(value, list):
        return value
    return [_note_text(item) for item in cast(list[Any], value)]


NoteTexts = Annotated[list[str], BeforeValidator(_note_texts)]
"""A list of notes, where a model may wrap one in an object.

Gemini flash-lite answers ``{"phrase": …, "note": …}`` or ``{"item": …,
"note": …}`` for a confusion; every part of it is kept.
"""


def only_kinds(
    issues: list[InputIssue], kinds: frozenset[IssueKind]
) -> list[InputIssue]:
    """The ``issues`` of the ``kinds`` a card type asks for.

    Another kind means something else on this card type (a ``typo`` on a word
    card would say the card kept the mistake), so it is dropped.

    :param issues: what the model reported.
    :param kinds: the kinds the card type's prompt asks for.
    :returns: the issues of those kinds, in order.
    """
    kept = [issue for issue in issues if issue.kind in kinds]
    for issue in issues:
        if issue.kind not in kinds:
            logger.warning(f"Ignoring an input issue this card can't have: {issue}")
    return kept


_CARD_KINDS = ("word_card", "phrase_card")


def input_issues(source: str, cards: Iterable[Any]) -> list[InputIssue]:
    """The problems reported for ``source``, across its cards, each once.

    Suggestions are cleaned up; a ``typo`` or ``corrected`` whose correction
    is the input, a ``word_card`` or ``phrase_card`` without its item, or a
    ``several`` with fewer than two parts says nothing, and is dropped.
    """
    issues: list[InputIssue] = []
    for card in cards:
        for issue in getattr(card.model, "input_issues", []):
            # The item a word or phrase card is for may be the input itself.
            points_to_card = issue.kind in _CARD_KINDS
            correction = (issue.correction or "").strip() or None
            if correction == source.strip() and not points_to_card:
                correction = None
            parts = [part.strip() for part in issue.parts if part.strip()]
            if len(parts) < 2:
                parts = []
            if (
                issue.kind in ("typo", "corrected", *_CARD_KINDS) and correction is None
            ) or (issue.kind == "several" and not parts):
                continue
            cleaned = InputIssue(
                kind=issue.kind,
                note=issue.note.strip(),
                correction=correction,
                parts=parts,
            )
            if cleaned not in issues:
                issues.append(cleaned)
    return issues


@dataclass(frozen=True)
class SavedNotes:
    """What a language card command saved, and what looked wrong with its input."""

    note_ids: list[int]
    issues: list[InputIssue]


def load_card_style(package: str, theme: CardTheme | None = None) -> str:
    """The note type's full CSS: the card theme, then its own rules.

    Args:
        package: The full package path containing card_templates
            (e.g., "ankinote.collections.word").
        theme: The palettes to use; the one saved in settings when omitted.

    Returns:
        The CSS content as a string.
    """
    rules = (
        files(f"{package}.card_templates")
        .joinpath("style.css")
        .read_text(encoding="utf-8")
    )
    return card_theme.compose(rules, theme or card_theme.current_theme())


async def store_card_fonts(anki: AnkiCollectionClient) -> None:
    """Put the card fonts into the collection's media (same name, same data)."""
    for name, data in card_theme.font_files().items():
        await anki.media.store_file(name, data)


def load_template(package: str, filename: str, language: Language | None = None) -> str:
    """Load an HTML template for cards, its labels in the card language.

    Args:
        package: The full package path containing card_templates
            (e.g., "ankinote.collections.word").
        filename: The name of the template file to load
            (e.g., "front.html" or "back.html").
        language: The labels' language; the native language in settings
            when omitted.

    Returns:
        The template content as a string.
    """
    raw = (
        files(f"{package}.card_templates")
        .joinpath(filename)
        .read_text(encoding="utf-8")
    )
    return card_labels.localize(raw, language)


def template_upserts(templates: list[dict[str, str]]) -> list[TemplateUpsert]:
    """Updates for a note type's card templates, as ``card_templates()`` lists them.

    Each one also matches its template under the names it had in other
    languages, so a language change renames the template rather than adding
    a new one (which would create cards).
    """
    return [
        TemplateUpsert(
            name=template["Name"],
            question_format=template["Front"],
            answer_format=template["Back"],
            previous_names=card_labels.known_names(template["Name"]),
        )
        for template in templates
    ]


async def replaces_ankiweb(
    client: AnkiCollectionClient,
    types: Iterable[tuple[str, Sequence[str], list[dict[str, str]]]],
) -> bool:
    """Whether updating these note types (name, fields, card templates) adds a
    field or card template to one built-in Anki already has.

    Anki can't merge that change, so the next sync uploads the whole
    collection over AnkiWeb's: AnkiWeb's latest reviews have to come in first
    (``anki_write_batch(fresh=True)``). Anki Desktop syncs on its own, and a
    new type, styling or template text syncs normally.
    """
    from ankinote.services.anki_direct import DirectCollectionClient

    if not isinstance(client, DirectCollectionClient):
        return False
    for name, fields, templates in types:
        model = await client.models.get(name)
        if model is None:
            continue
        have_fields = {f.name for f in model.fields}
        have_templates = {t.name for t in model.templates}
        if any(f not in have_fields for f in fields) or any(
            u.match(have_templates) is None for u in template_upserts(templates)
        ):
            return True
    return False


def load_prompt_template(
    package: str,
    target_language: Language,
    language_to_filename: dict[Language, str],
) -> str:
    """Load prompt template for the target language.

    Args:
        package: The full package path containing prompts
            (e.g., "ankinote.collections.word").
        target_language: The language being learned.
        language_to_filename: Mapping from Language to prompt filename.

    Returns:
        The prompt template content as a string.

    Raises:
        FileNotFoundError: If no prompt template exists for the language.
    """
    filename = language_to_filename.get(target_language)
    if filename is None:
        raise FileNotFoundError(
            f"No prompt template found for language: {target_language.value}. "
            f"Available languages: {list(language_to_filename.keys())}"
        )

    return files(f"{package}.prompts").joinpath(filename).read_text(encoding="utf-8")


# Type variable for Pydantic model types
T = TypeVar("T", bound=BaseModel)


def create_template_loader(
    package: str,
) -> tuple[
    Callable[..., str],
    Callable[..., str],
]:
    """Create template loader functions for a specific package.

    Args:
        package: The full package path (e.g., "ankinote.collections.word").

    Returns:
        A tuple of (load_card_style, load_template) functions bound to the package.
    """

    def _load_card_style(theme: CardTheme | None = None) -> str:
        return load_card_style(package, theme)

    def _load_template(filename: str, language: Language | None = None) -> str:
        return load_template(package, filename, language)

    return _load_card_style, _load_template


def create_prompt_loader[KT](
    package: str,
    key_to_filename: dict[KT, str],
) -> Callable[[KT], str]:
    """Create a prompt loader function for a specific package.

    Args:
        package: The full package path (e.g., "ankinote.collections.word").
        key_to_filename: Mapping from key (Language, CardType, etc.) to prompt filename.

    Returns:
        A function that loads prompt templates for a given key.
    """

    def _load_prompt(key: KT) -> str:
        filename = key_to_filename.get(key)
        if filename is None:
            raise FileNotFoundError(
                f"No prompt template found for key: {key}. "
                f"Available keys: {list(key_to_filename.keys())}"
            )

        return read_prompt(package, filename)

    return _load_prompt


@functools.cache
def read_prompt(package: str, filename: str) -> str:
    """The text of ``<package>.prompts/<filename>``, read once per process.

    :raises FileNotFoundError: there is no such prompt.
    """
    return files(f"{package}.prompts").joinpath(filename).read_text(encoding="utf-8")


def with_input_issues(package: str, system_prompt: str) -> str:
    """Ask the model to report problems with the input (``input_issues``).

    The rules are ``<package>.prompts/input_issues.md``, appended to the
    system prompt (before any context rules).
    """
    return f"{system_prompt}\n\n{read_prompt(package, 'input_issues.md')}"


def with_as_typed(user_message: str, as_typed: bool) -> str:
    """Tell the model the input is spelled as meant: no ``corrected`` card.

    For a word or phrase the user keeps after the model corrected it.
    """
    if not as_typed:
        return user_message
    return (
        f"{user_message}\n"
        "Spelling: as typed. The learner confirmed this spelling; make the "
        "card for it exactly, without correcting it."
    )


@dataclass(frozen=True)
class ChosenSense:
    """A sense the learner chose for a word or phrase card.

    ``gloss`` names it (a short translation, or a few words the learner
    typed); ``part_of_speech`` is a word's, ``None`` for a phrase or a sense
    the learner added, whose part of speech the model decides.
    """

    gloss: str
    part_of_speech: str | None = None


def with_senses(
    package: str,
    system_prompt: str,
    user_message: str,
    senses: Sequence[ChosenSense] | None,
    *,
    rules: str = "senses.md",
) -> tuple[str, str]:
    """Add the senses the learner chose, and the rules for them, to a prompt.

    The rules are ``<package>.prompts/<rules>``, appended to the system
    prompt; the senses go on a last ``Senses:`` block of the user message,
    one line each (``- noun: 梦``).

    :param senses: ``None`` or empty leaves both parts exactly as they are.
    """
    if not senses:
        return system_prompt, user_message
    lines = [
        f"- {sense.part_of_speech}: {sense.gloss}"
        if sense.part_of_speech
        else f"- {sense.gloss}"
        for sense in senses
    ]
    text = read_prompt(package, rules)
    block = "\n".join(lines)
    return f"{system_prompt}\n\n{text}", f"{user_message}\nSenses:\n{block}"


def with_context(
    package: str,
    system_prompt: str,
    user_message: str,
    context: str | None,
    *,
    rules: str = "context.md",
) -> tuple[str, str]:
    """Add the sentence an item came from, and the rules for it, to a prompt.

    The rules are ``<package>.prompts/<rules>``, appended to the system
    prompt; the sentence goes on a last ``Context:`` line of the user message.

    :param context: the text the learner met the item in; ``None`` or blank
        leaves both parts exactly as they are.
    :param rules: the rules' file under ``prompts``.
    :returns: the system prompt and the user message.
    """
    context = (context or "").strip()
    if not context:
        return system_prompt, user_message
    text = read_prompt(package, rules)
    return f"{system_prompt}\n\n{text}", f"{user_message}\nContext: {context}"


# A line holding `"key": "value,` whose string never closes: the closing quote
# left out before the comma (DeepSeek, e.g. `"pronunciation": "/wɛnt/,`).
_UNCLOSED_STRING_LINE = re.compile(
    r'^(\s*"[^"\n]*"\s*:\s*"[^"\n]*),[ \t]*$', re.MULTILINE
)
# The last item of a list on its own line, its string never closed before the
# `]` on the next line (DeepSeek: `"…“成为学习”。` ending in a Chinese quote).
_UNCLOSED_LAST_ITEM = re.compile(r'^(\s*"[^"\n]*)\n(\s*\])', re.MULTILINE)
_ESCAPED_APOSTROPHE = re.compile(r"(?<!\\)((?:\\\\)*)\\'")
# A list item starting with a reading annotation whose opening quote, or both
# quotes, were left out (DeepSeek, Japanese: `["…", <待:ま>ち"]`,
# `["…", <割:わ>り<箸:ばし>, …]`); no JSON value starts with `<`.
_UNQUOTED_ANNOTATED_ITEM = re.compile(r'([\[,]\s*)(<[^"\[\],\n]*?)(\s*[\],])')
_UNOPENED_ANNOTATED_ITEM = re.compile(r"([\[,]\s*)<")
# A key opening its line with a list dash or without its quotes (Gemini
# flash-lite, Chinese: `- "core_meaning": {`, `core_meaning: {`); a JSON
# string can't span lines, so such a line is always a key.
_BROKEN_KEY_LINE = re.compile(r'^(\s*)(?:-\s*"(\w+)"|(\w+))\s*:', re.MULTILINE)
# An ASCII quote used as a Chinese one inside a string, unescaped (qwen,
# Chinese STEM cards: `把"记住"了`, `"落在 [0,1]"的`): one side touches
# Chinese text and the other can't be a string's edge. An opening quote
# follows space, `,`, `:`, `[` or `{`; a closing one is followed by space,
# `,`, `:`, `]` or `}`.
_CJK = r"\u3000-\u303f\u3400-\u9fff\uff00-\uffef"
_NOT_BEFORE_OPENING = r'[^\s,:\[{"\\]'
_NOT_AFTER_CLOSING = r'[^\s,:\]}"]'
_INNER_QUOTE = re.compile(
    rf'(?<=[{_CJK}])"(?={_NOT_AFTER_CLOSING})'
    rf'|(?<={_NOT_BEFORE_OPENING})"(?=[{_CJK}])'
)


def _chinese_quotes(text: str) -> str:
    """Turn inner ASCII quotes into “ and ”, taking turns."""
    turn = itertools.count()
    return _INNER_QUOTE.sub(lambda _: "”" if next(turn) % 2 else "“", text)


def loads_model_json(text: str) -> object:
    """``json.loads`` for a model's answer that forgives a string missing its quote.

    Valid JSON is parsed as is. Only when that fails is a closing quote put
    before the comma of each line whose string runs to the line end; JSON
    strings can't hold a raw newline, so no such line is valid. Anything still
    broken raises the first error.
    """
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        repaired = _UNCLOSED_STRING_LINE.sub(r'\1",', text)
        repaired = _UNCLOSED_LAST_ITEM.sub(r'\1"\n\2', repaired)
        # An apostrophe escaped as in JavaScript (Gemini: one\'s); JSON has
        # no \' escape. A backslash escaped itself (\\') is left alone.
        repaired = _ESCAPED_APOSTROPHE.sub(r"\1'", repaired)
        repaired = _UNQUOTED_ANNOTATED_ITEM.sub(r'\1"\2"\3', repaired)
        repaired = _UNOPENED_ANNOTATED_ITEM.sub(r'\1"<', repaired)
        repaired = _BROKEN_KEY_LINE.sub(lambda m: f'{m[1]}"{m[2] or m[3]}":', repaired)
        repaired = _chinese_quotes(repaired)
        if repaired == text:
            raise
        try:
            return json.loads(repaired)
        except json.JSONDecodeError:
            raise exc from None


_ANGLED_PHONETIC_PATTERN = re.compile(r"<([^:<>]+):([^<>]+)>")  # <汉:hàn>
_INLINE_PHONETIC_PATTERN = re.compile(r"([一-龯々ヶヵ]+)<([^:>]+)>")  # 漢<かん>
# A reading with nothing over it (<:こ>の, <:>), as DeepSeek sometimes
# writes: the reading's kana stand alone.
_EMPTY_BASE_PATTERN = re.compile(r"<:([^:<>]*)>")


def strip_phonetic_annotations(text: str) -> str:
    """Strip angled-style phonetic annotations to get plain text (e.g., for TTS).

    Examples:
      - Japanese:  <食:た>べる  →  食べる
      - Chinese:   <汉:hàn><字:zì>  →  汉字
      - Bopomofo:  <你:ㄋㄧˇ>  →  你

    Args:
        text: Text containing angled-style phonetic annotations.

    Returns:
        Plain text with all phonetic annotations and brackets removed.
    """
    text = _INLINE_PHONETIC_PATTERN.sub(r"\1", text)
    text = _EMPTY_BASE_PATTERN.sub(r"\1", text)
    return _ANGLED_PHONETIC_PATTERN.sub(r"\1", text)


# One unit of annotated text: an annotation (its base in group 1) or a character.
_ANNOTATED_UNIT = re.compile(r"<([^:<>]+):[^<>]+>|.", re.DOTALL)


def annotated_phrase(sentence: str, phrase: str) -> str:
    """``phrase`` as ``sentence`` writes it, readings included.

    A highlight found as written comes back unchanged. One written without
    the sentence's readings (Claude Haiku: "食べました" in
    "<朝:あさ>ごはんを<食:た>べました。") comes back as the matching stretch
    of the sentence, so its words are still marked. When its text isn't in
    the sentence, or would cut an annotation in two, ``phrase`` comes back.
    """
    target = strip_phonetic_annotations(phrase)
    if phrase in sentence or not target:
        return phrase
    units = [
        (m.group(0), m.group(1) or m.group(0))
        for m in _ANNOTATED_UNIT.finditer(sentence)
    ]
    start = "".join(text for _, text in units).find(target)
    if start < 0:
        return phrase
    end, pos, found = start + len(target), 0, []
    for raw, text in units:
        after = pos + len(text)
        if start <= pos and after <= end:
            found.append(raw)
        elif pos < end and after > start:
            return phrase
        pos = after
    return "".join(found)


_IDEOGRAPH = re.compile(r"[㐀-鿿豈-﫿々〆ヶ]")


def annotated_as_typed(typed: str, annotated: str) -> str:
    """``annotated`` when its text is ``typed`` with readings added, else
    ``typed`` with the readings ``annotated`` gives the same kanji, in order.

    For a sentence card, whose sentence is the input as typed: DeepSeek
    wrote 私 for あなた or 此処 for ここ, or dropped a word, on about 1
    Japanese sentence card in 10 (docs/roadmap.md, Japanese).
    """
    if re.sub("[<>]", "", strip_phonetic_annotations(annotated)) == typed:
        return annotated
    parts, pos = [], 0
    for m in _ANGLED_PHONETIC_PATTERN.finditer(annotated):
        base = m.group(1)
        found = typed.find(base, pos) if _IDEOGRAPH.search(base) else -1
        if found >= 0:
            parts += [typed[pos:found], m.group(0)]
            pos = found + len(base)
    return "".join(parts) + typed[pos:]


def _ruby(match: re.Match[str]) -> str:
    """A ruby tag for an annotation; one over kana alone (<サイン:さいん>)
    only repeats the word, so the text shows without it."""
    base, reading = match.groups()
    if not _IDEOGRAPH.search(base):
        return base
    return f"<ruby>{base}<rt>{reading}</rt></ruby>"


# An HTML tag, or a bracket that belongs to none.
_TAG_OR_BRACKET = re.compile(r"(<[A-Za-z/][^<>]*>)|[<>]")


def convert_to_html_ruby(text: str) -> str:
    """Convert angled-style phonetic annotations to HTML ruby tags.

    Brackets left over once the annotations are converted are dropped: models
    wrap words without a reading in them (<やってしまいました>), which a
    browser takes for a tag and hides. Tags already in the text stay.
    """
    text = _INLINE_PHONETIC_PATTERN.sub(r"<ruby>\1<rt>\2</rt></ruby>", text)
    text = _EMPTY_BASE_PATTERN.sub(r"\1", text)
    text = _ANGLED_PHONETIC_PATTERN.sub(_ruby, text)
    return _TAG_OR_BRACKET.sub(lambda m: m.group(1) or "", text)


async def synthesize_all(
    tts: SpeechSynthesizer | None, texts: list[str], target_lang: Language
) -> tuple[list[bytes], list[MediaGap]]:
    """Audio for every text, or none and the gap that says why.

    All or nothing: a card with half its audio has example buttons that play
    nothing, which is worse than no buttons.
    """
    if tts is None:
        return [], [MediaGap("audio", "not_set_up")]
    if target_lang in RUBY_ANNOTATION_LANGUAGES:
        texts = [strip_phonetic_annotations(text) for text in texts]
    results = await asyncio.gather(
        *(tts.synthesize(text) for text in texts), return_exceptions=True
    )
    for result in results:
        if isinstance(result, BaseException):
            if not isinstance(result, Exception):
                raise result
            logger.warning(f"Speech failed, card made without audio: {result}")
            return [], [MediaGap("audio", "failed", str(result))]
    return cast(list[bytes], results), []


class AudioUnavailable(Exception):
    """An edit needs new audio that can't be made; the card is left as it was.

    ``reason`` is ``not_set_up`` (no speech model) or ``failed``.
    """

    def __init__(
        self, reason: Literal["not_set_up", "failed"], detail: str = ""
    ) -> None:
        super().__init__(detail or reason)
        self.reason = reason
        self.detail = detail


async def respeak(
    tts: SpeechSynthesizer | None,
    clips: dict[str, bytes],
    texts: list[str],
    target_lang: Language,
) -> list[bytes]:
    """Audio for ``texts``, reusing ``clips`` (by text) and making only the rest.

    Raises:
        AudioUnavailable: a text has no clip and none can be made. An edited
            card never silently loses the audio it had.
    """
    missing = [text for text in dict.fromkeys(texts) if text not in clips]
    if missing:
        if tts is None:
            raise AudioUnavailable("not_set_up")
        made, gaps = await synthesize_all(tts, missing, target_lang)
        if gaps:
            raise AudioUnavailable("failed", gaps[0].detail)
        clips = {**clips, **dict(zip(missing, made, strict=True))}
    return [clips[text] for text in texts]
