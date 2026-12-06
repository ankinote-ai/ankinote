"""Language choices and pair rules."""

import pytest

from ankinote.consts import (
    LANGUAGE_PAIRS,
    MONOLINGUAL_TARGETS,
    NATIVE_NOTES,
    SENTENCE_NOTES,
    TARGET_LANGUAGES,
    VARIETIES,
    Language,
    is_monolingual,
    language_pair_error,
    native_languages,
    native_note_line,
    offered_targets,
    phrase_note_line,
    sentence_note_line,
    target_language_line,
)

EN = Language.ENGLISH


def test_only_checked_pairs_are_offered() -> None:
    """English, French, German, Spanish, Japanese, Chinese and Korean are
    learned by the natives their cards were checked with (2026-12-01,
    2026-12-03, 2026-12-04, 2026-12-06); Chinese in Simplified only."""
    FR, DE, ES = Language.FRENCH, Language.GERMAN, Language.SPANISH
    JA, KO, ZH = Language.JAPANESE, Language.KOREAN, Language.CHINESE_S
    assert LANGUAGE_PAIRS == {
        EN: (EN, FR, DE, ES, JA, ZH, KO),
        Language.CHINESE_S: (EN, FR, DE, ES, JA, KO),
        Language.CHINESE_T: (EN, FR, DE, ES, JA, KO),
        JA: (EN, ES),
        KO: (EN, ES, ZH),
        ES: (EN,),
    }
    assert offered_targets() == (EN, FR, ES, DE, JA, ZH, KO)
    assert native_languages() == tuple(LANGUAGE_PAIRS)


def test_every_offered_pair_is_allowed() -> None:
    for native, targets in LANGUAGE_PAIRS.items():
        for target in targets:
            assert language_pair_error(native, target) is None


def test_offered_targets_have_prompts_and_self_pairs_are_monolingual() -> None:
    for native, targets in LANGUAGE_PAIRS.items():
        assert native is not Language.OTHER
        assert set(targets) <= set(TARGET_LANGUAGES)
        if native in targets:
            assert native in MONOLINGUAL_TARGETS


@pytest.mark.parametrize(
    ("native", "target"),
    [
        # A pair saved before these were taken out is refused, not kept.
        (Language.GERMAN, EN),
        (Language.FRENCH, EN),
    ],
)
def test_languages_taken_out_are_no_native(native: Language, target: Language) -> None:
    assert language_pair_error(native, target) == "not_native"


@pytest.mark.parametrize(
    ("native", "target"),
    [
        (Language.SPANISH, Language.KOREAN),
        (Language.JAPANESE, Language.KOREAN),
        (Language.SPANISH, Language.GERMAN),
        (Language.KOREAN, Language.JAPANESE),
        (Language.SPANISH, Language.JAPANESE),
        (Language.SPANISH, Language.FRENCH),
        (Language.JAPANESE, Language.FRENCH),
        (Language.JAPANESE, Language.CHINESE_S),
        (Language.SPANISH, Language.CHINESE_S),
        # Traditional waits for demand (docs/roadmap.md, Chinese).
        (EN, Language.CHINESE_T),
    ],
)
def test_targets_not_offered_for_the_native_are_refused(
    native: Language, target: Language
) -> None:
    assert language_pair_error(native, target) == "not_target"


def test_a_pair_follows_the_table(monkeypatch: pytest.MonkeyPatch) -> None:
    """Adding a pair back is one entry."""
    from ankinote import consts

    monkeypatch.setitem(
        consts.LANGUAGE_PAIRS, Language.SPANISH, (EN, Language.JAPANESE)
    )

    assert language_pair_error(Language.SPANISH, Language.JAPANESE) is None
    assert language_pair_error(Language.KOREAN, Language.JAPANESE) == "not_target"
    assert offered_targets() == (
        EN,
        Language.FRENCH,
        Language.SPANISH,
        Language.GERMAN,
        Language.JAPANESE,
        Language.CHINESE_S,
        Language.KOREAN,
    )


@pytest.mark.parametrize(
    ("native", "target", "code"),
    [
        # Only targets with monolingual cards can be learned in themselves.
        (Language.JAPANESE, Language.JAPANESE, "same_language"),
        (Language.SPANISH, Language.SPANISH, "same_language"),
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


def _bilingual_pairs() -> set[tuple[Language, Language]]:
    return {
        (native, target)
        for native, targets in LANGUAGE_PAIRS.items()
        for target in targets
        if target != native
    }


def test_every_bilingual_pair_offered_has_a_note() -> None:
    for native, target in _bilingual_pairs():
        assert native in NATIVE_NOTES[target]


@pytest.mark.parametrize(
    ("native", "target", "mark"),
    [
        (Language.CHINESE_S, EN, "'、'"),
        (Language.CHINESE_T, EN, "'、'"),
        (Language.JAPANESE, EN, "'、'"),
        (Language.SPANISH, EN, "', '"),
        (EN, Language.SPANISH, "', '"),
        (Language.CHINESE_S, Language.SPANISH, "'、'"),
        (Language.JAPANESE, Language.SPANISH, "'、'"),
        (Language.KOREAN, Language.SPANISH, "', '"),
        (Language.KOREAN, EN, "', '"),
        (EN, Language.FRENCH, "', '"),
        (Language.CHINESE_S, Language.FRENCH, "'、'"),
    ],
)
def test_a_note_names_its_list_mark(
    native: Language, target: Language, mark: str
) -> None:
    line = native_note_line(native, target)
    assert line is not None
    assert line.startswith(f"Native-language note ({native.value}): ")
    assert line.endswith(f"List mark for close translations: {mark}.")


def test_a_note_follows_the_target_language() -> None:
    """Japanese false friends are loanwords either way, but "most English
    words have none" is only true of English."""
    to_english = native_note_line(Language.JAPANESE, EN)
    to_spanish = native_note_line(Language.JAPANESE, Language.SPANISH)
    assert to_english is not None and to_spanish is not None
    assert "most English words have none" in to_english
    assert "Most Spanish words have none" in to_spanish
    assert "never an English word" in to_spanish
    korean = native_note_line(Language.KOREAN, Language.SPANISH)
    assert korean is not None and "Hangul word" in korean
    to_french = native_note_line(EN, Language.FRENCH)
    assert to_french is not None and "English sentences" in to_french


def test_a_native_language_without_a_note_gets_no_line() -> None:
    assert native_note_line(Language.GERMAN, EN) is None
    assert native_note_line(Language.GERMAN, Language.SPANISH) is None


def test_every_bilingual_pair_offered_has_a_sentence_note() -> None:
    for native, target in _bilingual_pairs():
        assert native in SENTENCE_NOTES[target]


def test_a_sentence_note_line_names_its_native_language() -> None:
    line = sentence_note_line(Language.JAPANESE, EN)
    assert line is not None
    assert line.startswith("Native-language note (Japanese): Japanese puts the verb")
    korean = sentence_note_line(Language.KOREAN, EN)
    assert korean is not None
    assert korean.startswith("Native-language note (Korean): Korean puts the verb")
    assert sentence_note_line(Language.GERMAN, EN) is None


@pytest.mark.parametrize(
    ("native", "mark"),
    [
        (Language.CHINESE_S, "'、'"),
        (Language.JAPANESE, "'、'"),
        (Language.SPANISH, "', '"),
        (EN, "', '"),
    ],
)
def test_the_phrase_note_line_names_only_the_list_mark(
    native: Language, mark: str
) -> None:
    # Phrase cards: the word notes' false-friend sentences stay off them.
    assert phrase_note_line(native, Language.SPANISH) == (
        f"Native-language note ({native.value}): "
        f"List mark for close translations: {mark}."
    )
    assert phrase_note_line(Language.GERMAN, Language.SPANISH) is None


@pytest.mark.parametrize("native", [Language.CHINESE_S, Language.CHINESE_T])
def test_chinese_speakers_of_japanese_are_told_to_write_chinese(native: Language):
    """DeepSeek wrote about a third of their phrase cards' confusions in
    Japanese, kanji making the two look alike (docs/roadmap.md, Japanese)."""
    line = phrase_note_line(native, Language.JAPANESE)

    assert line is not None
    assert "Chinese sentences" in line
    assert line.endswith("List mark for close translations: '、'.")
    assert phrase_note_line(Language.ENGLISH, Language.JAPANESE) == (
        "Native-language note (English): List mark for close translations: ', '."
    )
