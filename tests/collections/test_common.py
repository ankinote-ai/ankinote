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


def test_loads_model_json_quotes_a_broken_key():
    """Gemini flash-lite, Chinese word cards (3 of 45): the key after
    ``"morphology": null`` came as ``- "core_meaning":`` or bare
    ``core_meaning:``."""
    for key in ('- "core_meaning"', "core_meaning"):
        text = f'{{\n  "morphology": null,\n  {key}: {{\n    "a": 1\n  }}\n}}'
        assert loads_model_json(text) == {"morphology": None, "core_meaning": {"a": 1}}


def test_loads_model_json_leaves_valid_json_alone():
    text = '{\n  "definition": "red, blue,",\n  "note": "a \\"b\\", c"\n}'

    assert loads_model_json(text) == {"definition": "red, blue,", "note": 'a "b", c'}


def test_loads_model_json_closes_a_list_item_missing_its_quote():
    """DeepSeek, Japanese phrase card for a Chinese speaker: the last item
    ended in a Chinese quote and lost its own (1 of 180 cards)."""
    text = (
        '{\n  "confusions": [\n    "「勉強する」是学习",\n'
        '    "不能直译成“成为学习”。\n  ],\n  "x": 1\n}'
    )

    assert loads_model_json(text) == {
        "confusions": ["「勉強する」是学习", "不能直译成“成为学习”。"],
        "x": 1,
    }


def test_loads_model_json_reads_ascii_quotes_inside_chinese_text():
    """qwen3.8-flash, Chinese STEM cards: ASCII quotes used as Chinese ones,
    unescaped, end the string early (14 of 83 cards, 2026-12-11)."""
    text = (
        '{"back_brief": "把久期等同于"还有多少年到期"。",'
        '"explanation": "看到"光滑"二字，先问",'
        '"tags": ["统计","熵"],\n"detail": "**直觉**：每次"抽样"你能收获多少信息？",'
        '"misread": "把缩放当作"让数值落在 [0,1]"的归一化"}'
    )

    assert loads_model_json(text) == {
        "back_brief": "把久期等同于“还有多少年到期”。",
        "explanation": "看到“光滑”二字，先问",
        "tags": ["统计", "熵"],
        "detail": "**直觉**：每次“抽样”你能收获多少信息？",
        "misread": "把缩放当作“让数值落在 [0,1]”的归一化",
    }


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


def test_convert_to_html_ruby_drops_brackets_around_words_without_a_reading():
    """DeepSeek, Japanese phrase cards: the phrase wrapped in brackets
    (<やってしまいました>, 7 of 120 cards) became an HTML tag, and the words
    vanished from the card."""
    text = "<全部:ぜんぶ><やってしまいました>。"

    assert convert_to_html_ruby(text) == (
        "<ruby>全部<rt>ぜんぶ</rt></ruby>やってしまいました。"
    )


def test_convert_to_html_ruby_reads_annotations_inside_stray_brackets():
    text = "<今日:きょう>も<お<疲:つか>れ<様:さま>です>。"

    assert convert_to_html_ruby(text) == (
        "<ruby>今日<rt>きょう</rt></ruby>もお<ruby>疲<rt>つか</rt></ruby>れ"
        "<ruby>様<rt>さま</rt></ruby>です。"
    )


def test_an_annotation_without_kanji_shows_its_reading_alone():
    """DeepSeek, Japanese sentence cards (2 of 120): <:こ>の and <:> showed a
    stray colon on the card."""
    text = "<:>もっと<:こ>の<店:みせ>"

    assert convert_to_html_ruby(text) == "もっとこの<ruby>店<rt>みせ</rt></ruby>"
    assert strip_phonetic_annotations(text) == "もっとこの店"


def test_convert_to_html_ruby_keeps_markup_added_before_it():
    text = "<span class='example-highlight'><やってしまいました></span>"

    assert convert_to_html_ruby(text) == (
        "<span class='example-highlight'>やってしまいました</span>"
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
