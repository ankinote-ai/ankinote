"""Reading the model's answer about a photo of a page."""

import pytest

from ankinote.reading.sorter import BadAnswer
from ankinote.reading.transcriber import Transcript, parse


def test_text_read_is_kept_as_written() -> None:
    answer = '{"status": "ok", "text": "  First line.\\n\\nSecond one.  "}'

    assert parse(answer) == Transcript(status="ok", text="First line.\n\nSecond one.")


def test_a_fenced_answer_is_read() -> None:
    answer = '```json\n{"status": "partial", "text": "It was … late."}\n```'

    assert parse(answer) == Transcript(status="partial", text="It was … late.")


@pytest.mark.parametrize("status", ["no_text", "wrong_language"])
def test_a_refusal_carries_no_text(status: str) -> None:
    answer = f'{{"status": "{status}", "text": "Some words anyway"}}'

    assert parse(answer) == Transcript(status=status)  # type: ignore[arg-type]


@pytest.mark.parametrize("text", ["", "   ", "…", None])
def test_nothing_read_is_a_photo_without_text(text: str | None) -> None:
    answer = Transcript.model_construct(status="ok", text=text).model_dump_json()

    assert parse(answer) == Transcript(status="no_text")


@pytest.mark.parametrize(
    "answer", ["not json", "[1, 2]", '{"status": "maybe", "text": "x"}', "{}"]
)
def test_an_answer_that_isnt_a_transcript_is_bad(answer: str) -> None:
    with pytest.raises(BadAnswer):
        parse(answer)


def test_a_sentence_before_the_json_is_skipped() -> None:
    """Claude Haiku sometimes explains itself first, then gives the fenced JSON."""
    answer = (
        "The photo shows Portuguese, not Spanish.\n\n"
        '```json\n{"status": "wrong_language", "text": ""}\n```'
    )

    assert parse(answer) == Transcript(status="wrong_language")


def test_an_unfenced_object_after_a_sentence_is_read() -> None:
    answer = 'Here it is: {"status": "ok", "text": "Hola."} Done.'

    assert parse(answer) == Transcript(status="ok", text="Hola.")
