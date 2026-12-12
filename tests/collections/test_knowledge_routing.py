"""A word or phrase to learn, asked as a knowledge card, points to its card.

Auto mode's classifier also says whether the input only asks about a word or
phrase of the language being learned; the knowledge card is still made, and
the input issue (``word_card`` / ``phrase_card``) offers the better card.
"""

from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock

from ankinote.collections.common import InputIssue, input_issues
from ankinote.collections.stem.generator import StemGenerator
from ankinote.collections.stem.models import CardType, ConceptModel
from ankinote.consts import Language
from ankinote.services.ai import TextGenerationService

CARD = ConceptModel(
    front="What does serendipity mean?",
    back_brief="Finding something good by chance.",
    tags=["English", "Vocabulary"],
)


def _service(classification: str) -> SimpleNamespace:
    return SimpleNamespace(
        generate_text=AsyncMock(side_effect=[classification, CARD.model_dump_json()])
    )


def _classifier_prompt(service: SimpleNamespace) -> str:
    return service.generate_text.await_args_list[0].kwargs["messages"][0]["content"]


async def test_a_word_to_learn_is_flagged_for_a_word_card():
    service = _service(
        '{"card_type": "concept", '
        '"language_item": {"kind": "word", "text": "serendipity"}}'
    )
    generator = StemGenerator(cast(TextGenerationService, service), "m")

    card = await generator.generate("serendipity", target_language=Language.ENGLISH)

    assert "learning English" in _classifier_prompt(service)
    assert card.front == CARD.front
    assert card.input_issues == [InputIssue(kind="word_card", correction="serendipity")]


async def test_a_phrase_in_a_question_is_flagged_for_a_phrase_card():
    service = _service(
        '{"card_type": "concept", '
        '"language_item": {"kind": "phrase", "text": "take something for granted"}}'
    )
    generator = StemGenerator(cast(TextGenerationService, service), "m")

    card = await generator.generate(
        "take for granted 是什么意思", target_language=Language.CHINESE_S
    )

    assert "learning Chinese" in _classifier_prompt(service)
    assert card.input_issues == [
        InputIssue(kind="phrase_card", correction="take something for granted")
    ]


async def test_no_language_item_is_no_issue():
    service = _service('{"card_type": "concept", "language_item": null}')
    generator = StemGenerator(cast(TextGenerationService, service), "m")

    card = await generator.generate(
        "What is entropy?", target_language=Language.ENGLISH
    )

    assert card.input_issues == []


async def test_an_unusable_language_item_is_ignored():
    service = _service(
        '{"card_type": "concept", "language_item": {"kind": "grammar", "text": "x"}}'
    )
    generator = StemGenerator(cast(TextGenerationService, service), "m")

    card = await generator.generate("ser vs estar", target_language=Language.SPANISH)

    assert card.input_issues == []


async def test_without_a_target_language_nothing_is_asked():
    service = _service('{"card_type": "concept"}')
    generator = StemGenerator(cast(TextGenerationService, service), "m")

    card = await generator.generate("serendipity")

    assert "language_item" not in _classifier_prompt(service)
    assert card.input_issues == []


async def test_a_chosen_type_skips_the_classifier_and_its_issue():
    service = SimpleNamespace(
        generate_text=AsyncMock(return_value=CARD.model_dump_json())
    )
    generator = StemGenerator(cast(TextGenerationService, service), "m")

    card = await generator.generate(
        "serendipity", card_type=CardType.CONCEPT, target_language=Language.ENGLISH
    )

    service.generate_text.assert_awaited_once()
    assert card.input_issues == []


def test_the_issue_is_never_stored_or_sent_back():
    card = CARD.model_copy()
    card.input_issues = [InputIssue(kind="word_card", correction="serendipity")]

    assert "input_issues" not in card.model_dump()
    assert "input_issues" not in ConceptModel.model_json_schema()["properties"]


def test_a_word_card_issue_keeps_the_word_even_when_it_is_the_input():
    card = CARD.model_copy()
    card.input_issues = [InputIssue(kind="word_card", correction="serendipity")]

    issues = input_issues("serendipity", [SimpleNamespace(model=card)])

    assert issues == [InputIssue(kind="word_card", correction="serendipity")]
