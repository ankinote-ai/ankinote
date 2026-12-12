"""Generate word/phrase/sentence/STEM card text with a real model and compare two prompt versions.

Text only: no pictures, no audio, no Anki. Each item is generated ``--runs``
times with the prompts in the source tree ("new") and, with ``--baseline``,
with the prompt files saved there ("baseline"). Every card is written to
``<out>/<variant>-<run>.json``; per-variant metrics are printed.

Run from the repo root with the key in the environment, e.g.:

    uv run --env-file .env python .agents/skills/card-text-check/scripts/compare_prompts.py \
        --items .agents/skills/card-text-check/assets/english-monolingual.json \
        --pair English:English --baseline <dir> --out <dir>

or with ``--profile <name>`` instead of the key in the environment: a text
provider saved in settings.json (web Settings page), routed as the app does.

``--baseline`` mirrors ``<kind>/<prompt file>`` under ``collections/<kind>/prompts``,
e.g. ``<dir>/word/monolingual/english.md``; files it doesn't have are read
from the source tree. The metrics are rough screens, not verdicts: read the
cards too.
"""

import argparse
import asyncio
import contextvars
import json
import re
from collections import Counter
from pathlib import Path

import httpx
from loguru import logger

from ankinote.collections import common
from ankinote.collections.phrase.collection import PhraseCollection
from ankinote.collections.sentence.collection import SentenceCollection
from ankinote.collections.stem.collection import StemCollection
from ankinote.collections.stem.models import CardType
from ankinote.collections.word.collection import WordCollection
from ankinote.consts import Language
from ankinote.services import ai
from ankinote.services.ai import LiteLLMTextService
from ankinote.services.provider_factory import (
    STEM_THINKING,
    build_text_service,
    stem_reasoning_effort,
)
from ankinote.settings import load_settings, route_profiles

# CEFR levels of English words, from the CEFR-J Wordlist 1.5 (A1–B2; Tono
# Laboratory, TUFS, http://www.cefr-j.org/) and the Octanove Vocabulary Profile
# C1/C2 1.0 (CC BY-SA 4.0, http://www.octanove.com/), via
# github.com/openlanguageprofiles/olp-en-cefrj. Downloaded on first use into a
# cache outside the repo, never committed: CEFR-J allows use with citation but
# grants no redistribution.
CEFR_SOURCE = (
    "https://raw.githubusercontent.com/openlanguageprofiles/olp-en-cefrj/master/"
)
CEFR_FILES = (
    "cefrj-vocabulary-profile-1.5.csv",
    "octanove-vocabulary-profile-c1c2-1.0.csv",
)
CEFR_CACHE = Path.home() / ".cache" / "ankinote-card-text-check"
ABOVE_B1 = {"B2", "C1", "C2"}
# Where CEFR-J's level is clearly off for learners in general (Oxford 3000:
# "friendly" A1). Add a word only with a second list that disagrees.
CEFR_OVERRIDES = {"friendly": "A1"}


def load_cefr() -> dict[str, str]:
    """Each listed word's lowest level over all its parts of speech.

    The lowest level keeps the screen lenient: a word flagged above B1 is
    above B1 in every part of speech the lists give it.
    """
    levels: dict[str, str] = {}
    CEFR_CACHE.mkdir(parents=True, exist_ok=True)
    for name in CEFR_FILES:
        path = CEFR_CACHE / name
        if not path.is_file():
            response = httpx.get(CEFR_SOURCE + name, follow_redirects=True)
            response.raise_for_status()
            path.write_bytes(response.content)
        for line in path.read_text(encoding="utf-8").splitlines()[1:]:
            headword, _pos, level = line.split(",")[:3]
            for form in headword.lower().split("/"):
                form = form.strip()
                if form and (form not in levels or level < levels[form]):
                    levels[form] = level
    return levels | CEFR_OVERRIDES


IRREGULAR = {
    "found": "find",
    "came": "come",
    "ran": "run",
    "meant": "mean",
    "knew": "know",
    "known": "know",
    "understood": "understand",
    "went": "go",
    "gone": "go",
    "gave": "give",
    "given": "give",
    "took": "take",
    "taken": "take",
    "made": "make",
    "said": "say",
    "got": "get",
    "thought": "think",
    "told": "tell",
    "felt": "feel",
    "left": "leave",
    "kept": "keep",
    "brought": "bring",
    "bought": "buy",
    "began": "begin",
    "begun": "begin",
    "saw": "see",
    "seen": "see",
    "spent": "spend",
    "sent": "send",
    "built": "build",
    "lost": "lose",
    "paid": "pay",
    "held": "hold",
    "stood": "stand",
    "met": "meet",
    "ate": "eat",
    "eaten": "eat",
    "wrote": "write",
    "written": "write",
    "chose": "choose",
    "chosen": "choose",
    "broke": "break",
    "broken": "break",
    "fell": "fall",
    "fallen": "fall",
    "did": "do",
    "done": "do",
    "had": "have",
    "was": "be",
    "were": "be",
    "been": "be",
    "lent": "lend",
    "won": "win",
    "sold": "sell",
}
INFLECTIONS = (
    ("ies", "y"),
    ("ied", "y"),
    ("ier", "y"),
    ("iest", "y"),
    ("es", ""),
    ("s", ""),
    ("ed", ""),
    ("ed", "e"),
    ("d", ""),
    ("ing", ""),
    ("ing", "e"),
    ("er", ""),
    ("er", "e"),
    ("est", ""),
    ("est", "e"),
)


def _stems(word: str, suffixes) -> list[str]:
    forms = []
    for suffix, repl in suffixes:
        if word.endswith(suffix) and len(word) - len(suffix) >= 2:
            stem = word[: len(word) - len(suffix)] + repl
            forms.append(stem)
            if repl == "" and len(stem) > 2 and stem[-1] == stem[-2]:
                forms.append(stem[:-1])  # stopped -> stop
    return forms


def level_of(word: str, cefr: dict[str, str]) -> str | None:
    """A word's level: the lowest of the word and what it is inflected from.

    "means" counts as "mean" and "found" as "find". A derived "-ly" adverb
    is looked up as its adjective only when the lists don't give the adverb
    itself ("originally" is B2 though "original" is A2).
    """
    forms = [word, *_stems(word, INFLECTIONS)]
    if word in IRREGULAR:
        forms.append(IRREGULAR[word])
    found = [cefr[form] for form in forms if form in cefr]
    if not found:
        found = [cefr[f] for f in _stems(word, (("ily", "y"), ("ly", ""))) if f in cefr]
    return min(found, default=None)


FUNCTION_WORDS = {"of", "with", "to", "up", "a", "the", "for", "on", "in", "at"}

real_read_prompt = common.read_prompt


def words(text: str) -> list[str]:
    # Letters of any Latin-script language ("canción", not "canci" + "n").
    return re.findall(r"[a-z\u00e0-\u024f]+(?:'[a-z\u00e0-\u024f]+)*", text.lower())


def leaks(headword: str, text: str) -> list[str]:
    """Words of ``text`` from the headword's family (a shared 5-letter stem)."""
    found = []
    for part in words(headword):
        if part in FUNCTION_WORDS:
            continue
        stem = part[:5]
        found += [
            w
            for w in words(text)
            if w == part or (len(stem) >= 4 and w.startswith(stem))
        ]
    return found


def headword(card: dict) -> str:
    """A word card's lemma or a phrase card's phrase."""
    return card["lemma"] if "lemma" in card else card["phrase"]


def senses_of(kind: str, card: dict) -> list[str]:
    core = card["core_meaning"]
    text = core.get("definition") or core.get("target_text", "")
    senses = [s.strip() for s in re.split(r"[;；]", text) if s.strip()]
    if kind == "phrase":
        senses += [
            s.get("definition") or s.get("target_text", "")
            for s in card.get("supporting_meanings", [])
        ]
    return senses


def screened(words_: list[str], head: str, cefr: dict[str, str]) -> tuple[list, list]:
    """(above-B1 words, words in neither list), the headword's family left out."""
    family = set(leaks(head, " ".join(words_)))
    above, unlisted = set(), set()
    for w in (w.strip("'") for w in words_):
        if w in family or w in FUNCTION_WORDS or len(w) < 3:
            continue
        level = level_of(w, cefr)
        if level is None:
            unlisted.add(w)
        elif level in ABOVE_B1:
            above.add(w)
    return sorted(above), sorted(unlisted)


CJK = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
KANA = re.compile(r"[\u3040-\u30ff]")


def _in_native(field: str, text: str, native: Language) -> bool:
    """Whether ``text`` looks written in ``native`` (a CJK language).

    Japanese sentences always have kana; one without is likely Chinese. A
    translation (``native_text``) may be kanji alone, so it isn't held to it.
    """
    if not CJK.search(text):
        return False
    if native is Language.JAPANESE and field != "native_text" and len(text) > 8:
        return bool(KANA.search(text))
    return True


# Words only one of the two languages uses, to tell English from Spanish text
# ("a", "o" and "no" are both, so they're left out).
STOPWORDS = {
    Language.ENGLISH: {
        "the", "to", "of", "and", "or", "something", "someone", "is", "that",
        "with", "for", "in", "on", "which", "when", "it", "you", "used", "means",
    },
    Language.SPANISH: {
        "el", "la", "los", "las", "un", "una", "de", "que", "y", "algo",
        "alguien", "en", "con", "para", "por", "del", "al", "se", "es", "lo",
    },
    Language.FRENCH: {
        "le", "la", "les", "un", "une", "des", "de", "du", "que", "qui", "et",
        "quelque", "chose", "quelqu'un", "avec", "pour", "par", "est", "au",
        "aux", "dans", "ne", "pas", "ce", "il", "elle",
    },
    Language.GERMAN: {
        "der", "das", "und", "ist", "nicht", "ein", "eine", "einen", "zu",
        "mit", "für", "sich", "etwas", "jemand", "jemanden", "jemandem", "von",
        "dem", "den", "des", "auf", "es", "ich", "wird",
    },
}  # fmt: skip

# Letters only one language of a pair writes ("é" is both Spanish and French).
ACCENTS = {
    Language.SPANISH: r"[áéíóúñ¿¡]",
    Language.FRENCH: r"[àâçéèêëîïôûùœ]",
    Language.GERMAN: r"[äöüß]",
}


# Vosotros forms and a few words said mostly in Spain (Latin America:
# carro, computadora, jugo, celular, manejar, tomar).
SPAIN_ONLY = (
    r"\bvosotr[oa]s\b|\bos\b|\b\w+(?:áis|éis)\b|\bcoche|\bordenador|\bzumo"
    r"|\bmóvil|\bconduc[ie]r|\bcog(?:e|er|es|ió|í|emos|en|ido)\b|\bvale\b"
)


REGIONS = (
    r"\b(Spain|Spanish-speaking countr|Latin Americ|Mexic|Argentin|Chile|Peru|"
    r"Colombia|Caribbean|Central Americ|España|Latinoam|Méxic)"
)


FRENCH_REGIONS = (
    r"\b(France|Quebec|Québec|Canad|Belgi|Switzerland|Suisse|Swiss|Afric|"
    r"Afrique)|法国|法國|魁北克|加拿大|比利时|比利時|瑞士|非洲"
)


GERMAN_REGIONS = (
    r"\b(Germany|Deutschland|Austria|Österreich|Switzerland|Schweiz|Swiss|"
    r"South Tyrol|Südtirol)|德国|德國|奥地利|奧地利|瑞士"
)


def written_in(text: str, pair: set[Language]) -> Language | None:
    """The language of ``pair`` (two in `STOPWORDS`) with more of its own small
    words and letters; else None."""
    counts = Counter()
    for w in words(text):
        for language in pair:
            counts[language] += w in STOPWORDS[language]
    for language in pair & set(ACCENTS):
        counts[language] += len(re.findall(ACCENTS[language], text.lower()))
    (top, n), *rest = counts.most_common() or [(None, 0)]
    return top if n and (not rest or n > rest[0][1]) else None


# Japanese targets write readings as <漢字:かな> (`common.convert_to_html_ruby`).
ANNOTATION = re.compile(r"<([^:<>]+):([^<>]+)>")
KANJI = re.compile(r"[㐀-鿿々〆]")
LATIN_LETTER = re.compile(r"[A-Za-zÀ-ɏ]")
KANA_ONLY = re.compile(r"^[぀-ヿー・ 　]+$")
# Words SudachiPy reads one way where another is just as standard; a model
# reading among these isn't reported.
READING_ALTERNATES = {
    "日本": {"にほん"},
    "私": {"わたし"},
    "何": {"なに"},
    "一日": {"いちにち"},
    # SudachiPy's misreads seen in the Japanese checks (2026-12-03).
    "海": {"うみ"},
    "言う": {"いう"},
    "明日": {"あした"},
    "一回": {"いっかい"},
    "四人": {"よにん"},
    "何時": {"なんじ"},
}


def plain(text: str) -> str:
    """Japanese text without its readings: <食:た>べる → 食べる."""
    return ANNOTATION.sub(r"\1", text)


def hiragana(text: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in text)


def looks_japanese(text: str) -> bool:
    """Japanese, not Chinese: a quarter of its CJK characters or more are kana.

    A Chinese note quoting a Japanese word ("走る") has few kana; readings
    are taken out first, since a Chinese field may annotate the word it quotes.
    """
    t = plain(text)
    cjk = len(CJK.findall(t))
    return cjk > 0 and len(KANA.findall(t)) >= 0.25 * cjk


def mostly_cjk(text: str) -> bool:
    """More CJK characters than Latin letters (an English field written in CJK)."""
    t = plain(text)
    return len(CJK.findall(t)) > len(LATIN_LETTER.findall(t))


HANGUL = re.compile(r"[\uac00-\ud7af]")


def mostly_hangul(text: str) -> bool:
    """Hangul is at least half the text's letters (a native field written in Korean).

    A note quoting a few Korean words stays under half.
    """
    letters = len(HANGUL.findall(text)) + len(LATIN_LETTER.findall(text))
    letters += len(re.findall(r"[\u3040-\u30ff\u3400-\u9fff]", text))
    return letters > 0 and len(HANGUL.findall(text)) >= 0.5 * letters


def korean_strings(kind: str, card: dict) -> dict[str, str]:
    """A Korean card's target-language strings, by field."""
    if kind == "sentence":
        texts = {"sentence": card["target_sentence"]}
        for i, p in enumerate(card.get("phrases") or []):
            texts[f"phrase{i}"] = p["phrase"]
            texts[f"example{i}"] = p["example"]
        return texts
    texts = {"head": headword(card), "target_text": " ".join(senses_of(kind, card))}
    for i, e in enumerate(card.get("examples", [])):
        texts[f"example{i}"] = e["sentence"]
    texts["collocations"] = " ".join(card.get("collocations") or [])
    texts["associations"] = " ".join(card.get("associations") or [])
    texts["morphology"] = card.get("morphology") or ""
    texts["usage"] = card.get("usage_pattern") or ""
    return texts


def korean_checks(kind: str, card: dict) -> dict:
    """Hanja, annotations or romanization in Korean strings; word-stem leaks."""
    texts = korean_strings(kind, card)
    hanja = [k for k, v in texts.items() if KANJI.search(v)]
    annotated = [k for k, v in texts.items() if ANNOTATION.search(v)]
    result = {"ko_hanja": hanja, "ko_annotated": annotated}
    if kind != "sentence":
        head = re.sub(r"(하)?다$", "", headword(card).replace(" ", ""))
        senses = " ".join(senses_of(kind, card)).replace(" ", "")
        result["leaks"] = [head] if len(head) >= 2 and head in senses else []
        pron = card.get("pronunciation") or ""
        result["ko_pron_bad"] = bool(pron) and not re.fullmatch(
            r"\[[\uac00-\ud7af ]+\]", pron
        )
    return result


CHINESE = {Language.CHINESE_S, Language.CHINESE_T}
HANZI = re.compile(r"[\u3400-\u9fff]")
# Pinyin vowels with a tone mark: pinyin written into Chinese text.
TONE_MARKED = re.compile(r"[āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ]")
PINYIN = re.compile(r"[a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü']+")
PHRASE_PINYIN = re.compile(r"[a-zāáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜü' ,…]+")
# Common characters written only in Traditional: a Simplified card with one
# of these slipped into the other script. Not every one; a screen.
TRADITIONAL = set(
    "們個這來說話時會學東車書長門開關見對還過國後發點樣讓認識幾電語氣經頭與為"
    "實現體從貓買賣錢愛聽寫讀遠進運動問題號歲歡漢義應單線紅紙網絡雙難頁風飛館"
    "馬魚鳥麼黃齊龍劃區華師帶幫廣張當戰護邊週隊陽際雜雲響傳價優兒內兩農鄉醫廳"
    "樂歷灣燈爾獨環產畫異盡監盤眾礎確視親記設該誰請課貝負財貨質貴費賽軍較輕輛"
    "輸辦遲適選郵鄰鐘錯閱陳隨險雖雞離靜韓題顏類飯飲餓驗髮鬧鮮麗黨覺換壞鬆舊"
)


def hangul_share(text: str) -> float:
    """Hangul's share of the text's letters (Hangul, CJK, Latin)."""
    letters = len(CJK.findall(text)) + len(LATIN_LETTER.findall(text))
    return len(HANGUL.findall(text)) / letters if letters else 0.0


def chinese_native_ok(text: str, native: Language) -> bool:
    """Whether a native field of a Chinese card is in ``native``: a Korean one
    mostly Hangul (it quotes Chinese words), an English one not mostly CJK."""
    if native is Language.KOREAN:
        return hangul_share(text) >= 0.4
    return not mostly_cjk(text)


def phrase_pinyin(card: dict) -> tuple[str, str]:
    """A Chinese phrase card's pinyin and the usage note after it: the prompt
    puts the pinyin first in ``usage_pattern``, then " · " and the note."""
    pinyin, _, note = (card.get("usage_pattern") or "").partition(" · ")
    return pinyin.strip(), note.strip()


def chinese_strings(kind: str, card: dict) -> dict[str, str]:
    """A Chinese card's target-language strings, by field (no pinyin)."""
    texts = korean_strings(kind, card)
    if kind == "phrase":
        texts["usage"] = phrase_pinyin(card)[1]
    if kind != "sentence":
        for i, e in enumerate(card.get("examples", [])):
            texts |= {
                f"highlight{i}.{j}": h for j, h in enumerate(e.get("highlights") or [])
            }
    return texts


_PYPINYIN = None


def pypinyin_reading(text: str) -> str | None:
    """``text`` in toned pinyin by pypinyin, syllables joined; None without it."""
    global _PYPINYIN
    if _PYPINYIN is None:
        try:
            import pypinyin
        except ImportError:
            _PYPINYIN = False
        else:
            _PYPINYIN = pypinyin
    if not _PYPINYIN:
        return None
    return "".join(_PYPINYIN.lazy_pinyin(text, style=_PYPINYIN.Style.TONE))


def chinese_checks(kind: str, card: dict) -> dict:
    """Pinyin, annotations or Traditional characters in Chinese strings; the
    pronunciation's shape and pypinyin's reading (a list to read); leaks."""
    texts = chinese_strings(kind, card)
    result = {
        "zh_annotated": [k for k, v in texts.items() if ANNOTATION.search(v)],
        "zh_pinyin": [k for k, v in texts.items() if TONE_MARKED.search(v)],
        "zh_traditional": sorted(
            {c for v in texts.values() for c in v if c in TRADITIONAL}
        ),
        # Chinese fields written in the native language: Hangul, or more
        # Latin letters than characters.
        "zh_not_chinese": [
            k
            for k, v in texts.items()
            if HANGUL.search(v)
            or (v and len(LATIN_LETTER.findall(v)) > len(HANZI.findall(v)))
        ],
    }
    if kind == "sentence":
        return result
    head = headword(card)
    senses = " ".join(senses_of(kind, card))
    if kind == "phrase":
        # A phrase's parts between its slots; one character alone is no leak.
        parts = [p for p in re.split(r"…+|某人|某事", head) if len(p) >= 2]
        result["leaks"] = [p for p in parts if p in senses]
    else:
        result["leaks"] = [head] if head in senses else []
    pron = (
        phrase_pinyin(card)[0]
        if kind == "phrase"
        else (card.get("pronunciation") or "").strip()
    )
    # A phrase's pinyin may have spaces between words.
    shape = PINYIN if kind == "word" else PHRASE_PINYIN
    result["zh_pron_bad"] = not shape.fullmatch(pron)
    theirs = pypinyin_reading("".join(HANZI.findall(head)))
    ours = re.sub(r"[' ,…]", "", pron).lower()
    result["zh_pron_differs"] = (
        [f"{head}:{pron}≠{theirs}"] if theirs and ours != theirs else []
    )
    return result


_SUDACHI = None


def sudachi_readings(text: str) -> list[tuple[int, int, str]]:
    """(begin, end, hiragana reading) of each token of ``text``, by SudachiPy."""
    global _SUDACHI
    if _SUDACHI is None:
        try:
            from sudachipy import Dictionary, SplitMode
        except ImportError:
            raise SystemExit(
                "Japanese targets need SudachiPy: uv run --with sudachipy "
                "--with sudachidict_core python …/compare_prompts.py …"
            ) from None
        _SUDACHI = Dictionary(dict="core").tokenizer(mode=SplitMode.C)
    return [
        (m.begin(), m.end(), hiragana(m.reading_form()))
        for m in _SUDACHI.tokenize(text)
    ]


def reading_groups(text: str) -> list[tuple[int, int, str | None]]:
    """(begin, end, reading) over ``plain(text)``: an annotation's characters
    with its reading, every other character as itself, a kanji without a
    reading as None."""
    groups: list[tuple[int, int, str | None]] = []
    pos = last = 0

    def loose(chunk: str) -> None:
        nonlocal pos
        for ch in chunk:
            groups.append((pos, pos + 1, None if KANJI.match(ch) else ch))
            pos += 1

    for m in ANNOTATION.finditer(text):
        loose(text[last : m.start()])
        base, reading = m.groups()
        groups.append((pos, pos + len(base), reading))
        pos += len(base)
        last = m.end()
    loose(text[last:])
    return groups


def reading_mismatches(text: str) -> list[str]:
    """Words whose annotated reading differs from SudachiPy's ("今日:こんにち≠きょう").

    Compared over the shortest stretch where token and annotation boundaries
    meet, and only where every kanji has a reading. SudachiPy errs too
    (counters, words with two readings): read the list, don't count it as
    wrong.
    """
    flat = plain(text)
    groups = reading_groups(text)
    by_end = {end: k for k, (_, end, _) in enumerate(groups)}
    found, start, first, theirs = [], 0, 0, ""
    for _, end, reading in sudachi_readings(flat):
        theirs += reading
        if end not in by_end:
            continue
        span = flat[start:end]
        ours = [r for _, _, r in groups[first : by_end[end] + 1]]
        first, start, got = by_end[end] + 1, end, theirs
        theirs = ""
        if not KANJI.search(span) or None in ours:
            continue
        mine = hiragana("".join(r for r in ours if r is not None))
        if mine != got and mine not in READING_ALTERNATES.get(span, ()):
            found.append(f"{span}:{mine}≠{got}")
    return found


def japanese_strings(kind: str, card: dict) -> dict[str, str]:
    """The card's Japanese fields, which must carry readings, by name."""
    if kind == "sentence":
        texts = {"target_sentence": card["target_sentence"]}
        for i, p in enumerate(card.get("phrases") or []):
            texts |= {f"phrase{i}": p["phrase"], f"phrase_example{i}": p["example"]}
        return texts
    senses = [card["core_meaning"], *card.get("supporting_meanings", [])]
    texts = {
        f"target_text{i}": s.get("target_text") or "" for i, s in enumerate(senses)
    }
    for i, e in enumerate(card.get("examples", [])):
        texts[f"example{i}"] = e["sentence"]
        texts |= {
            f"highlight{i}.{j}": h for j, h in enumerate(e.get("highlights") or [])
        }
    lists = {k: card.get(k) or [] for k in ("collocations", "associations")}
    texts |= {f"{k[:-1]}{i}": c for k, cs in lists.items() for i, c in enumerate(cs)}
    texts |= {k: card[k] for k in ("morphology", "usage_pattern") if card.get(k)}
    if kind == "phrase":
        texts["phrase"] = card["phrase"]
    return texts


JLPT = {"N5", "N4", "N3", "N2", "N1"}


def japanese_checks(kind: str, card: dict) -> dict:
    """Readings on a Japanese card: every kanji annotated, readings in kana
    over kanji only, and the readings SudachiPy disagrees with."""
    texts = japanese_strings(kind, card)
    annotations = [m for t in texts.values() for m in ANNOTATION.finditer(t)]
    result = {
        # Fields with a kanji outside any annotation (a phrase is plain).
        "furigana_missing": [
            k
            for k, t in texts.items()
            if k != "phrase" and KANJI.search(ANNOTATION.sub("", t))
        ],
        # Brackets around words without a reading (<やってしまいました>): the
        # card drops them, but they show the model mixing up its markup.
        "bracket_stray": [
            k for k, t in texts.items() if re.search("[<>]", ANNOTATION.sub("", t))
        ],
        # The gate (user, 2026-12-03): example sentences and their highlights
        # must carry every reading; elsewhere a missing one is accepted.
        "furigana_missing_examples": [
            k
            for k, t in texts.items()
            if re.match(r"(example|highlight|target_sentence|phrase_example)", k)
            and KANJI.search(ANNOTATION.sub("", t))
        ],
        # A reading not in kana, or kana inside the annotated part (ruby over
        # okurigana: <食べ:たべ>る).
        "reading_bad": [
            m.group(0)
            for m in annotations
            if not KANA_ONLY.match(m.group(2)) or KANA.search(m.group(1))
        ],
        "reading_mismatch": sorted(
            {w for t in texts.values() for w in reading_mismatches(t)}
        ),
    }
    if kind == "sentence":
        return result
    pron = card.get("pronunciation") or ""
    head = card.get("lemma") or card.get("phrase") or ""
    sudachi = "".join(r for _, _, r in sudachi_readings(head)) if head else ""
    return result | {
        "level_bad": card.get("difficulty") not in JLPT,
        # The lemma is typed on the spelling card and finds duplicates: no readings.
        "lemma_annotated": "<" in head,
        # Hiragana for a lemma with kanji; null for one written all in kana.
        "pron_bad": kind == "word"
        and (
            (bool(KANJI.search(head)) and not KANA_ONLY.match(pron))
            or (bool(pron) and not KANA_ONLY.match(pron))
        ),
        "pron_mismatch": kind == "word"
        and bool(pron)
        and hiragana(pron) != sudachi
        and hiragana(pron) not in READING_ALTERNATES.get(head, ()),
        # A verb's group (五段, 一段, する, 来る) or an adjective's い/な.
        "group_missing": kind == "word"
        and (
            (
                card.get("part_of_speech") == "verb"
                and not re.search(
                    r"五段|一段|不規則|する|来る|サ変|カ変",
                    plain(card.get("morphology") or ""),
                )
            )
            or (
                card.get("part_of_speech") == "adjective"
                and not re.search(r"[いな]形容詞", plain(card.get("morphology") or ""))
            )
        ),
    }


def japanese_leaks(head: str, senses: list[str]) -> list[str]:
    """A kanji of the headword in its definitions (one word family), or the
    whole headword when it is written in kana."""
    text = " ".join(plain(s) for s in senses)
    kanji = KANJI.findall(plain(head))
    if kanji:
        return [k for k in kanji if k in text]
    word = re.sub(r"[〜～（）()人もの]", "", plain(head))
    return [word] if len(word) >= 2 and word in text else []


def native_checks(card: dict, native: Language | None, target: Language) -> dict:
    """Bilingual cards: sense alignment, and native-language fields in that language.

    The script test works for natives written in CJK, and for an English and
    Spanish pair by their small words (a rough guess: confusions quote words
    of the other language); for others only the alignment is checked.
    """
    if native is None:
        return {}
    core = card["core_meaning"]
    split = lambda t: [s for s in re.split(r"[;；]", t or "") if s.strip()]
    cjk_native = native in {
        Language.CHINESE_S,
        Language.CHINESE_T,
        Language.JAPANESE,
        Language.KOREAN,
    }
    latin_pair = {native, target} <= set(STOPWORDS)
    hook = card.get("etymology_or_memory")
    fields = {"native_text": core.get("native_text")}
    fields |= {
        f"translation{i}": e.get("translation")
        for i, e in enumerate(card.get("examples", []))
    }
    fields |= {f"confusion{i}": c for i, c in enumerate(card.get("confusions") or [])}
    fields["memory"] = hook
    fields |= {
        f"issue_note{i}": issue.get("note")
        for i, issue in enumerate(card.get("input_issues") or [])
    }
    not_native = []
    if target is Language.KOREAN:
        # Hangul is Korean only: a native field written mostly in it is Korean.
        not_native = [k for k, v in fields.items() if v and mostly_hangul(v)]
        return {
            "target_native": not mostly_hangul(core.get("target_text") or ""),
            "misaligned": len(split(core.get("target_text")))
            != len(split(core.get("native_text"))),
            "not_native": not_native,
            "hook_null": not hook,
        }
    if target in CHINESE:
        not_native = [
            k for k, v in fields.items() if v and not chinese_native_ok(v, native)
        ]
        target_text = core.get("target_text") or ""
        return {
            "target_native": bool(HANGUL.search(target_text))
            or not mostly_cjk(target_text),
            "misaligned": len(split(core.get("target_text")))
            != len(split(core.get("native_text"))),
            "not_native": not_native,
            "hook_null": not hook,
        }
    if target is Language.JAPANESE:
        # Chinese and Japanese both write kanji: a Chinese field is wrong when
        # it reads as Japanese (kana), an English one when it is mostly CJK.
        wrong = looks_japanese if cjk_native else mostly_cjk
        not_native = [k for k, v in fields.items() if v and wrong(v)]
        target_text = core.get("target_text") or ""
        return {
            "target_native": not looks_japanese(target_text),
            "misaligned": len(split(core.get("target_text")))
            != len(split(core.get("native_text"))),
            "not_native": not_native,
            "hook_null": not hook,
        }
    if cjk_native:
        not_native = [
            k for k, v in fields.items() if v and not _in_native(k, v, native)
        ]
    elif latin_pair:
        # Spanish where English is wanted, or Chinese (DeepSeek, from the
        # prompt's Chinese examples). A field with any of the native
        # language's small words is taken as native: a native sentence that
        # quotes several target-language phrases still counts as written in it.
        native_words = STOPWORDS[native]
        not_native = [
            k
            for k, v in fields.items()
            if v
            and (
                (
                    written_in(v, {native, target}) is target
                    and not native_words & set(words(v))
                )
                or CJK.search(v)
            )
        ]
    target_text = core.get("target_text") or ""
    return {
        # The target-language definition written in the native language.
        "target_native": bool(CJK.search(target_text))
        if cjk_native
        else latin_pair and written_in(target_text, {native, target}) is native,
        "misaligned": len(split(core.get("target_text")))
        != len(split(core.get("native_text"))),
        "not_native": not_native,
        "hook_null": not hook,
    }


def is_native(text: str, native: Language, target: Language) -> bool:
    """Whether ``text`` looks written in the native language (see native_checks)."""
    if target is Language.KOREAN:
        return not mostly_hangul(text)
    if target in CHINESE:
        return chinese_native_ok(text, native)
    if target is Language.JAPANESE:
        if native in {Language.CHINESE_S, Language.CHINESE_T}:
            return bool(CJK.search(text)) and not looks_japanese(text)
        return not mostly_cjk(text)
    if native in {Language.CHINESE_S, Language.CHINESE_T, Language.KOREAN}:
        return bool(CJK.search(text))
    if native is Language.JAPANESE:
        return bool(KANA.search(text)) or (len(text) <= 8 and bool(CJK.search(text)))
    if {native, target} <= set(STOPWORDS):
        return not CJK.search(text) and (
            written_in(text, {native, target}) is not target
            or bool(STOPWORDS[native] & set(words(text)))
        )
    return True


def check_sentence(card: dict, item: dict, native: Language, target: Language) -> dict:
    """Screens for a sentence card: mirrored input, field language, phrase shape.

    Notes and phrases may be empty; their count is shown, not judged. A
    ``false_friend`` must not stand in the translation; ``expect_issue`` is
    the one input problem kind the card should report (none when absent).
    """
    sentence = card["target_sentence"]
    phrases = card.get("phrases") or []
    notes = card.get("notes") or []
    kinds = sorted({i["kind"] for i in card.get("input_issues") or []})
    expected = [item["expect_issue"]] if item.get("expect_issue") else []
    japanese = target is Language.JAPANESE
    no_spaces = japanese or target in CHINESE
    if no_spaces:
        # Compared without readings; a "word" is a character (no spaces).
        sentence = plain(sentence)
        words_of = lambda t: set(CJK.findall(plain(t)))
    else:
        words_of = lambda t: set(words(t))
    in_sentence = lambda p: plain(p["phrase"]).lower().rstrip(".") in sentence.lower()
    result = {
        "not_mirrored": sentence != item["text"],
        "native_not_native": not is_native(card["native_sentence"], native, target),
        "notes": len(notes),
        "notes_not_native": sum(not is_native(n, native, target) for n in notes),
        "notes_b1": sum("B1" in n or "B2" in n for n in notes),
        "phrases": len(phrases),
        "phrase_single_word": 0
        if no_spaces
        else sum(len(words(p["phrase"])) < 2 for p in phrases),
        # A phrase not found as written (a lemma such as "put off" for
        # "putting off" counts here too: read those).
        "phrase_not_in_sentence": sum(not in_sentence(p) for p in phrases),
        # An example that repeats most of the sentence's words.
        "example_copies": sum(
            len(words_of(p["example"]) & words_of(sentence))
            >= 0.7 * len(words_of(sentence))
            for p in phrases
        ),
        "phrase_tr_not_native": sum(
            not is_native(p["translation"], native, target) for p in phrases
        ),
        "issues": kinds,
        "issue_wrong": kinds != expected,
    }
    if japanese:
        result |= japanese_checks("sentence", card)
    if target is Language.KOREAN:
        result |= korean_checks("sentence", card)
    if target in CHINESE:
        result |= chinese_checks("sentence", card)
    if friend := item.get("false_friend"):
        result["friend_translated"] = friend.lower() in card["native_sentence"].lower()
    return result


STEM_PROSE = (
    "front", "back_brief", "back_detail", "meaning", "conditions", "derivation",
    "summary", "answer", "explanation",
)  # fmt: skip
MATH = re.compile(r"\\\(.*?\\\)|\\\[.*?\\\]", re.DOTALL)
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)
# A formula field opening with its own delimiter (`\\[4pt]` row spacing is fine).
DELIMITED = re.compile(r"^\s*(\\\(|\\\[|\$)|(\\\)|\\\]|\$)\s*$")
LATIN = re.compile(r"[A-Za-z]")


def _prose(card: dict) -> dict[str, str]:
    """The card's prose fields (steps joined), formulas and code taken out."""
    texts = {k: card[k] for k in STEM_PROSE if isinstance(card.get(k), str)}
    if card.get("steps"):
        texts["steps"] = "\n".join(card["steps"])
    for v in card.get("variables") or []:
        texts.setdefault("variables", "")
        texts["variables"] += v["description"] + "\n"
    return {k: CODE.sub(" ", MATH.sub(" ", t)) for k, t in texts.items()}


def _item_flagged(item: dict, issues: list[dict]) -> tuple[bool, bool]:
    """Auto items: a word or phrase card wanted but not offered, or offered unwanted.

    ``expect_item`` is ``word``, ``phrase`` or ``either`` (anything goes);
    missing means no word or phrase card should be offered.
    """
    want = item.get("expect_item")
    got = {
        i["kind"].removesuffix("_card") for i in issues if i["kind"].endswith("_card")
    }
    if want == "either" or item.get("card_type") != "auto":
        return False, False
    return bool(want) and want not in got, not want and bool(got)


def check_stem(card: dict, item: dict, issues: list[dict] | None = None) -> dict:
    """Screens for one STEM card. ``item["lang"]`` is the input's language."""
    item_missed, item_extra = _item_flagged(item, issues or [])
    prose = _prose(card)
    raw = "\n".join(
        v if isinstance(v, str) else "\n".join(v)
        for k, v in card.items()
        if k in (*STEM_PROSE, "steps") and v
    )
    wrong_language = []
    for name, text in prose.items():
        cjk = len(CJK.findall(text))
        latin = len(LATIN.findall(text))
        # A few Latin letters alone are units ("2 s，20 m/s"), not English.
        if item["lang"] == "zh" and latin >= 10 and cjk < 0.3 * (cjk + latin):
            wrong_language.append(name)
        if item["lang"] == "en" and cjk:
            wrong_language.append(name)
    tags = card.get("tags") or []
    every = "\n".join(prose.values())
    front = card.get("front", "")
    return {
        "wrong_language": wrong_language,
        # The description and its labels follow the card's language (user,
        # 2026-12-02: the image model draws Chinese labels cleanly).
        "image_wrong_language": bool(card.get("image_description"))
        and bool(CJK.search(card["image_description"])) != (item["lang"] == "zh"),
        "front_bold": "**" in front,
        "two_questions": len(re.findall(r"[?？]", front))
        + bool(re.search(r"\band (what|how|why)\b", front))
        > 1,
        # `$` used as a formula delimiter, not an amount.
        "dollar_math": bool(re.search(r"\$\$|\$[^$\d\s][^$\n]*\$", raw)),
        "unbalanced_math": raw.count("\\(") != raw.count("\\)")
        or raw.count("\\[") != raw.count("\\]"),
        "raw_html": sorted(set(re.findall(r"</?([a-zA-Z]+)[^>]*>", every))),
        "md_image": "![" in raw,
        "tags_bad": not 2 <= len(tags) <= 4
        or any(w[:1].islower() for t in tags for w in t.split()),
        "image_wanted": bool(card.get("image_description")),
        # Diagram items (stem-diagram.json): a picture the item needs, or not.
        "image_missed": item.get("expect_image") == "yes"
        and not card.get("image_description"),
        "image_extra": item.get("expect_image") == "no"
        and bool(card.get("image_description")),
        "table": bool(re.search(r"^\s*\|.*\|\s*$", raw, re.MULTILINE)),
        "list": bool(re.search(r"^\s*([-*+]|\d+[.)])\s", raw, re.MULTILINE)),
        "code": "`" in raw,
        "bold": "**" in raw,
        "newlines": raw.count("\n"),
        "brief_len": len(
            card.get("back_brief") or card.get("summary") or card.get("meaning") or ""
        ),
        "detail_len": len(card.get("back_detail") or card.get("derivation") or ""),
        # The app wraps latex in \[…\] and each symbol in \(…\): its own break them.
        "latex_delimited": any(
            DELIMITED.search(t)
            for t in [
                card.get("latex") or "",
                *(v.get("symbol", "") for v in card.get("variables") or []),
            ]
        ),
        "variables_n": len(card.get("variables") or []),
        "conditions_len": len(card.get("conditions") or ""),
        "steps_n": len(card.get("steps") or []),
        "step_max_len": max((len(s) for s in card.get("steps") or []), default=0),
        # Steps are edited one per line: a break inside one splits it on save.
        "step_broken": any("\n" in s for s in card.get("steps") or []),
        # Example cards: a short final answer, a 2–4 line explanation, and a
        # front that doesn't give the answer away.
        "answer_len": len(card.get("answer") or ""),
        "expl_len": len(card.get("explanation") or ""),
        "expl_lines": len(
            [x for x in (card.get("explanation") or "").splitlines() if x.strip()]
        ),
        "answer_in_front": len(card.get("answer") or "") >= 2
        and (card.get("answer") or "").strip() in front,
        # Auto items: the word or phrase card offered, against the expected one.
        "item_missed": item_missed,
        "item_extra": item_extra,
        # Auto items: the type the classifier chose, against the expected one.
        "type_wrong": bool(item.get("expect_type"))
        and card.get("card_type") not in item["expect_type"].split("|"),
    }


def check(
    kind: str,
    card: dict,
    item: dict,
    cefr: dict[str, str] | None,
    native: Language | None = None,
    target: Language = Language.ENGLISH,
) -> dict:
    head = headword(card)
    senses = senses_of(kind, card)
    hint = card.get("production_hint") or ""
    ipa = (card.get("pronunciation") or "").strip("/")
    context = (item.get("context") or "").strip()
    rest = [e["sentence"] for e in card.get("examples", []) if e["sentence"] != context]
    bilingual = native is not None
    if not bilingual:
        # On a bilingual card these are in the native language: not screened.
        rest += card.get("confusions") or []
        rest.append(card.get("etymology_or_memory") or "")
    verb = (
        card.get("part_of_speech") in {"verb", "phrasal verb"}
        if kind == "word"
        else bool(item.get("verb"))
    )
    # A card for an inflected form names its base word ("the plural of child").
    base = re.match(r"the [a-z ]+ of (\w+)", senses[0]) if senses else None
    result = {
        "leaks": [
            w
            for w in leaks(head, " ".join(senses)) + leaks(head, hint)
            if not base or w != base.group(1)
        ],
        "above_b1": [],
        "above_b1_rest": [],
        "unlisted": [],
        "style_bad": any(s[:1].isupper() or s.endswith((".", "。")) for s in senses),
        # Case is style_bad's business; here only the missing "to".
        "verb_no_to": sum(not s.lower().startswith("to ") for s in senses)
        if verb and not base and target is Language.ENGLISH
        else 0,
        "senses": len(senses),
        "longest_sense": max((len(words(s)) for s in senses), default=0),
        "ipa_mixed": cefr is not None and ("." in ipa or "əʊ" in ipa or "ɒ" in ipa),
        # Highlights the card can't mark in their sentence (a split phrasal
        # verb needs one item per part: "turn" and "down" in "turn it down";
        # a Japanese one may leave out the sentence's readings).
        "highlight_missing": sum(
            any(
                common.annotated_phrase(e["sentence"], h) not in e["sentence"]
                for h in e.get("highlights") or []
            )
            or not e.get("highlights")
            for e in card.get("examples", [])
        ),
    } | native_checks(card, native, target)
    if target is Language.JAPANESE:
        examples = card.get("examples", [])
        result |= japanese_checks(kind, card) | {
            "leaks": japanese_leaks(head, senses),
            "longest_sense": max((len(plain(s)) for s in senses), default=0),
            # Missing as written but there once readings are taken out: matching
            # highlights without readings in code would save these.
            "highlight_plain_only": sum(
                any(
                    h not in e["sentence"] and plain(h) in plain(e["sentence"])
                    for h in e.get("highlights") or []
                )
                for e in examples
            ),
        }
    if target is Language.KOREAN:
        result |= korean_checks(kind, card)
    if target in CHINESE:
        result |= chinese_checks(kind, card) | {
            "longest_sense": max((len(s) for s in senses), default=0),
        }
    if target is Language.SPANISH:
        # Cards use Latin American Spanish (the voice is es-US): /s/ for z
        # and c before e or i, never Spain's /θ/, and no vosotros or words
        # mostly said in Spain in the examples and collocations.
        spanish = " ".join(
            [e["sentence"] for e in card.get("examples", [])]
            + (card.get("collocations") or [])
        ).lower()
        result |= {
            "ipa_theta": "θ" in ipa,
            # Confusions naming a country or region (the prompt allows two cases).
            "regional": any(
                re.search(REGIONS, c) for c in card.get("confusions") or []
            ),
            # Between slashes the IPA is phonemic: /b d ɡ/, not [β ð ɣ].
            "ipa_allophone": bool(re.search("[βðɣ]", ipa)),
            "spain_only": re.findall(SPAIN_ONLY, spanish),
            "gender_missing": card.get("part_of_speech") == "noun"
            and not re.search(
                r"masc|fem|\b[mf]\.|\b(el|la)\b",
                (card.get("morphology") or "").lower(),
            ),
        }
    if target is Language.FRENCH:
        # Cards use the French of France: /ʁ/, no stress mark (French words
        # carry none), a gender on every noun, a region only where the
        # prompt allows one.
        result |= {
            "ipa_stress": "ˈ" in ipa,
            "ipa_r": "r" in ipa,
            "ipa_dot": "." in ipa,
            "regional": any(
                re.search(FRENCH_REGIONS, c) for c in card.get("confusions") or []
            ),
            "gender_missing": card.get("part_of_speech") == "noun"
            and not re.search(
                r"masc|fém|\b[mf]\.|\b(le|la|un|une)\b|阳性|阴性|陽性|陰性",
                (card.get("morphology") or "").lower(),
            ),
        }
    if target is Language.GERMAN:
        # Cards use the German of Germany: /ʁ/, a stress mark (German words
        # carry one), der/die/das on every noun, capitalized nouns, a region
        # only where the prompt allows one.
        result |= {
            "ipa_r": "r" in ipa,
            "ipa_dot": "." in ipa,
            # Words of two or more vowel groups need a stress mark.
            "ipa_no_stress": "ˈ" not in ipa
            and len(re.findall(r"[aeiouyɛɪʊɔœøəɐ]+", ipa)) > 1,
            "regional": any(
                re.search(GERMAN_REGIONS, c) for c in card.get("confusions") or []
            ),
            "gender_missing": card.get("part_of_speech") == "noun"
            and not re.search(
                r"\b(der|die|das)\b|masc|fem|neut|阳性|阴性|中性|陽性|陰性",
                (card.get("morphology") or "").lower(),
            ),
            "noun_lower": card.get("part_of_speech") == "noun" and head[:1].islower(),
        }
    if friend := item.get("false_friend"):
        # A whole word for Latin script ("carpeta" holds "carpet").
        pattern = re.compile(
            rf"\b{re.escape(friend)}\b" if friend.isascii() else re.escape(friend),
            re.IGNORECASE,
        )
        result["friend_missed"] = not any(
            pattern.search(c) for c in card.get("confusions") or []
        )
        result["friend_translated"] = bool(
            pattern.search(card["core_meaning"]["native_text"])
        )
    if cefr is not None:
        screened_hint = "" if bilingual else hint
        main, unlisted = screened(
            words(" ".join(senses) + " " + screened_hint), head, cefr
        )
        other, unlisted_rest = screened(words(" ".join(rest)), head, cefr)
        result |= {
            "above_b1": main,
            "above_b1_rest": other,
            "unlisted": sorted(set(unlisted) | set(unlisted_rest)),
        }
    return result


def baseline_reader(base: Path):
    def read(package: str, filename: str) -> str:
        override = base / package.rsplit(".", 1)[1] / filename
        if override.is_file():
            return override.read_text(encoding="utf-8")
        return real_read_prompt(package, filename)

    return read


async def run_once(args, native, target, items, sem, cefr) -> list[dict]:
    shared = {
        "native_language": native,
        "target_language": target,
        "text_model": args.model,
        "text_service": args.text_service(),
        "tts_service": None,
    }
    word_c = WordCollection(None, **shared, image_service=None)
    phrase_c = PhraseCollection(None, **shared)
    sentence_c = SentenceCollection(None, **shared)

    async def stem(item: dict) -> dict:
        collection = StemCollection(
            None,
            # "auto": the app classifies first, as the web app's Auto does.
            card_type=None
            if item["card_type"] == "auto"
            else CardType(item["card_type"]),
            text_model=args.model,
            text_service=shared["text_service"],
            reasoning_effort=args.stem_effort,
            # As the web app sends it: the language the learner is learning.
            target_language=Language(item.get("target", "English")),
        )
        model = await collection.generate_model(item["text"])
        card = model.model_dump(mode="json", exclude_none=True)
        issues = [i.model_dump() for i in model.input_issues]
        return {
            **item,
            "cards": [card],
            "issues": issues,
            "html": collection._build_note_data(model, None),
            "checks": [check_stem(card, item, issues)],
        }

    async def one(item: dict) -> dict:
        kind, text, context = item["kind"], item["text"], item.get("context")
        out = {**item}
        async with sem:
            raw: list[str] = []
            RAW_ANSWERS.set(raw)
            try:
                if kind == "stem":
                    return await stem(item)
                if kind == "sentence":
                    cards = await sentence_c.generate_cards(text)
                else:
                    collection = word_c if kind == "word" else phrase_c
                    cards = await collection.generate_cards(text, context=context)
            except Exception as exc:
                return {**out, "error": str(exc)[:300], "raw": raw}
        dumped = [c.model.model_dump(exclude_none=True) for c in cards]
        return {
            **out,
            "cards": dumped,
            "checks": [
                check_sentence(c, item, native, target)
                if kind == "sentence"
                else check(
                    kind, c, item, cefr, None if native is target else native, target
                )
                for c in dumped
            ],
        }

    return list(await asyncio.gather(*(one(item) for item in items)))


def summarize_native(rows: list[dict], checks: list[dict]) -> None:
    """The bilingual screens of one group."""
    print(
        f"{'':19}target_native={sum(c['target_native'] for c in checks)} "
        f"misaligned={sum(c['misaligned'] for c in checks)} "
        f"not_native={sum(bool(c['not_native']) for c in checks)} "
        f"hook_null={sum(c['hook_null'] for c in checks)}"
    )
    friends = [r for r in rows if r.get("false_friend") and r.get("checks")]
    if friends:
        # Per item: one false friend is enough in any of its records.
        print(
            f"{'':19}false friends: missed="
            f"{sum(all(c['friend_missed'] for c in r['checks']) for r in friends)}"
            f"/{len(friends)} as translation="
            f"{sum(any(c['friend_translated'] for c in r['checks']) for r in friends)}"
        )
    seen = Counter(re.sub(r"\d", "", k) for c in checks for k in c["not_native"])
    if seen:
        print(f"{'':19}not_native: {dict(seen)}")
    if "ipa_theta" in checks[0]:
        print(
            f"{'':19}ipa_theta={sum(c['ipa_theta'] for c in checks)} "
            f"ipa_allophone={sum(c['ipa_allophone'] for c in checks)} "
            f"regional={sum(c['regional'] for c in checks)} "
            f"spain_only={sum(bool(c['spain_only']) for c in checks)} "
            f"{dict(Counter(w for c in checks for w in c['spain_only']))} "
            f"gender_missing={sum(c['gender_missing'] for c in checks)}"
        )


def summarize_japanese(checks: list[dict]) -> None:
    """Readings of a Japanese target's cards (see japanese_checks)."""
    if not checks or "furigana_missing" not in checks[0]:
        return
    flags = (
        "furigana_missing_examples", "furigana_missing", "bracket_stray", "reading_bad", "reading_mismatch", "level_bad",
        "lemma_annotated", "pron_bad", "pron_mismatch", "group_missing",
        "highlight_plain_only",
    )  # fmt: skip
    print(
        f"{'':19}readings: "
        + " ".join(
            f"{k}={sum(bool(c[k]) for c in checks)}" for k in flags if k in checks[0]
        )
    )
    missing = Counter(
        re.sub(r"\d.*", "", k) for c in checks for k in c["furigana_missing"]
    )
    if missing:
        print(f"{'':19}furigana_missing: {dict(missing)}")
    for key in ("reading_bad", "reading_mismatch"):
        seen = Counter(w for c in checks for w in c[key])
        if seen:
            print(f"{'':19}{key}: {dict(seen.most_common(30))}")


def summarize_sentences(name: str, results: list[dict]) -> None:
    counts = (
        "not_mirrored", "native_not_native", "notes_not_native", "notes_b1",
        "phrase_single_word", "phrase_not_in_sentence", "example_copies",
        "phrase_tr_not_native", "issue_wrong",
    )  # fmt: skip
    for group in sorted({r.get("group", "test") for r in results}):
        rows = [r for r in results if r.get("group", "test") == group]
        checks = [c for r in rows for c in r.get("checks", [])]
        n = max(1, len(checks))
        print(
            f"{name:9} {group:8} cards={len(checks):3} "
            f"errors={sum('error' in r for r in rows)} "
            f"notes_avg={sum(c['notes'] for c in checks) / n:.2f} "
            f"phrases_avg={sum(c['phrases'] for c in checks) / n:.2f} "
            + " ".join(f"{k}={sum(bool(c[k]) for c in checks)}" for k in counts)
        )
        wrong = Counter(
            f"{r['text'][:30]}→{c['issues']}"
            for r in rows
            for c in r.get("checks", [])
            if c["issue_wrong"]
        )
        if wrong:
            print(f"{'':19}issue_wrong: {dict(wrong)}")
        summarize_japanese(checks)
        summarize_korean(checks)
        summarize_chinese(checks)
        friends = [c for c in checks if "friend_translated" in c]
        if friends:
            print(
                f"{'':19}false friend as translation="
                f"{sum(c['friend_translated'] for c in friends)}/{len(friends)}"
            )
        for r in rows:
            if "error" in r:
                print(f"{'':19}error on {r['text']!r}: {r['error'][:120]}")


def _print_steps(checks: list[dict], n: int) -> None:
    """Procedure and example cards: steps, and an example's answer and explanation."""
    if any(c.get("steps_n") for c in checks):
        print(
            f"{'':19}steps: "
            f"avg={sum(c['steps_n'] for c in checks) / n:.1f}"
            f" max={max(c['steps_n'] for c in checks)}"
            f" longest_step={max(c['step_max_len'] for c in checks)}"
            f" step_broken={sum(c['step_broken'] for c in checks)}"
            f" conditions_avg={sum(c['conditions_len'] for c in checks) / n:.0f}"
        )
    if any(c.get("answer_len") for c in checks):
        print(
            f"{'':19}example: "
            f"answer_avg={sum(c['answer_len'] for c in checks) / n:.0f}"
            f" answer_max={max(c['answer_len'] for c in checks)}"
            f" expl_avg={sum(c['expl_len'] for c in checks) / n:.0f}"
            f" expl_max={max(c['expl_len'] for c in checks)}"
            f" expl_lines={sorted(Counter(c['expl_lines'] for c in checks).items())}"
            f" answer_in_front={sum(c['answer_in_front'] for c in checks)}"
        )


def summarize_stem(name: str, results: list[dict]) -> None:
    flags = (
        "dollar_math", "unbalanced_math", "md_image", "tags_bad", "image_wanted",
        "image_wrong_language", "image_missed", "image_extra", "front_bold",
        "two_questions", "item_missed", "item_extra",
    )  # fmt: skip
    shapes = ("table", "list", "code", "bold")
    for group in sorted({r.get("group", "test") for r in results}):
        rows = [r for r in results if r.get("group", "test") == group]
        checks = [c for r in rows for c in r.get("checks", [])]
        n = max(1, len(checks))
        print(
            f"{name:9} {group:8} cards={len(checks):3} "
            f"errors={sum('error' in r for r in rows)} "
            f"wrong_language={sum(bool(c['wrong_language']) for c in checks)} "
            f"raw_html={sum(bool(c['raw_html']) for c in checks)} "
            + " ".join(f"{k}={sum(c[k] for c in checks)}" for k in flags)
        )
        print(
            f"{'':19}markdown: "
            + " ".join(f"{k}={sum(c[k] for c in checks)}" for k in shapes)
            + f" with_newlines={sum(c['newlines'] > 0 for c in checks)}"
            f" brief_avg={sum(c['brief_len'] for c in checks) / n:.0f}"
            f" detail_avg={sum(c['detail_len'] for c in checks) / n:.0f}"
        )
        if any(c["variables_n"] or c["latex_delimited"] for c in checks):
            print(
                f"{'':19}formula: "
                f"latex_delimited={sum(c['latex_delimited'] for c in checks)}"
                f" variables_avg={sum(c['variables_n'] for c in checks) / n:.1f}"
                f" conditions_avg={sum(c['conditions_len'] for c in checks) / n:.0f}"
            )
        _print_steps(checks, n)
        wrong = Counter(
            f"{r['text']}:{f}"
            for r in rows
            for c in r.get("checks", [])
            for f in c["wrong_language"]
        )
        if wrong:
            print(f"{'':19}wrong_language: {dict(wrong)}")
        typed = [r for r in rows if r.get("expect_type")]
        if typed:
            got = Counter(
                f"{r['text']} → {card['card_type']} (want {r['expect_type']})"
                for r, c in ((r, c) for r in typed for c in r.get("checks", []))
                if c["type_wrong"]
                for card in r["cards"][:1]
            )
            n_typed = sum(len(r.get("checks", [])) for r in typed)
            print(f"{'':19}type_wrong={sum(got.values())}/{n_typed}")
            for line, k in got.items():
                print(f"{'':21}{line} ×{k}")
        offered = Counter(
            f"{r['text']} → {i['kind']}: {i['correction']}"
            for r in rows
            for i in r.get("issues", [])
        )
        for line, k in offered.items():
            print(f"{'':19}offered {line} ×{k}")
        tags = Counter(t for c in checks for t in c["raw_html"])
        if tags:
            print(f"{'':19}raw_html: {dict(tags)}")
        for r in rows:
            if "error" in r:
                print(f"{'':19}error on {r['text']!r}: {r['error'][:120]}")


def summarize_korean(checks: list[dict]) -> None:
    """Korean screens: hanja or annotations in Korean strings, pronunciation shape."""
    if not checks or "ko_hanja" not in checks[0]:
        return
    print(
        f"{'':19}ko_hanja={sum(bool(c['ko_hanja']) for c in checks)} "
        f"ko_annotated={sum(bool(c['ko_annotated']) for c in checks)} "
        f"ko_pron_bad={sum(c.get('ko_pron_bad', False) for c in checks)}"
    )
    seen = Counter(re.sub(r"\d", "", k) for c in checks for k in c["ko_hanja"])
    if seen:
        print(f"{'':19}ko_hanja: {dict(seen)}")


def summarize_chinese(checks: list[dict]) -> None:
    """Chinese screens: pinyin, annotations or Traditional characters in the
    text, the pronunciation's shape, and pypinyin's other readings."""
    if not checks or "zh_pinyin" not in checks[0]:
        return
    print(
        f"{'':19}zh_annotated={sum(bool(c['zh_annotated']) for c in checks)} "
        f"zh_pinyin={sum(bool(c['zh_pinyin']) for c in checks)} "
        f"zh_traditional={sum(bool(c['zh_traditional']) for c in checks)} "
        f"zh_not_chinese={sum(bool(c['zh_not_chinese']) for c in checks)} "
        f"zh_pron_bad={sum(c.get('zh_pron_bad', False) for c in checks)} "
        f"zh_pron_differs={sum(bool(c.get('zh_pron_differs')) for c in checks)}"
    )
    for key in ("zh_pinyin", "zh_annotated", "zh_not_chinese"):
        seen = Counter(re.sub(r"\d.*", "", k) for c in checks for k in c[key])
        if seen:
            print(f"{'':19}{key}: {dict(seen)}")
    for key in ("zh_traditional", "zh_pron_differs"):
        seen = Counter(w for c in checks for w in c.get(key) or [])
        if seen:
            print(f"{'':19}{key}: {dict(seen.most_common(30))}")


def summarize(name: str, results: list[dict]) -> None:
    if results and results[0]["kind"] == "sentence":
        summarize_sentences(name, results)
        return
    for group in sorted({r.get("group", "test") for r in results}):
        rows = [r for r in results if r.get("group", "test") == group]
        checks = [c for r in rows for c in r.get("checks", [])]
        n = max(1, len(checks))
        print(
            f"{name:9} {group:8} cards={len(checks):3} "
            f"errors={sum('error' in r for r in rows)} "
            f"leaks={sum(bool(c['leaks']) for c in checks)} "
            f"above_b1={sum(bool(c['above_b1']) for c in checks)} "
            f"above_b1_rest={sum(bool(c['above_b1_rest']) for c in checks)} "
            f"style_bad={sum(c['style_bad'] for c in checks)} "
            f"verb_no_to={sum(c['verb_no_to'] for c in checks)} "
            f"senses_avg={sum(c['senses'] for c in checks) / n:.2f} "
            f"longest_sense_avg={sum(c['longest_sense'] for c in checks) / n:.1f} "
            f"ipa_mixed={sum(c['ipa_mixed'] for c in checks)} "
            f"highlight_missing={sum(c['highlight_missing'] for c in checks)}"
        )
        if checks and "misaligned" in checks[0]:
            summarize_native(rows, checks)
        summarize_japanese(checks)
        summarize_korean(checks)
        summarize_chinese(checks)
        # Items with an ``expect_lemma``: the first card's lemma, when it's another.
        expected = [r for r in rows if r.get("expect_lemma") and r.get("cards")]
        if expected:
            wrong = Counter(
                f"{r['text']}→{headword(r['cards'][0])}"
                for r in expected
                if headword(r["cards"][0]) != r["expect_lemma"]
            )
            print(
                f"{'':19}lemma_wrong={sum(wrong.values())}/{len(expected)}"
                + (f" {dict(wrong)}" if wrong else "")
            )
        for key in ("above_b1", "above_b1_rest", "leaks"):
            seen = Counter(w for c in checks for w in set(c[key]))
            if seen:
                print(f"{'':19}{key}: {dict(seen.most_common())}")
        for r in rows:
            if "error" in r:
                print(f"{'':19}error on {r['text']!r}: {r['error'][:120]}")
    unlisted = Counter(
        w for r in results for c in r.get("checks", []) for w in c["unlisted"]
    )
    if unlisted:
        print(
            f"{name:9} unlisted (in no CEFR list; check by eye): {dict(unlisted.most_common(20))}"
        )


real_acompletion = ai.acompletion
# The model's answers for the item being generated, kept in the output when
# the card fails so the answer's shape can be seen.
RAW_ANSWERS: contextvars.ContextVar[list[str] | None] = contextvars.ContextVar(
    "raw_answers", default=None
)


async def recording_acompletion(**kwargs):
    """The app's ``acompletion``, keeping each answer for the item being made."""
    response = await real_acompletion(**kwargs)
    if (raw := RAW_ANSWERS.get()) is not None:
        raw.append(response.choices[0].message.content or "")
    return response


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--items", type=Path, required=True)
    parser.add_argument(
        "--pair", help="native:target, e.g. English:English (not for STEM items)"
    )
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--baseline", type=Path)
    parser.add_argument("--runs", type=int, default=3)
    parser.add_argument(
        "--profile", help="text provider saved in settings.json; default: env keys"
    )
    parser.add_argument(
        "--model", help="default: the profile's model, or gemini-3.8-flash"
    )
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument(
        "--sentinels",
        action="store_true",
        help="only the items marked sentinel: a set's few typical items",
    )
    parser.add_argument(
        "--stem-thinking",
        help="reasoning_effort for STEM cards (e.g. high); default: as the app sends",
    )
    args = parser.parse_args()
    args.text_service = LiteLLMTextService
    # STEM thinks as the app does: medium, or the model's default on a custom endpoint.
    args.stem_effort = STEM_THINKING
    if args.profile:
        profiles = route_profiles(load_settings(), "text")
        if args.profile not in profiles:
            parser.error(f"no text profile {args.profile!r}; saved: {sorted(profiles)}")
        profile = profiles[args.profile]
        args.model = args.model or profile.model
        args.text_service = lambda: build_text_service(profile)
        args.stem_effort = stem_reasoning_effort(None, profile)
    args.model = args.model or "gemini/gemini-3.8-flash"
    if args.stem_thinking:
        args.stem_effort = args.stem_thinking

    logger.remove()
    ai.acompletion = recording_acompletion
    items = json.loads(args.items.read_text(encoding="utf-8"))["items"]
    stem = all(item["kind"] == "stem" for item in items)
    if not (args.pair or stem):
        parser.error("--pair is required for language cards")
    native, target = (
        Language(part) for part in (args.pair or "English:English").split(":")
    )
    # English definitions are screened for any native language: simple
    # English helps a bilingual card too, though there it is only a hint.
    # Sentence and STEM cards have no definitions to screen.
    sentences = all(item["kind"] in ("sentence", "stem") for item in items)
    cefr = load_cefr() if target is Language.ENGLISH and not sentences else None
    if args.sentinels:
        items = [item for item in items if item.get("sentinel")]
    args.out.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(args.concurrency)
    variants = [("baseline", baseline_reader(args.baseline))] if args.baseline else []
    variants.append(("new", real_read_prompt))
    results: dict[str, list[dict]] = {}
    for name, reader in variants:
        common.read_prompt = reader
        results[name] = []
        for run in range(args.runs):
            got = await run_once(args, native, target, items, sem, cefr)
            (args.out / f"{name}-{run}.json").write_text(
                json.dumps(got, ensure_ascii=False, indent=1), encoding="utf-8"
            )
            results[name] += got
    common.read_prompt = real_read_prompt
    for name, got in results.items():
        (summarize_stem if stem else summarize)(name, got)


if __name__ == "__main__":
    asyncio.run(main())
