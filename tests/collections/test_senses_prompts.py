"""The senses a learner chose reach the word and phrase prompts.

Without them, what is sent is exactly what is sent today.
"""

from collections.abc import Sequence
from importlib.resources import files

from ankinote.collections.common import ChosenSense
from ankinote.collections.phrase.generator import PhraseGenerator
from ankinote.collections.word.generator import WordGenerator
from ankinote.consts import Language
from ankinote.services.ai import TextMessage
from tests.collections.test_context_prompts import PHRASE_JSON, WORD_JSON

MONOLINGUAL_WORD_JSON = """[{
  "lemma": "bank", "part_of_speech": "noun", "difficulty": "A2",
  "core_meaning": {"definition": "the land at the side of a river"},
  "examples": [{"sentence": "We sat on the bank.", "highlights": ["bank"]}]
}]"""

MONOLINGUAL_PHRASE_JSON = """{
  "phrase": "pick up", "difficulty": "A2",
  "core_meaning": {"definition": "to go and get someone"},
  "examples": [{"sentence": "I'll pick you up at six.", "highlights": ["pick", "up"]}]
}"""


class FakeTextService:
    def __init__(self, response: str) -> None:
        self._response = response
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
        return self._response


def _rules(package: str, name: str) -> str:
    return (
        files(f"ankinote.collections.{package}.prompts")
        .joinpath(name)
        .read_text(encoding="utf-8")
    )


async def _word(
    senses: list[ChosenSense] | None, native: Language = Language.CHINESE_S
) -> tuple[str, str]:
    answer = MONOLINGUAL_WORD_JSON if native is Language.ENGLISH else WORD_JSON
    service = FakeTextService(answer)
    generator = WordGenerator(
        tts_service=None, text_service=service, image_service=None, text_model="m"
    )
    await generator.generate_word_data(
        "bank",
        Language.ENGLISH,
        native,
        senses=senses,
        monolingual=native is Language.ENGLISH,
    )
    system, user = service.messages
    return str(system["content"]), str(user["content"])


async def _phrase(
    senses: list[ChosenSense] | None, native: Language = Language.CHINESE_S
) -> tuple[str, str]:
    answer = MONOLINGUAL_PHRASE_JSON if native is Language.ENGLISH else PHRASE_JSON
    service = FakeTextService(answer)
    generator = PhraseGenerator(tts_service=None, text_service=service, text_model="m")
    await generator.generate_phrase_data(
        "pick up",
        Language.ENGLISH,
        native,
        senses=senses,
        monolingual=native is Language.ENGLISH,
    )
    system, user = service.messages
    return str(system["content"]), str(user["content"])


async def test_without_senses_the_word_prompt_is_unchanged() -> None:
    assert await _word(None) == await _word([])
    system, user = await _word(None)
    assert "Chosen senses" not in system
    assert "Senses:" not in user


async def test_chosen_senses_end_the_word_prompt() -> None:
    senses = [
        ChosenSense("银行", "noun"),
        ChosenSense("河岸", "noun"),
        ChosenSense("依靠"),
    ]

    system, user = await _word(senses)

    assert system.endswith("\n\n" + _rules("word", "senses.md"))
    assert user.endswith("\nSenses:\n- noun: 银行\n- noun: 河岸\n- 依靠")


async def test_a_monolingual_word_gets_the_monolingual_rules() -> None:
    system, user = await _word(
        [ChosenSense("land by a river", "noun")], Language.ENGLISH
    )

    assert system.endswith("\n\n" + _rules("word", "monolingual/senses.md"))
    assert user.endswith("\nSenses:\n- noun: land by a river")


async def test_chosen_senses_end_the_phrase_prompt() -> None:
    system, user = await _phrase([ChosenSense("接（某人）"), ChosenSense("学会")])

    assert system.endswith("\n\n" + _rules("phrase", "senses.md"))
    assert user.endswith("\nSenses:\n- 接（某人）\n- 学会")
    assert await _phrase(None) == await _phrase([])


async def test_a_monolingual_phrase_gets_the_monolingual_rules() -> None:
    system, _ = await _phrase([ChosenSense("to collect someone")], Language.ENGLISH)

    assert system.endswith("\n\n" + _rules("phrase", "monolingual/senses.md"))
