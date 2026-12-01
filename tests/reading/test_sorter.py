"""The marks a learner made in a text, as the model reads them and as it answers."""

from ankinote.reading.sorter import Item, Mark, MarkedSentence, render, settle

TALK = MarkedSentence(
    "The manager tried to talk them into staying.",
    [Mark(1, 21, 25), Mark(2, 31, 35)],
)
BUY = MarkedSentence("Nobody was buying it.", [Mark(3, 11, 17)])


def test_render_numbers_sentences_and_marks() -> None:
    assert render([TALK, BUY]) == (
        "1: The manager tried to ⟦1:talk⟧ them ⟦2:into⟧ staying.\n"
        "2: Nobody was ⟦3:buying⟧ it."
    )


def test_settle_keeps_the_models_items() -> None:
    raw = [
        {
            "text": "talk someone into something",
            "kind": "phrase",
            "marks": [1, 2],
            "sentence": 1,
            "gloss": "说服",
        },
        {
            "text": "buy it",
            "kind": "Phrase",
            "marks": [3],
            "sentence": 2,
            "gloss": None,
        },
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
        {"text": "talk", "kind": "word", "marks": [1, 9], "sentence": 2},  # 9 unknown
        {"text": "talk into", "kind": "phrase", "marks": [1], "sentence": 1},  # 1 taken
        {"text": "broken"},  # malformed
    ]
    items = settle(raw, [TALK, BUY])
    assert [(i.text, i.kind, i.marks, i.sentence) for i in items] == [
        ("talk", "word", [1], 1),  # the sentence follows the mark
        ("into", "word", [2], 1),  # left out: the word as written
        ("buying", "word", [3], 2),
    ]


SEEING = MarkedSentence("She is looking forward to seeing you.", [Mark(4, 26, 32)])
GOING = MarkedSentence("I didn't feel like going out.", [Mark(5, 19, 24)])


def test_settle_keeps_an_item_that_holds_the_marked_word() -> None:
    raw = [
        {
            "base": ["go"],
            "text": "go out",
            "kind": "phrase",
            "marks": [5],
            "sentence": 1,
            "gloss": "外出",
        }
    ]
    assert settle(raw, [GOING]) == [
        Item(text="go out", kind="phrase", marks=[5], sentence=1, gloss="外出")
    ]


def test_settle_narrows_a_frame_without_the_marked_word_to_the_word() -> None:
    """A mark on "seeing" is about "see", not the "look forward to" around it."""
    raw = [
        {
            "base": ["see"],
            "text": "look forward to doing something",
            "kind": "phrase",
            "marks": [4],
            "sentence": 1,
            "gloss": "期待做某事",
        }
    ]
    assert settle(raw, [SEEING]) == [
        Item(text="see", kind="word", marks=[4], sentence=1)
    ]


FEEL = MarkedSentence(
    "I didn't feel like going out.",
    [Mark(6, 9, 13), Mark(7, 14, 18), Mark(8, 19, 24), Mark(9, 25, 28)],
)


def test_settle_keeps_the_marks_a_frame_holds_and_frees_the_rest() -> None:
    raw = [
        {
            "base": ["feel", "like", "go", "out"],
            "text": "feel like doing something",
            "kind": "phrase",
            "marks": [6, 7, 8, 9],
            "sentence": 1,
            "gloss": "想要做某事",
        }
    ]
    assert [(i.text, i.marks) for i in settle(raw, [FEEL])] == [
        ("feel like doing something", [6, 7]),
        ("go", [8]),
        ("out", [9]),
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

    def one(base: str, text: str, kind: str, mark: int, gloss: str) -> dict:
        return {
            "base": [base],
            "text": text,
            "kind": kind,
            "marks": [mark],
            "sentence": 1,
            "gloss": gloss,
        }

    raw = [
        one("going", "go out", "phrase", 10, "外出"),
        one("around", "get around to something", "phrase", 11, "终于有时间做某事"),
        one("lent", "lend", "word", 12, "借给"),
    ]
    assert [(i.text, i.marks, i.gloss) for i in settle(raw, [NIGHT])] == [
        ("go out", [10], "外出"),
        ("get around to something", [11], "终于有时间做某事"),
        ("lend", [12], "借给"),
    ]


def test_settle_merges_one_expression_given_once_per_mark() -> None:
    def one(base: str, text: str, mark: int) -> dict:
        return {
            "base": [base],
            "text": text,
            "kind": "phrase",
            "marks": [mark],
            "sentence": 1,
            "gloss": "g",
        }

    raw = [
        one("feel", "feel like doing something", 6),
        one("like", "feel like doing something", 7),
        one("go", "go out", 8),
        one("out", "go out", 9),
    ]
    assert [(i.text, i.marks) for i in settle(raw, [FEEL])] == [
        ("feel like doing something", [6, 7]),
        ("go out", [8, 9]),
    ]
