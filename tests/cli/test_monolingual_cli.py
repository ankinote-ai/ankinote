"""Monolingual pairs on the CLI (#4): words and phrases yes, sentences no.

Contract: docs/plans/monolingual-cards.md.
"""

import pytest
from click.testing import CliRunner

from ankinote.consts import Language
from ankinote.settings import DefaultsConfig, Settings, save_settings

ENGLISH = ["--native", "English", "--target", "English"]


def _module(name: str):
    from ankinote.cli import phrase, sentence, word

    return {"word": word, "phrase": phrase, "sentence": sentence}[name]


def _save_languages(native: str, target: str) -> None:
    defaults = DefaultsConfig(native_language=native, target_language=target)
    save_settings(Settings(defaults=defaults))


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("word", ["add", "ubiquitous"]),
        ("phrase", ["add", "come across"]),
        ("word", ["batch", "--file", "-"]),
        ("phrase", ["batch", "--file", "-"]),
    ],
)
def test_words_and_phrases_accept_english_for_english(capture_options, name, args):
    module = _module(name)
    captured = capture_options(module)

    result = CliRunner().invoke(
        getattr(module, name), [*args, *ENGLISH], input="reluctant\n"
    )

    assert result.exit_code == 0, result.output
    assert captured["options"].native_language == Language.ENGLISH
    assert captured["options"].target_language == Language.ENGLISH


@pytest.mark.parametrize("name", ["word", "phrase"])
def test_a_saved_english_pair_is_used(capture_options, name):
    _save_languages("English", "English")
    module = _module(name)
    captured = capture_options(module)

    result = CliRunner().invoke(getattr(module, name), ["add", "get along with"])

    assert result.exit_code == 0, result.output
    assert captured["options"].native_language == Language.ENGLISH
    assert captured["options"].target_language == Language.ENGLISH


@pytest.mark.parametrize(
    "args",
    [["add", "I ran out of milk.", *ENGLISH], ["batch", "--file", "-", *ENGLISH]],
)
def test_sentences_refuse_english_for_english(capture_options, args):
    from ankinote.cli import sentence

    captured = capture_options(sentence)

    result = CliRunner().invoke(sentence.sentence, args, input="I ran out of milk.\n")

    assert result.exit_code == 2, result.output
    assert "Sentence cards" in result.output
    assert "--native" in result.output
    assert result.exception is None or isinstance(result.exception, SystemExit)
    assert captured["items"] == []


def test_sentences_refuse_a_saved_english_pair(capture_options):
    from ankinote.cli import sentence

    _save_languages("English", "English")
    captured = capture_options(sentence)

    result = CliRunner().invoke(sentence.sentence, ["add", "I ran out of milk."])

    assert result.exit_code == 2, result.output
    assert "Sentence cards" in result.output
    assert captured["items"] == []


def test_sentences_still_work_with_another_card_language(capture_options):
    from ankinote.cli import sentence

    captured = capture_options(sentence)

    result = CliRunner().invoke(
        sentence.sentence,
        ["add", "I ran out of milk.", "--native", "Japanese", "--target", "English"],
    )

    assert result.exit_code == 0, result.output
    assert captured["items"] == ["I ran out of milk."]


@pytest.mark.parametrize("name", ["word", "phrase", "sentence"])
def test_japanese_for_japanese_is_still_refused(capture_options, name):
    module = _module(name)
    captured = capture_options(module)

    result = CliRunner().invoke(
        getattr(module, name),
        ["add", "neko", "--native", "Japanese", "--target", "Japanese"],
    )

    assert result.exit_code == 2, result.output
    # Japanese is a target for other natives, but no monolingual cards.
    assert "Japanese is your native language" in result.output
    assert captured["items"] == []
