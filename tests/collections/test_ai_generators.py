"""Tests for unified AI service usage across generators."""

import json
from collections.abc import Sequence

import pytest
from pydantic import ValidationError

from ankinote.collections.phrase.generator import PhraseGenerator
from ankinote.collections.sentence.generator import SentenceGenerator
from ankinote.collections.stem.generator import StemGenerator
from ankinote.collections.stem.models import CardType
from ankinote.collections.word.generator import WordGenerator
from ankinote.consts import Language, sentence_note_line
from ankinote.services.ai import DISABLE_REASONING, TextMessage


class FakeTextService:
    """Record text generation requests and return queued responses."""

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)
        self.calls: list[dict[str, object]] = []

    async def generate_text(
        self,
        *,
        model: str,
        messages: Sequence[TextMessage],
        temperature: float | None = None,
        reasoning_effort: str | None = None,
    ) -> str:
        self.calls.append(
            {
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "reasoning_effort": reasoning_effort,
            }
        )
        return self._responses.pop(0)


class FakeImageService:
    """Record image prompts and return deterministic bytes."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    async def generate_image(self, *, prompt: str) -> bytes:
        self.calls.append(prompt)
        return b"image-bytes"


class FakeSpeechSynthesizer:
    """Minimal synth fake for generator construction."""

    async def synthesize(self, text: str) -> bytes:  # pragma: no cover
        return text.encode()


@pytest.mark.asyncio
async def test_word_generator_uses_unified_text_service():
    text_service = FakeTextService(
        [
            """
            [
              {
                "lemma": "test",
                "part_of_speech": "noun",
                "pronunciation": null,
                "difficulty": "A1",
                "morphology": "plural tests",
                "core_meaning": {
                  "target_text": "an exam or check",
                  "native_text": "测试",
                  "is_visualizable": false
                },
                "examples": [{"sentence": "The test starts now.", "translation": "测试现在开始。", "highlights": ["test"]}],
                "collocations": ["take a test", "pass a test"],
                "confusions": [],
                "etymology_or_memory": null
              }
            ]
            """
        ]
    )
    generator = WordGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=text_service,
        image_service=FakeImageService(),
        text_model="word-model",
    )

    models = await generator.generate_word_data(
        "test",
        Language.ENGLISH,
        Language.CHINESE_S,
    )

    assert models[0].lemma == "test"
    assert text_service.calls[0]["model"] == "word-model"
    assert text_service.calls[0]["reasoning_effort"] == DISABLE_REASONING
    messages = text_service.calls[0]["messages"]
    assert isinstance(messages, list)
    assert (
        "Goal: Create concise Anki cards optimized for recognition, recall, and spelling."
        in messages[1]["content"]
    )


@pytest.mark.asyncio
async def test_word_generator_closes_a_string_missing_its_quote():
    # DeepSeek, 3 cards in 90: the IPA's closing quote left out before the comma.
    text_service = FakeTextService(
        [
            """[
              {
                "lemma": "went",
                "part_of_speech": "verb",
                "pronunciation": "/wɛnt/,
                "difficulty": "A1",
                "morphology": "go – went – gone",
                "core_meaning": {
                  "definition": "the past tense of go: to move or travel to another place",
                  "is_visualizable": false
                },
                "examples": [{"sentence": "We went home.", "highlights": ["went"]}],
                "collocations": ["went home", "went out"],
                "confusions": [],
                "etymology_or_memory": null
              }
            ]"""
        ]
    )
    generator = WordGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=text_service,
        image_service=FakeImageService(),
        text_model="word-model",
    )

    models = await generator.generate_word_data(
        "went", Language.ENGLISH, Language.ENGLISH, monolingual=True
    )

    assert models[0].pronunciation == "/wɛnt/"
    assert models[0].difficulty == "A1"


@pytest.mark.asyncio
async def test_word_generator_accepts_fenced_json():
    text_service = FakeTextService(
        [
            """```json
            [
              {
                "lemma": "harvest",
                "part_of_speech": "noun",
                "pronunciation": "/ˈhɑːrvɪst/",
                "difficulty": "B1",
                "morphology": null,
                "core_meaning": {
                  "target_text": "the season of gathering crops",
                  "native_text": "收获季节",
                  "is_visualizable": true
                },
                "examples": [{"sentence": "The harvest was early this year.", "translation": "今年收成很早。", "highlights": ["harvest"]}],
                "collocations": ["good harvest", "rice harvest"],
                "confusions": [],
                "etymology_or_memory": null
              }
            ]
            ```"""
        ]
    )
    generator = WordGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=text_service,
        image_service=FakeImageService(),
        text_model="word-model",
    )

    models = await generator.generate_word_data(
        "harvest",
        Language.ENGLISH,
        Language.CHINESE_S,
    )

    assert models[0].lemma == "harvest"


@pytest.mark.asyncio
async def test_word_generator_accepts_single_object_response():
    """The model sometimes returns a bare record instead of an array."""
    text_service = FakeTextService(
        [
            """
            {
              "lemma": "heat",
              "part_of_speech": "noun",
              "pronunciation": null,
              "difficulty": "A2",
              "morphology": null,
              "core_meaning": {
                "target_text": "the quality of being hot",
                "native_text": "热",
                "is_visualizable": false
              },
              "examples": [{"sentence": "The heat was intense.", "translation": "热浪很强。", "highlights": ["heat"]}],
              "collocations": ["intense heat", "summer heat"],
              "confusions": [],
              "etymology_or_memory": null
            }
            """
        ]
    )
    generator = WordGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=text_service,
        image_service=FakeImageService(),
        text_model="word-model",
    )

    models = await generator.generate_word_data(
        "heat",
        Language.ENGLISH,
        Language.CHINESE_S,
    )

    assert [m.lemma for m in models] == ["heat"]


@pytest.mark.asyncio
async def test_word_generator_accepts_records_wrapped_with_input_issues():
    """DeepSeek may wrap two records in an object and hoist ``input_issues``."""
    record = """
      {{
        "lemma": "{lemma}",
        "part_of_speech": "{pos}",
        "pronunciation": null,
        "difficulty": "A2",
        "morphology": null,
        "core_meaning": {{
          "target_text": "warmth",
          "native_text": "热",
          "is_visualizable": false
        }},
        "examples": [{{"sentence": "The heat.", "translation": "热。", "highlights": ["heat"]}}],
        "collocations": [],
        "confusions": [],
        "etymology_or_memory": null
      }}
    """
    text_service = FakeTextService(
        [
            '{"input_issues": [{"kind": "corrected", "note": "拼错了", '
            '"correction": "heat", "parts": []}], "records": ['
            + record.format(lemma="heat", pos="noun")
            + ","
            + record.format(lemma="heat", pos="verb")
            + "]}"
        ]
    )
    generator = WordGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=text_service,
        image_service=FakeImageService(),
        text_model="word-model",
    )

    models = await generator.generate_word_data(
        "haet",
        Language.ENGLISH,
        Language.CHINESE_S,
    )

    assert [m.part_of_speech for m in models] == ["noun", "verb"]
    assert [i.correction for i in models[0].input_issues] == ["heat"]
    assert models[1].input_issues == []


@pytest.mark.asyncio
async def test_word_generator_accepts_input_issues_as_last_array_item():
    """DeepSeek may put ``input_issues`` in an array item of its own after the records."""
    text_service = FakeTextService(
        [
            """
            [
              {
                "lemma": "heat",
                "part_of_speech": "noun",
                "pronunciation": null,
                "difficulty": "A2",
                "morphology": null,
                "core_meaning": {"target_text": "warmth", "native_text": "热", "is_visualizable": false},
                "examples": [{"sentence": "The heat.", "translation": "热。", "highlights": ["heat"]}],
                "collocations": [],
                "confusions": [],
                "etymology_or_memory": null
              },
              {"input_issues": [{"kind": "corrected", "note": "拼错了", "correction": "heat", "parts": []}]}
            ]
            """
        ]
    )
    generator = WordGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=text_service,
        image_service=FakeImageService(),
        text_model="word-model",
    )

    models = await generator.generate_word_data(
        "haet",
        Language.ENGLISH,
        Language.CHINESE_S,
    )

    assert [m.lemma for m in models] == ["heat"]
    assert [i.correction for i in models[0].input_issues] == ["heat"]


@pytest.mark.asyncio
async def test_word_generator_keeps_the_first_items_of_an_overlong_list():
    """One collocation too many (Claude Haiku) must not lose the whole card."""
    text_service = FakeTextService(
        [
            """
            [{
              "lemma": "heat",
              "part_of_speech": "noun",
              "difficulty": "A2",
              "core_meaning": {"target_text": "warmth", "native_text": "热"},
              "examples": [
                {"sentence": "a", "translation": "a"},
                {"sentence": "b", "translation": "b"},
                {"sentence": "c", "translation": "c"}
              ],
              "collocations": ["1", "2", "3", "4", "5"],
              "confusions": ["x", "y", "z"]
            }]
            """
        ]
    )
    generator = WordGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=text_service,
        image_service=FakeImageService(),
        text_model="word-model",
    )

    [model] = await generator.generate_word_data(
        "heat", Language.ENGLISH, Language.CHINESE_S
    )

    assert model.collocations == ["1", "2", "3", "4"]
    assert [e.sentence for e in model.examples] == ["a", "b"]
    assert model.confusions == ["x", "y"]


_DEJAR = """{
  "lemma": "dejar",
  "part_of_speech": "verb",
  "difficulty": "A2",
  "core_meaning": {"target_text": "poner algo en un lugar", "native_text": "放下"},
  "examples": [{"sentence": "Deja las llaves.", "translation": "放下钥匙。"}]
}"""

# Claude Haiku, Spanish "dejar" and "sacar": a good verb record, then a
# second record it left nearly empty.
_EMPTY_SECOND = """{
  "lemma": "dejar",
  "part_of_speech": "noun",
  "difficulty": "B2",
  "core_meaning": {"target_text": "", "native_text": ""},
  "examples": []
}"""


async def _word_models(answer: str) -> list:
    generator = WordGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=FakeTextService([answer]),
        image_service=FakeImageService(),
        text_model="word-model",
    )
    return await generator.generate_word_data(
        "dejar", Language.SPANISH, Language.CHINESE_S
    )


@pytest.mark.asyncio
async def test_word_generator_drops_a_broken_record_after_a_good_one():
    """An empty second record must not lose the good first one."""
    models = await _word_models(f"[{_DEJAR}, {_EMPTY_SECOND}]")

    assert [m.part_of_speech for m in models] == ["verb"]


@pytest.mark.asyncio
async def test_word_generator_keeps_one_record_per_lemma_and_part_of_speech():
    """DeepSeek, French "suis": a verb record for être, then another verb
    record for suivre. Both cards would share media names (lemma and part of
    speech), so the second one's audio would replace the first's."""
    second = _DEJAR.replace("poner algo en un lugar", "permitir")
    models = await _word_models(f"[{_DEJAR}, {second}]")

    assert len(models) == 1
    assert models[0].core_meaning.target_text == "poner algo en un lugar"


def _xing(part_of_speech: str, pinyin: str) -> str:
    return f"""{{
  "lemma": "行",
  "part_of_speech": "{part_of_speech}",
  "pronunciation": "{pinyin}",
  "difficulty": "HSK2",
  "core_meaning": {{"target_text": "可以", "native_text": "OK"}},
  "examples": [{{"sentence": "明天去，行吗？", "translation": "OK?"}}]
}}"""


@pytest.mark.asyncio
async def test_chinese_word_keeps_one_reading():
    """DeepSeek, 行: a verb record read xíng, then a measure word record read
    háng (6 of 6, whatever the prompt said). Another reading is another word,
    so a Chinese card keeps the first record's reading only."""
    generator = WordGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=FakeTextService(
            [
                (
                    f"[{_xing('verb', 'xíng')}, {_xing('measure word', 'háng')},"
                    f" {_xing('adjective', 'xíng')}]"
                )
            ]
        ),
        image_service=FakeImageService(),
        text_model="word-model",
    )

    models = await generator.generate_word_data(
        "行", Language.CHINESE_S, Language.ENGLISH
    )

    assert [m.part_of_speech for m in models] == ["verb", "adjective"]


@pytest.mark.asyncio
async def test_word_generator_still_fails_on_a_broken_first_record():
    with pytest.raises(ValidationError):
        await _word_models(f"[{_EMPTY_SECOND}, {_DEJAR}]")


@pytest.mark.asyncio
async def test_phrase_generator_uses_unified_text_service():
    text_service = FakeTextService(
        [
            """
            {
              "phrase": "take off",
              "difficulty": "B1",
              "core_meaning": {"target_text": "to leave the ground", "native_text": "起飞"},
              "supporting_meanings": [],
              "examples": [{"sentence": "The plane takes off.", "translation": "飞机起飞。", "highlights": ["takes off"]}],
              "usage_pattern": "verb + particle",
              "production_hint": "飞机离开地面",
              "confusions": [],
              "etymology_or_memory": null,
              "associations": ["take off (remove)"]
            }
            """
        ]
    )
    generator = PhraseGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=text_service,
        text_model="phrase-model",
    )

    model = await generator.generate_phrase_data(
        "take off",
        Language.ENGLISH,
        Language.CHINESE_S,
    )

    assert model.phrase == "take off"
    assert text_service.calls[0]["model"] == "phrase-model"
    assert text_service.calls[0]["reasoning_effort"] == DISABLE_REASONING


@pytest.mark.asyncio
async def test_sentence_generator_uses_unified_text_service():
    text_service = FakeTextService(
        [
            """
            {
              "target_sentence": "This is a test.",
              "native_sentence": "这是一个测试。",
              "notes": [],
              "phrases": []
            }
            """
        ]
    )
    generator = SentenceGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=text_service,
        text_model="sentence-model",
    )

    model = await generator.generate_sentence_data(
        target_sentence="This is a test.",
        target_lang=Language.ENGLISH,
        native_lang=Language.CHINESE_S,
    )

    assert model.target_sentence == "This is a test."
    assert text_service.calls[0]["model"] == "sentence-model"
    assert text_service.calls[0]["reasoning_effort"] == DISABLE_REASONING
    user_message = text_service.calls[0]["messages"][1]["content"]
    assert "Target sentence: This is a test." in user_message
    assert "Target language: English (US)\n" in user_message
    assert (
        "Write in Chinese(Simplified), the language the learner reads" in user_message
    )
    assert "Write in English: each phrase and its example." in user_message
    assert user_message.endswith(
        sentence_note_line(Language.CHINESE_S, Language.ENGLISH)
    )
    system_prompt = text_service.calls[0]["messages"][0]["content"]
    assert system_prompt.startswith("# English Sentence Anki Card Generation")
    assert "Readings:" not in user_message


@pytest.mark.asyncio
async def test_japanese_sentence_cards_ask_for_readings_in_the_user_message():
    text_service = FakeTextService(
        ['{"target_sentence": "<雨:あめ>だ。", "native_sentence": "下雨了。"}']
    )
    generator = SentenceGenerator(
        tts_service=None, text_service=text_service, text_model="m"
    )

    await generator.generate_sentence_data(
        target_sentence="雨だ。",
        target_lang=Language.JAPANESE,
        native_lang=Language.CHINESE_S,
    )

    user_message = text_service.calls[0]["messages"][1]["content"]
    assert (
        "Readings: in target_sentence, each phrase and each example, every kanji "
        "carries its reading as <kanji:reading>." in user_message
    )
    assert "native_sentence ends with （敬体） or （简体）" in user_message
    assert user_message.endswith(
        sentence_note_line(Language.CHINESE_S, Language.JAPANESE)
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("typed", "answer", "card"),
    [
        # DeepSeek wrote 私 for あなた (5 of 9 runs) and 此処 for ここ, or
        # dropped words: the card keeps what was typed, with the readings
        # the answer gave the same kanji.
        (
            "あなたが貸してくれた本",
            "<私:わたし>が<貸:か>してくれた<本:ほん>",
            "あなたが<貸:か>してくれた<本:ほん>",
        ),
        (
            "ここで写真を撮る",
            "<写真:しゃしん>を<撮:と>る",
            "ここで<写真:しゃしん>を<撮:と>る",
        ),
        ("ここで写真", "<此処:ここ>で<写真:しゃしん>", "ここで<写真:しゃしん>"),
        # Only readings and stray brackets differ: the answer stays.
        ("あなたが本", "<あなた>が<本:ほん>", "<あなた>が<本:ほん>"),
    ],
)
async def test_a_japanese_sentence_card_keeps_the_sentence_as_typed(
    typed: str, answer: str, card: str
):
    text_service = FakeTextService(
        [json.dumps({"target_sentence": answer, "native_sentence": "x"})]
    )
    generator = SentenceGenerator(
        tts_service=None, text_service=text_service, text_model="m"
    )

    model = await generator.generate_sentence_data(
        target_sentence=typed,
        target_lang=Language.JAPANESE,
        native_lang=Language.ENGLISH,
    )

    assert model.target_sentence == card


@pytest.mark.asyncio
async def test_stem_generator_uses_unified_text_service():
    text_service = FakeTextService(
        [
            '{"card_type": "concept"}',
            """
            {
              "card_type": "concept",
              "front": "What is a vector space?",
              "back_brief": "A set closed under vector addition and scalar multiplication.",
              "back_detail": "It satisfies the vector space axioms over a field.",
              "tags": ["Math", "Linear Algebra"],
              "image_description": null
            }
            """,
        ]
    )
    generator = StemGenerator(
        text_service=text_service,
        text_model="stem-model",
    )

    model = await generator.generate("vector space")

    assert model.card_type.value == "concept"
    assert model.tags == ["Math", "Linear Algebra"]
    assert model.image_description is None
    assert text_service.calls[0]["model"] == "stem-model"
    # STEM keeps extended thinking: multi-step derivations benefit from it.
    assert text_service.calls[0]["reasoning_effort"] is None
    # Thinking providers ignore or reject a sampling temperature, so STEM
    # leaves it at the provider default instead of sending a no-op 0.3.
    assert [call["temperature"] for call in text_service.calls] == [None, None]


async def test_stem_generator_keeps_a_latex_escape_json_does_not_know():
    # The model wrote `\_` the LaTeX way inside a JSON string; the card is fine.
    text_service = FakeTextService(
        [
            r"""
            {
              "card_type": "example",
              "front": "Trapped rain water for [0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]?",
              "answer": "6",
              "steps": [
                "Water at i is \\(\\min(\\max\_left[i], \\max\_right[i]) - h[i]\\).",
                "Sum it: 6."
              ],
              "tags": ["Algorithms"]
            }
            """,
        ]
    )
    generator = StemGenerator(text_service=text_service, text_model="stem-model")

    model = await generator.generate("water", card_type=CardType.EXAMPLE)

    assert model.steps[0] == (
        r"Water at i is \(\min(\max\_left[i], \max\_right[i]) - h[i]\)."
    )
    assert model.steps[1] == "Sum it: 6."


@pytest.mark.asyncio
async def test_phrase_generator_reads_a_confusion_given_as_an_object():
    """Gemini flash-lite put a confusion in an object; the card must still come."""
    text_service = FakeTextService(
        [
            """
            {
              "phrase": "hacer caso a alguien",
              "difficulty": "A2",
              "core_meaning": {"target_text": "prestar atención", "native_text": "to listen to someone"},
              "examples": [{"sentence": "Hazme caso.", "translation": "Listen to me.", "highlights": ["Hazme caso"]}],
              "confusions": [{"phrase": "dar cuenta de", "note": "means to account for something"}]
            }
            """
        ]
    )
    generator = PhraseGenerator(
        tts_service=FakeSpeechSynthesizer(),
        text_service=text_service,
        text_model="phrase-model",
    )

    model = await generator.generate_phrase_data(
        "hacer caso a alguien", Language.SPANISH, Language.ENGLISH
    )

    assert model.confusions == ["dar cuenta de: means to account for something"]
