"""The top-level deck: its name rules and how settings carry it."""

import json
from pathlib import Path

import pytest

from ankinote.decks import (
    InvalidDeckRoot,
    clean_root,
    deck_for,
    knowledge_deck_before,
    stray_deck,
)
from ankinote.settings import load_settings, save_settings

_SAVED_BEFORE_THE_SETTING = {
    "text_providers": {"OpenAI": {"vendor": "OpenAI", "api_key": "sk"}},
    "active_text_provider": "OpenAI",
}


def test_cards_go_into_subdecks_of_the_root() -> None:
    assert deck_for("AnkiNote", "word") == "AnkiNote::Words"
    assert deck_for("Vocab", "phrase") == "Vocab::Phrases"
    assert deck_for("Vocab", "sentence") == "Vocab::Sentences"
    assert deck_for("Vocab", "stem") == "Vocab::Knowledge"


@pytest.mark.parametrize(
    ("deck", "old"),
    [
        ("AnkiNote::Knowledge", "AnkiNote::STEM"),
        ("Vocab::Knowledge", "Vocab::STEM"),
        ("Vocab::Words", None),
        ("Knowledge", None),
    ],
)
def test_knowledge_cards_went_into_stem_before(deck: str, old: str | None) -> None:
    assert knowledge_deck_before(deck) == old


def test_a_root_is_trimmed() -> None:
    assert clean_root("  My Cards ") == "My Cards"


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("", "empty"),
        ("   ", "empty"),
        ("English::AnkiNote", "nested"),
        ("::", "nested"),
    ],
)
def test_a_root_is_one_non_empty_level(name: str, reason: str) -> None:
    with pytest.raises(InvalidDeckRoot) as caught:
        clean_root(name)
    assert caught.value.reason == reason


def _settings_file(tmp_path: Path) -> Path:
    return tmp_path / "ankinote" / "settings.json"


def _write(tmp_path: Path, data: dict) -> None:
    path = _settings_file(tmp_path)
    path.parent.mkdir()
    path.write_text(json.dumps(data))


def test_a_new_install_puts_cards_under_ankinote(tmp_path: Path) -> None:
    assert load_settings().deck_root == "AnkiNote"
    save_settings(load_settings())
    assert load_settings().deck_root == "AnkiNote"


def test_settings_from_before_the_deck_setting_keep_ainote(tmp_path: Path) -> None:
    _write(tmp_path, _SAVED_BEFORE_THE_SETTING)

    assert load_settings().deck_root == "AINote"
    save_settings(load_settings())
    assert json.loads(_settings_file(tmp_path).read_text())["deck_root"] == "AINote"


def test_pre_profile_settings_keep_ainote(tmp_path: Path) -> None:
    _write(tmp_path, {"provider": "OpenAI"})

    assert load_settings().deck_root == "AINote"


def test_a_chosen_deck_root_round_trips(tmp_path: Path) -> None:
    _write(tmp_path, {**_SAVED_BEFORE_THE_SETTING, "deck_root": " Vocab "})

    assert load_settings().deck_root == "Vocab"


@pytest.mark.parametrize("value", ["", "  ", "English::AnkiNote", 3])
def test_an_unusable_deck_root_reads_as_ainote(tmp_path: Path, value: object) -> None:
    _write(tmp_path, {**_SAVED_BEFORE_THE_SETTING, "deck_root": value})

    assert load_settings().deck_root == "AINote"


@pytest.mark.parametrize(
    ("deck", "stray"),
    [
        ("Vocab::Words", "AINote::Words"),
        # An older CLI still adds knowledge cards under the old name.
        ("AnkiNote::Knowledge", "AINote::STEM"),
        ("AINote::Words", None),
        ("ainote::Phrases", None),
        ("Vocab::Mine", None),
        ("Vocab", None),
    ],
)
def test_an_older_cli_adds_into_ainote_subdecks(deck: str, stray: str | None) -> None:
    assert stray_deck(deck) == stray
