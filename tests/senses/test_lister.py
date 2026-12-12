"""Listing a word's or phrase's senses before its card is made."""

import json
from collections.abc import Sequence

import pytest

from ankinote.consts import Language
from ankinote.senses.lister import (
    BadAnswer,
    ListedSense,
    SenseList,
    list_senses,
    settle,
)
from ankinote.services.ai import TextMessage


def _sense(gloss: str, part: str | None = "noun", pick: bool = False) -> dict:
    entry: dict = {"gloss": gloss, "pick": pick}
    if part is not None:
        entry["part_of_speech"] = part
    return entry


def test_a_words_senses_stand_together_by_part_of_speech() -> None:
    answer = {
        "lemma": "dream",
        "senses": [
            _sense("梦", "noun", True),
            _sense("做梦", "verb"),
            _sense("梦想", "noun", True),
            _sense("渴望", "Verb"),
        ],
    }

    listed = settle(answer, "word")

    assert listed == SenseList(
        "dream",
        [
            ListedSense("梦", "noun", True),
            ListedSense("梦想", "noun", True),
            ListedSense("做梦", "verb", False),
            ListedSense("渴望", "verb", False),
        ],
    )


def test_a_list_keeps_to_what_a_card_can_hold() -> None:
    answer = {
        "lemma": "x",
        "senses": [
            *[_sense(f"n{i}", "noun", True) for i in range(6)],
            _sense("v", "verb"),
            _sense("a", "adjective"),
            _sense("d", "adverb"),
        ],
    }

    listed = settle(answer, "word")

    assert [s.gloss for s in listed.senses] == ["n0", "n1", "n2", "n3", "v", "a"]
    assert [s.gloss for s in listed.senses if s.pick] == ["n0", "n1", "n2"]


def test_a_sense_without_gloss_or_repeated_is_dropped() -> None:
    answer = {
        "lemma": "x",
        "senses": [_sense("a"), _sense(" "), _sense("A"), "b", {"pick": True}],
    }

    assert settle(answer, "word").senses == [ListedSense("a", "noun", True)]


def test_with_nothing_picked_the_first_is() -> None:
    listed = settle({"senses": [_sense("a", "verb"), _sense("b", "verb")]}, "word")

    assert [s.pick for s in listed.senses] == [True, False]


def test_a_phrase_has_no_part_of_speech() -> None:
    answer = {
        "lemma": "set off",
        "senses": [_sense(f"s{i}", "verb", True) for i in range(5)],
    }

    listed = settle(answer, "phrase")

    assert [s.part_of_speech for s in listed.senses] == [None] * 4
    assert [s.pick for s in listed.senses] == [True, True, True, False]


def test_a_word_without_a_part_of_speech_is_other() -> None:
    listed = settle({"senses": [_sense("a", None, True)]}, "word")

    assert listed.senses == [ListedSense("a", "other", True)]


def test_no_senses_is_an_empty_list() -> None:
    assert settle({"lemma": "", "senses": []}, "word") == SenseList("", [])
    assert settle([_sense("a")], "word").senses == [ListedSense("a", "noun", True)]


def test_an_answer_without_a_list_is_bad() -> None:
    with pytest.raises(BadAnswer):
        settle({"senses": "a"}, "word")
    with pytest.raises(BadAnswer):
        settle("a", "word")


class FakeTextService:
    def __init__(self, response: str) -> None:
        self.response = response
        self.messages: Sequence[TextMessage] = ()

    async def generate_text(
        self,
        *,
        model: str,
        messages: Sequence[TextMessage],
        temperature: float | None = None,
        reasoning_effort: str | None = None,
    ) -> str:
        self.messages = messages
        return self.response


async def _user(
    native: Language, target: Language, kind: str = "word", **kwargs: bool
) -> str:
    service = FakeTextService(json.dumps({"lemma": "date", "senses": []}))
    await list_senses(
        "date",
        kind,  # type: ignore[arg-type]
        target=target,
        native=native,
        text_service=service,
        model="m",
        **kwargs,
    )
    system, user = service.messages
    assert f"# Senses of a {kind}" in str(system["content"])
    return str(user["content"])


async def test_glosses_are_in_the_native_language() -> None:
    user = await _user(Language.CHINESE_S, Language.ENGLISH)

    assert user == (
        "Word: date\nTarget language: English (US)\nGloss language: Chinese(Simplified)"
    )


async def test_a_monolingual_pair_glosses_in_simple_target_words() -> None:
    user = await _user(Language.ENGLISH, Language.ENGLISH, "phrase", as_typed=True)

    assert user.startswith(
        "Phrase: date\nTarget language: English (US)\n"
        "Gloss language: English (simple words a learner knows)\n"
        "Spelling: as typed."
    )


async def test_an_answer_that_is_not_json_is_bad() -> None:
    service = FakeTextService("not json")

    with pytest.raises(BadAnswer):
        await list_senses(
            "date",
            "word",
            target=Language.ENGLISH,
            native=Language.CHINESE_S,
            text_service=service,
            model="m",
        )
