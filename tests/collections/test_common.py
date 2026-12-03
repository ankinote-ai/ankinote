"""Tests for shared collection text helpers."""

import json

import pytest

from ankinote.collections.common import (
    convert_to_html_ruby,
    loads_model_json,
    strip_phonetic_annotations,
)


def test_convert_to_html_ruby_supports_inline_style_annotations():
    text = "商<しょう>売<ばい>繁<はん>盛<じょう>を願<ねが>う"
    converted = convert_to_html_ruby(text)

    assert "<ruby>商<rt>しょう</rt></ruby>" in converted
    assert "<ruby>願<rt>ねが</rt></ruby>う" in converted


def test_strip_phonetic_annotations_supports_inline_style_annotations():
    text = "商<しょう>売<ばい>繁<はん>盛<じょう>を願<ねが>う"

    assert strip_phonetic_annotations(text) == "商売繁盛を願う"


def test_loads_model_json_closes_a_string_missing_its_quote():
    text = '{\n  "pronunciation": "/laɪt/,\n  "difficulty": "A1"\n}'

    assert loads_model_json(text) == {"pronunciation": "/laɪt/", "difficulty": "A1"}


def test_loads_model_json_leaves_valid_json_alone():
    text = '{\n  "definition": "red, blue,",\n  "note": "a \\"b\\", c"\n}'

    assert loads_model_json(text) == {"definition": "red, blue,", "note": 'a "b", c'}


def test_loads_model_json_still_rejects_other_broken_json():
    with pytest.raises(json.JSONDecodeError):
        loads_model_json('{"lemma": "light",}')


def test_loads_model_json_opens_a_reading_annotated_item_missing_its_quote():
    """DeepSeek, Japanese word cards: a list item that starts with a reading
    lost its opening quote (4 of 118 cards)."""
    text = '{"collocations": ["<待:ま>ってください", <待:ま>ち<合:あ>わせ"]}'

    assert loads_model_json(text) == {
        "collocations": ["<待:ま>ってください", "<待:ま>ち<合:あ>わせ"]
    }


def test_loads_model_json_quotes_a_reading_annotated_item_missing_both_quotes():
    """DeepSeek again: `<割:わ>り<箸:ばし>,` with neither quote."""
    text = (
        '{"collocations": ["<箸:はし>で<食:た>べる", <割:わ>り<箸:ばし>, '
        '<箸:はし>を<置:お>く", <外:そと>で<食:た>べる]}'
    )

    assert loads_model_json(text) == {
        "collocations": [
            "<箸:はし>で<食:た>べる",
            "<割:わ>り<箸:ばし>",
            "<箸:はし>を<置:お>く",
            "<外:そと>で<食:た>べる",
        ]
    }


def test_convert_to_html_ruby_drops_a_reading_over_kana():
    """A reading belongs over kanji; over kana (<サイン:さいん>) it only
    repeats the word, so the kana show alone."""
    text = "<書:しょ><類:るい>に<サイン:さいん>する<た:た>め"

    assert convert_to_html_ruby(text) == (
        "<ruby>書<rt>しょ</rt></ruby><ruby>類<rt>るい</rt></ruby>にサインするため"
    )


def test_loads_model_json_reads_an_escaped_apostrophe():
    """Gemini wrote one's as one\\'s, which JSON doesn't allow."""
    text = '{"native_text": "to have one\\\'s head in the clouds"}'

    assert loads_model_json(text) == {"native_text": "to have one's head in the clouds"}


def test_a_confusion_given_as_an_object_keeps_all_its_text():
    """Gemini flash-lite, Spanish phrase cards: {"phrase": …, "note": …}."""
    from pydantic import TypeAdapter

    from ankinote.collections.common import NoteTexts

    item = {"phrase": "dar cuenta de", "note": "means to account for something"}

    assert TypeAdapter(NoteTexts).validate_python([item, "plain"]) == [
        "dar cuenta de: means to account for something",
        "plain",
    ]
