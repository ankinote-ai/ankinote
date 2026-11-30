"""Language choices and pair rules."""

import pytest

from ankinote.consts import (
    MONOLINGUAL_TARGETS,
    NATIVE_LANGUAGES,
    TARGET_LANGUAGES,
    VARIETIES,
    Language,
    is_monolingual,
    language_pair_error,
    target_language_line,
)


def test_every_real_language_can_be_native() -> None:
    assert Language.OTHER not in NATIVE_LANGUAGES
    assert set(NATIVE_LANGUAGES) == set(Language) - {Language.OTHER}


@pytest.mark.parametrize("target", TARGET_LANGUAGES)
def test_any_other_native_pairs_with_a_target(target: Language) -> None:
    chinese = {Language.CHINESE_S, Language.CHINESE_T}
    for native in NATIVE_LANGUAGES:
        if native != target and {native, target} != chinese:
            assert language_pair_error(native, target) is None


@pytest.mark.parametrize(
    ("native", "target", "code"),
    [
        # Only targets with monolingual cards can be learned in themselves.
        (Language.JAPANESE, Language.JAPANESE, "same_language"),
        (Language.CHINESE_S, Language.CHINESE_S, "same_language"),
        # Simplified and Traditional are distinct natives but one language.
        (Language.CHINESE_T, Language.CHINESE_S, "same_language"),
        (Language.CHINESE_S, Language.CHINESE_T, "same_language"),
        (Language.OTHER, Language.ENGLISH, "not_native"),
        (Language.ENGLISH, Language.OTHER, "not_target"),
    ],
)
def test_invalid_pairs(native: Language, target: Language, code: str) -> None:
    assert language_pair_error(native, target) == code


def test_english_is_the_only_monolingual_target_so_far() -> None:
    assert MONOLINGUAL_TARGETS == {Language.ENGLISH}
    assert MONOLINGUAL_TARGETS <= set(TARGET_LANGUAGES)


def test_a_monolingual_target_can_be_learned_in_itself() -> None:
    assert language_pair_error(Language.ENGLISH, Language.ENGLISH) is None


@pytest.mark.parametrize(
    ("native", "target", "expected"),
    [
        (Language.ENGLISH, Language.ENGLISH, True),
        (Language.CHINESE_S, Language.ENGLISH, False),
        (Language.ENGLISH, Language.FRENCH, False),
        # Not (yet) in MONOLINGUAL_TARGETS.
        (Language.JAPANESE, Language.JAPANESE, False),
        (Language.CHINESE_T, Language.CHINESE_S, False),
    ],
)
def test_is_monolingual(native: Language, target: Language, expected: bool) -> None:
    assert is_monolingual(native, target) is expected


def test_monolingual_follows_the_list_not_english(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Adding a language is one list entry: nothing else checks for English."""
    from ankinote import consts

    monkeypatch.setattr(consts, "MONOLINGUAL_TARGETS", frozenset({Language.FRENCH}))

    assert consts.is_monolingual(Language.FRENCH, Language.FRENCH)
    assert not consts.is_monolingual(Language.ENGLISH, Language.ENGLISH)
    assert consts.language_pair_error(Language.FRENCH, Language.FRENCH) is None
    assert (
        consts.language_pair_error(Language.ENGLISH, Language.ENGLISH)
        == "same_language"
    )


def test_every_target_language_has_one_variety() -> None:
    assert set(VARIETIES) == set(TARGET_LANGUAGES)
    assert len({v.tag for v in VARIETIES.values()}) == len(VARIETIES)


def test_english_is_american_and_spanish_latin_american() -> None:
    assert VARIETIES[Language.ENGLISH].tag == "en-US"
    assert VARIETIES[Language.SPANISH].tag == "es-419"


@pytest.mark.parametrize(
    ("target", "line"),
    [
        (Language.ENGLISH, "Target language: English (US)"),
        (Language.SPANISH, "Target language: Spanish (Latin America)"),
        (Language.CHINESE_T, "Target language: Chinese(Traditional)"),
        (Language.JAPANESE, "Target language: Japanese"),
        (Language.KOREAN, "Target language: Korean"),
    ],
)
def test_target_language_line_names_a_variety_only_where_there_is_one(
    target: Language, line: str
) -> None:
    assert target_language_line(target) == line
