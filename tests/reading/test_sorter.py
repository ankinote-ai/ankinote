"""The marks a learner made in a text, as the model reads them and as it answers."""

from typing import Any

from ankinote import consts
from ankinote.collections.common import read_prompt
from ankinote.consts import Language
from ankinote.reading.sorter import (
    PROMPTS,
    REFLEXIVE_PRONOUNS,
    Item,
    Mark,
    MarkedSentence,
    render,
    settle,
)

SPANISH_PRONOUNS = REFLEXIVE_PRONOUNS[Language.SPANISH]

TALK = MarkedSentence(
    "The manager tried to talk them into staying.",
    [Mark(1, 21, 25), Mark(2, 31, 35)],
)
BUY = MarkedSentence("Nobody was buying it.", [Mark(3, 11, 17)])


def answer(
    mark: int, word: str, base: str, item: str, gloss: str | None = "g"
) -> dict[str, Any]:
    return {"id": mark, "word": word, "base": base, "item": item, "gloss": gloss}


def test_render_numbers_sentences_and_marks() -> None:
    assert render([TALK, BUY]) == (
        "1: The manager tried to ⟦1:talk⟧ them ⟦2:into⟧ staying.\n"
        "2: Nobody was ⟦3:buying⟧ it."
    )


def test_settle_joins_the_marks_of_one_expression() -> None:
    raw = [
        answer(1, "talk", "talk", "talk someone into something", "说服"),
        answer(2, "into", "into", "talk someone into something", "说服"),
        answer(3, "buying", "buy", "buy it", None),
    ]
    assert settle(raw, [TALK, BUY]) == [
        Item(
            text="talk someone into something",
            kind="phrase",
            marks=[1, 2],
            sentence=1,
            gloss="说服",
        ),
        Item(text="buy it", kind="phrase", marks=[3], sentence=2, gloss=""),
    ]


def test_settle_covers_every_mark_once() -> None:
    raw = [
        answer(1, "talk", "talk", "talk"),
        answer(1, "talk", "talk", "talk into"),  # mark 1 is taken
        answer(9, "", "", "nothing"),  # no such mark
        {"id": 2},  # malformed
    ]
    items = settle(raw, [TALK, BUY])
    assert [(i.text, i.kind, i.marks, i.sentence) for i in items] == [
        ("talk", "word", [1], 1),
        ("into", "word", [2], 1),  # left out: the word as written
        ("buying", "word", [3], 2),
    ]


RID = MarkedSentence(
    "We got rid of the broken chairs.",
    [Mark(4, 7, 10), Mark(5, 18, 24), Mark(6, 25, 31)],
)


def test_settle_moves_an_answer_to_the_mark_its_word_is_written_at() -> None:
    """claude-haiku-5-5 gave each item of a sentence the next mark's id."""
    raw = [
        answer(5, "rid", "rid", "get rid of something", "摆脱"),
        answer(6, "broken", "broken", "broken", "坏了的"),
        answer(7, "chairs", "chair", "chair", "椅子"),
    ]
    assert [(i.text, i.marks, i.gloss) for i in settle(raw, [RID])] == [
        ("get rid of something", [4], "摆脱"),
        ("broken", [5], "坏了的"),
        ("chair", [6], "椅子"),
    ]


SEEING = MarkedSentence(
    "She is looking forward to seeing you.", [Mark(7, 7, 14), Mark(8, 26, 32)]
)


def test_settle_narrows_a_frame_without_the_marked_word_to_the_word() -> None:
    """A mark on "seeing" is about "see", not the "look forward to" around it."""
    raw = [
        answer(7, "looking", "look", "look forward to doing something", "期待"),
        answer(8, "seeing", "see", "look forward to doing something", "期待"),
    ]
    assert settle(raw, [SEEING]) == [
        Item(
            text="look forward to doing something",
            kind="phrase",
            marks=[7],
            sentence=1,
            gloss="期待",
        ),
        Item(text="see", kind="word", marks=[8], sentence=1),
    ]


def test_settle_keeps_an_item_that_holds_the_word_as_written() -> None:
    """gpt-6-luna: "broken" for a mark on "broken", with the base "break"."""
    raw = [
        answer(4, "rid", "rid", "get rid of something", "摆脱"),
        answer(5, "broken", "break", "broken", "坏了的"),
        answer(6, "chairs", "chair", "chair", "椅子"),
    ]
    assert [(i.text, i.gloss) for i in settle(raw, [RID])] == [
        ("get rid of something", "摆脱"),
        ("broken", "坏了的"),
        ("chair", "椅子"),
    ]


NIGHT = MarkedSentence(
    "I didn't feel like going out last night, so I finally got around to "
    "the novel my sister had lent me.",
    [Mark(10, 19, 24), Mark(11, 58, 64), Mark(12, 92, 96)],
)


def test_settle_keeps_items_when_no_base_is_a_dictionary_form() -> None:
    """gemini-3.5-flash-lite copies each marked word into ``base`` as written.

    Its items are right ("go out" for "going", "lend" for "lent"); such bases
    can't tell a frame from an item, so they don't free a mark.
    """
    raw = [
        answer(10, "going", "going", "go out", "外出"),
        answer(11, "around", "around", "get around to something", "终于有时间做"),
        answer(12, "lent", "lent", "lend", "借给"),
    ]
    assert [(i.text, i.kind, i.marks) for i in settle(raw, [NIGHT])] == [
        ("go out", "phrase", [10]),
        ("get around to something", "phrase", [11]),
        ("lend", "word", [12]),
    ]


def test_settle_joins_items_only_within_a_sentence() -> None:
    other = MarkedSentence("Don't talk.", [Mark(13, 6, 10)])
    raw = [
        answer(1, "talk", "talk", "talk"),
        answer(13, "talk", "talk", "Talk"),
    ]
    assert [(i.text, i.marks, i.sentence) for i in settle(raw, [TALK, other])] == [
        ("talk", [1], 1),
        ("into", [2], 1),
        ("Talk", [13], 2),
    ]


ACUERDO = MarkedSentence(
    "No me acuerdo de su nombre.", [Mark(20, 3, 5), Mark(21, 6, 13)]
)


def test_settle_keeps_a_reflexive_pronoun_in_its_pronominal_verb() -> None:
    """Every tested model put "me" of "no me acuerdo" in "acordarse de algo"."""
    raw = [
        answer(20, "me", "me", "acordarse de algo", "to remember"),
        answer(21, "acuerdo", "acordar", "acordarse de algo", "to remember"),
    ]
    items = settle(raw, [ACUERDO], pronouns=SPANISH_PRONOUNS)
    assert [(i.text, i.marks, i.gloss) for i in items] == [
        ("acordarse de algo", [20, 21], "to remember"),
    ]


def test_settle_narrows_a_pronoun_without_a_pronominal_verb() -> None:
    raw = [
        answer(20, "me", "me", "acordar algo", "to agree"),
        answer(21, "acuerdo", "acordar", "acordar algo", "to agree"),
    ]
    items = settle(raw, [ACUERDO], pronouns=SPANISH_PRONOUNS)
    assert [(i.text, i.marks) for i in items] == [
        ("me", [20]),
        ("acordar algo", [21]),
    ]


OLVIDARON = MarkedSentence("Se me olvidaron los lápices.", [Mark(22, 6, 15)])


def test_settle_reads_the_base_in_an_item_with_an_added_accent() -> None:
    """gemini-3.5-flash-lite: "olvidársele" holds "olvidar"."""
    raw = [answer(22, "olvidaron", "olvidar", "olvidársele algo a alguien", "forget")]
    assert [(i.text, i.gloss) for i in settle(raw, [OLVIDARON])] == [
        ("olvidársele algo a alguien", "forget"),
    ]


def test_every_reading_target_has_a_sort_prompt() -> None:
    for target in consts.READING_TARGETS:
        assert read_prompt("ankinote.reading", PROMPTS[target])
