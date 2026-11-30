from dataclasses import dataclass
from enum import StrEnum
from typing import Literal


class Language(StrEnum):
    """Supported languages for translations and definitions."""

    ENGLISH = "English"
    CHINESE_S = "Chinese(Simplified)"
    CHINESE_T = "Chinese(Traditional)"
    JAPANESE = "Japanese"
    FRENCH = "French"
    SPANISH = "Spanish"
    GERMAN = "German"
    KOREAN = "Korean"
    OTHER = "other"


# Targets whose prompts annotate characters with readings (<字:reading>), so
# cards render that text as ruby. Korean isn't one: Hangul reads as written,
# and its hanja go into the memory hook instead.
RUBY_ANNOTATION_LANGUAGES = {
    Language.JAPANESE,
    Language.CHINESE_S,
    Language.CHINESE_T,
}

# Languages selectable as the "target" (language being learned): every
# collection's prompt templates must cover each of these. Keep in sync with
# the `_LANGUAGE_TO_FILENAME` maps in collections/{word,sentence,phrase}/generator.py
# and give each a variety in `VARIETIES` (tests check both).
TARGET_LANGUAGES = (
    Language.ENGLISH,
    Language.FRENCH,
    Language.SPANISH,
    Language.GERMAN,
    Language.JAPANESE,
    Language.CHINESE_S,
    Language.CHINESE_T,
    Language.KOREAN,
)


@dataclass(frozen=True)
class Variety:
    """Which variety of a target language its cards teach.

    :param region: what prompts put in brackets after the language, e.g.
        "US" for "English (US)"; ``None`` when there is no variety to choose
        (Chinese is Simplified or Traditional; Japanese, Korean), so prompts
        name none.
    :param tag: its BCP 47 language tag, e.g. "en-US"; speech maps it to
        each provider's own locale.
    """

    region: str | None
    tag: str


# The one place that says which variety each target language is: prompts and
# speech both read it. Another variety (British English, Spain's Spanish)
# would be a target language of its own, not a parameter, so saved settings
# and notes keep their plain "English", "Spanish".
VARIETIES: dict[Language, Variety] = {
    Language.ENGLISH: Variety("US", "en-US"),
    Language.FRENCH: Variety("France", "fr-FR"),
    Language.SPANISH: Variety("Latin America", "es-419"),
    Language.GERMAN: Variety("Germany", "de-DE"),
    Language.JAPANESE: Variety(None, "ja-JP"),
    Language.CHINESE_S: Variety(None, "zh-CN"),
    Language.CHINESE_T: Variety(None, "zh-TW"),
    Language.KOREAN: Variety(None, "ko-KR"),
}


def variety_label(target: Language) -> str | None:
    """The language with its variety, e.g. "English (US)"; ``None`` when it
    has no variety to name."""
    region = VARIETIES[target].region
    return f"{target.value} ({region})" if region else None


def target_language_line(target: Language) -> str:
    """The user-message line naming the target language and its variety."""
    return f"Target language: {variety_label(target) or target.value}"


# Languages selectable as "native" (the one cards explain in).
NATIVE_LANGUAGES = tuple(lang for lang in Language if lang is not Language.OTHER)

# Targets shown as beta until a competent reader has reviewed sample output
# (docs/plans/v1.md, Phase 2). Only members of TARGET_LANGUAGES
# are offered.
BETA_TARGET_LANGUAGES = frozenset({Language.KOREAN})

# Targets a learner can also learn in that same language (English → English
# cards): definitions in simple target-language text instead of a
# translation. Word and phrase cards only; sentence cards translate. Adding a
# language here needs its monolingual word and phrase prompts
# (collections/{word,phrase}/prompts/monolingual/). Read it through
# ``is_monolingual`` or ``consts.MONOLINGUAL_TARGETS`` at call time.
MONOLINGUAL_TARGETS: frozenset[Language] = frozenset({Language.ENGLISH})

_CHINESE = frozenset({Language.CHINESE_S, Language.CHINESE_T})

type PairError = Literal["not_native", "not_target", "same_language"]


def is_monolingual(native: Language, target: Language) -> bool:
    """Whether ``native`` → ``target`` makes cards in the target language itself."""
    return native == target and target in MONOLINGUAL_TARGETS


def language_pair_error(native: Language, target: Language) -> PairError | None:
    """Why ``native`` can't learn ``target``, or None if it can.

    Simplified and Traditional Chinese are distinct natives, but one language
    to learn: a reader of either doesn't learn the other here. A monolingual
    pair (``is_monolingual``) is allowed.
    """
    if native not in NATIVE_LANGUAGES:
        return "not_native"
    if is_monolingual(native, target):
        return None
    if native == target or {native, target} <= _CHINESE:
        return "same_language"
    if target not in TARGET_LANGUAGES:
        return "not_target"
    return None
