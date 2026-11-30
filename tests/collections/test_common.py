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
