"""Every target language has word, phrase and sentence prompts."""

from collections.abc import Callable

import pytest

from ankinote.collections.phrase.generator import (
    _load_prompt_template as phrase_prompt,
)
from ankinote.collections.sentence.generator import (
    _load_prompt_template as sentence_prompt,
)
from ankinote.collections.word.generator import _load_prompt_template as word_prompt
from ankinote.consts import (
    BETA_TARGET_LANGUAGES,
    RUBY_ANNOTATION_LANGUAGES,
    TARGET_LANGUAGES,
    Language,
)

LOADERS: dict[str, Callable[[Language], str]] = {
    "word": word_prompt,
    "phrase": phrase_prompt,
    "sentence": sentence_prompt,
}


def test_chinese_and_korean_are_targets() -> None:
    assert {Language.CHINESE_S, Language.CHINESE_T, Language.KOREAN} <= set(
        TARGET_LANGUAGES
    )
    assert BETA_TARGET_LANGUAGES <= set(TARGET_LANGUAGES)


@pytest.mark.parametrize("kind", LOADERS)
@pytest.mark.parametrize("target", TARGET_LANGUAGES)
def test_every_target_has_a_prompt(kind: str, target: Language) -> None:
    assert LOADERS[kind](target).strip()


@pytest.mark.parametrize("kind", LOADERS)
def test_both_chinese_scripts_share_one_prompt(kind: str) -> None:
    """The script to write in comes from the request, not the prompt file."""
    load = LOADERS[kind]
    assert load(Language.CHINESE_S) == load(Language.CHINESE_T)
    assert load(Language.CHINESE_S) != load(Language.JAPANESE)


@pytest.mark.parametrize("kind", LOADERS)
def test_chinese_prompts_keep_pinyin_out_of_the_text(kind: str) -> None:
    """Pinyin only in the learned item's pronunciation (docs/roadmap.md, Chinese)."""
    assert "<汉:hàn>" not in LOADERS[kind](Language.CHINESE_S)
    assert Language.CHINESE_S not in RUBY_ANNOTATION_LANGUAGES
    assert Language.CHINESE_T not in RUBY_ANNOTATION_LANGUAGES


@pytest.mark.parametrize("kind", LOADERS)
def test_korean_prompts_use_topik_and_no_ruby(kind: str) -> None:
    prompt = LOADERS[kind](Language.KOREAN)
    # Sentence cards have no difficulty level.
    assert ("TOPIK" in prompt) == (kind != "sentence")
    # Hangul is phonetic: cards show Korean as plain text, never as ruby.
    assert Language.KOREAN not in RUBY_ANNOTATION_LANGUAGES
