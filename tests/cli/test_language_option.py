"""--native/--target default to the languages saved in settings."""

import pytest
from click.testing import CliRunner

from ankinote.consts import Language
from ankinote.settings import DefaultsConfig, Settings, save_settings

COMMANDS = [
    ("word", ["add", "neko"]),
    ("phrase", ["add", "neko ni koban"]),
    ("sentence", ["add", "neko ga suki desu"]),
]


def _save_languages(native: str, target: str) -> None:
    defaults = DefaultsConfig(native_language=native, target_language=target)
    save_settings(Settings(defaults=defaults))


def _invoke(name: str, args: list[str]):
    from ankinote.cli import phrase, sentence, word

    module = {"word": word, "phrase": phrase, "sentence": sentence}[name]
    return module, getattr(module, name)


@pytest.mark.parametrize(("name", "args"), COMMANDS)
def test_languages_default_to_settings(capture_options, name, args):
    _save_languages("Japanese", "English")
    module, group = _invoke(name, args)
    captured = capture_options(module)

    result = CliRunner().invoke(group, args)

    assert result.exit_code == 0, result.output
    assert captured["options"].native_language == Language.JAPANESE
    assert captured["options"].target_language == Language.ENGLISH


@pytest.mark.parametrize(("name", "args"), COMMANDS)
def test_flags_override_settings(capture_options, name, args):
    _save_languages("Japanese", "English")
    module, group = _invoke(name, args)
    captured = capture_options(module)

    result = CliRunner().invoke(group, [*args, "--native", "Spanish"])

    assert result.exit_code == 0, result.output
    assert captured["options"].native_language == Language.SPANISH
    assert captured["options"].target_language == Language.ENGLISH


@pytest.mark.parametrize(("name", "args"), COMMANDS)
def test_a_saved_pair_no_longer_offered_is_refused(capture_options, name, args):
    """German, French and Korean were taken out (2026-12-01): a pair saved
    before then makes no cards until the user chooses again."""
    _save_languages("German", "English")
    module, group = _invoke(name, args)
    captured = capture_options(module)

    result = CliRunner().invoke(group, args)

    assert result.exit_code == 2, result.output
    assert "Cards can't be explained in German yet" in result.output
    assert "options" not in captured


@pytest.mark.parametrize("flag", [["--native", "German"], ["--target", "Korean"]])
def test_languages_not_offered_are_no_choice(capture_options, flag):
    from ankinote.cli import word

    captured = capture_options(word)

    result = CliRunner().invoke(word.word, ["add", "heat", *flag])

    assert result.exit_code == 2, result.output
    assert f"Invalid value for '{flag[0]}'" in result.output
    assert "options" not in captured


def test_a_target_not_offered_for_the_saved_native_is_refused(capture_options):
    from ankinote.cli import word

    _save_languages("Japanese", "Korean")
    captured = capture_options(word)

    result = CliRunner().invoke(word.word, ["add", "heat"])

    assert result.exit_code == 2, result.output
    assert "Korean can't be learned from Japanese yet" in result.output
    assert "options" not in captured


def test_without_settings_file_keeps_old_defaults(capture_options):
    from ankinote.cli import word

    captured = capture_options(word)

    result = CliRunner().invoke(word.word, ["add", "heat"])

    assert result.exit_code == 0, result.output
    assert captured["options"].native_language == Language.CHINESE_S
    assert captured["options"].target_language == Language.ENGLISH
