from dataclasses import dataclass
from enum import StrEnum
from typing import Literal


class Language(StrEnum):
    """Supported languages for translations and definitions."""

    ENGLISH = "English"
    CHINESE_S = "Chinese(Simplified)"
    CHINESE_T = "Chinese(Traditional)"
    JAPANESE = "Japanese"
    FRENCH = "French"
    SPANISH = "Spanish"
    GERMAN = "German"
    KOREAN = "Korean"
    OTHER = "other"


# Targets whose prompts annotate characters with readings (<字:reading>), so
# cards render that text as ruby. Korean isn't one: Hangul reads as written,
# and its hanja go into the memory hook instead. Nor is Chinese: a character
# mostly has one reading, so only the learned word's `pronunciation` carries
# pinyin (docs/roadmap.md, Chinese).
RUBY_ANNOTATION_LANGUAGES = {Language.JAPANESE}

# Every target language the prompts cover, offered or not (`LANGUAGE_PAIRS`
# says which pairs a user can choose). Keep in sync with the
# `_LANGUAGE_TO_FILENAME` maps in collections/{word,sentence,phrase}/generator.py
# and give each a variety in `VARIETIES` (tests check both).
TARGET_LANGUAGES = (
    Language.ENGLISH,
    Language.FRENCH,
    Language.SPANISH,
    Language.GERMAN,
    Language.JAPANESE,
    Language.CHINESE_S,
    Language.CHINESE_T,
    Language.KOREAN,
)


@dataclass(frozen=True)
class Variety:
    """Which variety of a target language its cards teach.

    :param region: what prompts put in brackets after the language, e.g.
        "US" for "English (US)"; ``None`` when there is no variety to choose
        (Chinese is Simplified or Traditional; Japanese, Korean), so prompts
        name none.
    :param tag: its BCP 47 language tag, e.g. "en-US"; speech maps it to
        each provider's own locale.
    """

    region: str | None
    tag: str


# The one place that says which variety each target language is: prompts and
# speech both read it. Another variety (British English, Spain's Spanish)
# would be a target language of its own, not a parameter, so saved settings
# and notes keep their plain "English", "Spanish".
VARIETIES: dict[Language, Variety] = {
    Language.ENGLISH: Variety("US", "en-US"),
    Language.FRENCH: Variety("France", "fr-FR"),
    Language.SPANISH: Variety("Latin America", "es-419"),
    Language.GERMAN: Variety("Germany", "de-DE"),
    Language.JAPANESE: Variety(None, "ja-JP"),
    Language.CHINESE_S: Variety(None, "zh-CN"),
    Language.CHINESE_T: Variety(None, "zh-TW"),
    Language.KOREAN: Variety(None, "ko-KR"),
}


def variety_label(target: Language) -> str | None:
    """The language with its variety, e.g. "English (US)"; ``None`` when it
    has no variety to name."""
    region = VARIETIES[target].region
    return f"{target.value} ({region})" if region else None


def target_language_line(target: Language) -> str:
    """The user-message line naming the target language and its variety."""
    return f"Target language: {variety_label(target) or target.value}"


# How each native language joins close translations of one sense.
LIST_MARKS: dict[Language, str] = {
    Language.CHINESE_S: "、",
    Language.CHINESE_T: "、",
    Language.JAPANESE: "、",
    Language.SPANISH: ", ",
    Language.ENGLISH: ", ",
    Language.KOREAN: ", ",
}


def _list_mark(native: Language) -> str:
    return f"List mark for close translations: '{LIST_MARKS[native]}'."


_CHINESE_NOTE = (
    "Chinese borrows few words by sound, so a false friend is rare. Its "
    "speakers' mistakes come mostly from one Chinese word that covers two or "
    "more target-language words."
)
_LATIN_LOOKALIKES_NOTE = (
    "Its false friends are mostly look-alike words from Latin whose meaning differs."
)
# Chinese speakers read most kanji words' meaning at sight; what trips them
# is a word written with the same characters that means something else, the
# reading, and okurigana (docs/roadmap.md, Japanese).
_CHINESE_TO_JAPANESE_NOTE = (
    "Its false friends are Chinese words written with the same characters as "
    "a Japanese word, whose meaning differs; the false friend is that Chinese "
    "word, written as Chinese writes it. native_text never just copies the "
    "Japanese characters unless Chinese uses that word in the same meaning. "
    "Its speakers read most kanji words' meaning at sight; their mistakes "
    "come from those false friends, readings, okurigana, and a kanji drawn "
    "differently from its Chinese form where they really miswrite it. Only a "
    "word written in kanji can have a false friend, and most have none: most "
    "kanji words mean in Japanese what they mean in Chinese, and then "
    "confusions says nothing about Chinese."
)
# Korean writes its Sino-Korean words in Hangul, so Chinese speakers don't
# read them at sight as they do Japanese kanji; their false friends are the
# Chinese words written with the same characters as the hanja.
_CHINESE_TO_KOREAN_NOTE = (
    "Its false friends are Chinese words written with the same characters as "
    "a Sino-Korean word's hanja, whose meaning differs; the false friend is "
    "that Chinese word, written as Chinese writes it. native_text never just "
    "gives the hanja's Chinese word unless Chinese uses it in the same "
    "meaning. Only a Sino-Korean word can have a false friend, and most have "
    "none: most mean in Korean what their characters mean in Chinese, and "
    "then confusions says nothing about Chinese."
)

# English borrows few Chinese words and Chinese few English ones, so an
# English speaker's mistakes come from words, not look-alikes.
_ENGLISH_TO_CHINESE_NOTE = (
    "English and Chinese borrow few words from each other, so a false friend "
    "is rare and most Chinese words have none. Its speakers' mistakes come "
    "mostly from one English word that covers two or more Chinese words, and "
    "from measure words. confusions and etymology_or_memory are English "
    "sentences, also when they compare two Chinese words; Chinese appears "
    "only in the words they quote."
)
# The mirror of _CHINESE_TO_KOREAN_NOTE: a Korean speaker reads a Chinese
# word through the Sino-Korean word with the same hanja. A line saying a
# rarer or narrower Sino-Korean word is no false friend cut the real ones
# from 10 of 10 to 8 of 15 (新闻, 告诉, 汽车); some filler is accepted.
_KOREAN_TO_CHINESE_NOTE = (
    "Its false friends are Sino-Korean words whose hanja are the Chinese "
    "word's characters, whose meaning differs; the false friend is that Korean "
    "word, written in Hangul. native_text never just gives that Sino-Korean "
    "word unless Korean uses it in the same meaning. Only a word Korean also "
    "writes with these characters can have a false friend, and most have none: "
    "most mean in Chinese what their Sino-Korean word means, and then "
    "confusions says nothing about Korean. confusions and etymology_or_memory "
    "are Korean sentences, also when they compare two Chinese words; Chinese "
    "appears only in the words they quote."
)

# What a word card's user message says about each native language, per
# target language (target → native → note): where that native speaker's
# false friends and mistakes come from; `native_note_line` adds the list
# mark. Shared target-language prompts keep only general rules, so tuning
# one pair's cards changes only its note (docs/roadmap.md, 1.4.0 card text
# checks). A pair with no note gets the general rules (and the list mark, if
# any). Not for monolingual cards: their learner's native language is
# unknown. Measured 2026-12-01: no examples (next to the queried word,
# Claude Haiku wrote a note's example into most cards' confusions);
# Japanese "most English words have none" (without it, models named a
# loanword for nearly every word; in the Spanish note it cost real false
# friends, and Spanish had little filler without it).
NATIVE_NOTES: dict[Language, dict[Language, str]] = {
    Language.ENGLISH: {
        Language.CHINESE_S: _CHINESE_NOTE,
        Language.CHINESE_T: _CHINESE_NOTE,
        Language.JAPANESE: (
            "Its false friends are mostly katakana loanwords whose meaning "
            "changed in Japanese; most English words have none."
        ),
        Language.SPANISH: _LATIN_LOOKALIKES_NOTE,
        Language.KOREAN: (
            "Its false friends are mostly loanwords written in Hangul whose "
            "meaning changed in Korean; most English words have none."
        ),
    },
    Language.SPANISH: {
        Language.ENGLISH: _LATIN_LOOKALIKES_NOTE,
        Language.CHINESE_S: _CHINESE_NOTE,
        Language.CHINESE_T: _CHINESE_NOTE,
        Language.JAPANESE: (
            "Its false friends are katakana loanwords in everyday Japanese, "
            "nearly all from English, that look like a Spanish word but mean "
            "something else; the false friend is the katakana word as Japanese "
            "uses it, never an English word. Most Spanish words have none."
        ),
        Language.KOREAN: (
            "Its false friends are loanwords written in Hangul in everyday "
            "Korean, nearly all from English, that look like a Spanish word but "
            "mean something else; the false friend is the Hangul word as Korean "
            "uses it, never an English word. Most Spanish words have none."
        ),
    },
    Language.FRENCH: {
        Language.ENGLISH: (
            "Its false friends are mostly look-alike words, many borrowed from "
            "French or from Latin, whose meaning differs. confusions and "
            "etymology_or_memory are English sentences, also when they compare "
            "two French words; French appears only in the words they quote."
        ),
        Language.CHINESE_S: _CHINESE_NOTE,
        Language.CHINESE_T: _CHINESE_NOTE,
    },
    Language.GERMAN: {
        Language.ENGLISH: (
            "Most German words that look like an English word share its "
            "meaning and origin; a false friend is a look-alike whose meaning "
            "differs. confusions and "
            "etymology_or_memory are English sentences, also when they compare "
            "two German words; German appears only in the words they quote."
        ),
        Language.CHINESE_S: _CHINESE_NOTE,
        Language.CHINESE_T: _CHINESE_NOTE,
    },
    Language.JAPANESE: {
        Language.ENGLISH: (
            "Its false friends are katakana loanwords from English whose meaning "
            "changed in Japanese; the false friend is the English word. Only a "
            "katakana loanword can have one: a word written in kanji or "
            "hiragana has none, and most loanwords have none either."
        ),
        Language.CHINESE_S: _CHINESE_TO_JAPANESE_NOTE,
        Language.CHINESE_T: _CHINESE_TO_JAPANESE_NOTE,
    },
    Language.CHINESE_S: {
        Language.ENGLISH: _ENGLISH_TO_CHINESE_NOTE,
        Language.KOREAN: _KOREAN_TO_CHINESE_NOTE,
    },
    Language.CHINESE_T: {
        Language.ENGLISH: _ENGLISH_TO_CHINESE_NOTE,
        Language.KOREAN: _KOREAN_TO_CHINESE_NOTE,
    },
    Language.KOREAN: {
        Language.ENGLISH: (
            "Its false friends are loanwords from English written in Hangul "
            "whose meaning changed in Korean; the false friend is the English "
            "word. Only such a loanword can have one: a native Korean or "
            "Sino-Korean word has none, and most loanwords have none either."
        ),
        Language.CHINESE_S: _CHINESE_TO_KOREAN_NOTE,
        Language.CHINESE_T: _CHINESE_TO_KOREAN_NOTE,
    },
}


def native_note_line(native: Language, target: Language) -> str | None:
    """The word card's user-message line about the native language: the
    pair's note and the native list mark, or None with neither."""
    parts = [NATIVE_NOTES.get(target, {}).get(native)]
    parts.append(_list_mark(native) if native in LIST_MARKS else None)
    text = " ".join(p for p in parts if p)
    return f"Native-language note ({native.value}): {text}" if text else None


# What a phrase card's user message says about a native language, per target
# language (target → native → note), next to its list mark. Phrase cards keep
# no false-friend rule (user, 2026-12-01): few phrases have one, and asked for
# one, models made them up ("calofriarse" for call off), so the word notes'
# false-friend sentences stay off them.
_CHINESE_TO_JAPANESE_PHRASE_NOTE = (
    "Chinese and Japanese both write kanji: confusions and etymology_or_memory "
    "are Chinese sentences, also when they name a Japanese mistake or compare "
    "two Japanese phrases; Japanese appears only in the phrases they quote."
)
# Without it DeepSeek wrote about 6 in 15 Chinese speakers' Korean phrase
# cards' confusions or memory hooks in Korean (docs/roadmap.md, Korean).
_CHINESE_TO_KOREAN_PHRASE_NOTE = (
    "confusions, production_hint and etymology_or_memory are Chinese "
    "sentences, also when they compare two Korean phrases; Korean appears only "
    "in the phrases they quote."
)
_CHINESE_TO_GERMAN_PHRASE_NOTE = (
    "usage_pattern and associations are German, also where they say how a "
    "phrase is used or which region it belongs to; Chinese appears only in "
    "native_text, the example translations, production_hint, confusions and "
    "etymology_or_memory."
)
# Carried over from the word cards' notes, as for French and German.
_ENGLISH_TO_CHINESE_PHRASE_NOTE = (
    "confusions, production_hint and etymology_or_memory are English "
    "sentences, also when they compare two Chinese phrases; Chinese appears "
    "only in the phrases they quote."
)
_KOREAN_TO_CHINESE_PHRASE_NOTE = (
    "confusions, production_hint and etymology_or_memory are Korean "
    "sentences, also when they compare two Chinese phrases; Chinese appears "
    "only in the phrases they quote. usage_pattern is Chinese after its "
    "pinyin."
)
PHRASE_NOTES: dict[Language, dict[Language, str]] = {
    Language.CHINESE_S: {
        Language.ENGLISH: _ENGLISH_TO_CHINESE_PHRASE_NOTE,
        Language.KOREAN: _KOREAN_TO_CHINESE_PHRASE_NOTE,
    },
    Language.CHINESE_T: {
        Language.ENGLISH: _ENGLISH_TO_CHINESE_PHRASE_NOTE,
        Language.KOREAN: _KOREAN_TO_CHINESE_PHRASE_NOTE,
    },
    # Carried over from the French word cards, where DeepSeek and OpenAI
    # wrote English speakers' confusions in French without it.
    Language.FRENCH: {
        Language.ENGLISH: (
            "confusions, production_hint and etymology_or_memory are English "
            "sentences, also when they compare two French phrases; French "
            "appears only in the phrases they quote."
        ),
    },
    Language.GERMAN: {
        Language.ENGLISH: (
            "confusions, production_hint and etymology_or_memory are English "
            "sentences, also when they compare two German phrases; German "
            "appears only in the phrases they quote."
        ),
        Language.CHINESE_S: _CHINESE_TO_GERMAN_PHRASE_NOTE,
        Language.CHINESE_T: _CHINESE_TO_GERMAN_PHRASE_NOTE,
    },
    # Without it DeepSeek wrote about a third of these cards' confusions in
    # Japanese; with it about half as many (docs/roadmap.md, Japanese).
    Language.JAPANESE: {
        Language.CHINESE_S: _CHINESE_TO_JAPANESE_PHRASE_NOTE,
        Language.CHINESE_T: _CHINESE_TO_JAPANESE_PHRASE_NOTE,
    },
    Language.KOREAN: {
        Language.CHINESE_S: _CHINESE_TO_KOREAN_PHRASE_NOTE,
        Language.CHINESE_T: _CHINESE_TO_KOREAN_PHRASE_NOTE,
    },
}


def phrase_note_line(native: Language, target: Language) -> str | None:
    """The phrase card's user-message line about the native language: the
    pair's note, if any, and the native list mark, or None with neither."""
    parts = [PHRASE_NOTES.get(target, {}).get(native)]
    parts.append(_list_mark(native) if native in LIST_MARKS else None)
    text = " ".join(p for p in parts if p)
    return f"Native-language note ({native.value}): {text}" if text else None


_CHINESE_SENTENCE_NOTE = (
    "Chinese puts time, place and manner before the verb, a reason before "
    "its result, and every modifier, a long one too, before its noun; it "
    "marks neither articles, plurals nor tense. A sentence may invite none "
    "of these mistakes."
)

_CHINESE_TO_SPANISH_SENTENCE_NOTE = (
    "Chinese puts time, place and manner before the verb and every modifier, "
    "a long one too, before its noun, where Spanish puts most of them after; "
    "it marks neither articles, gender, plurals, person nor tense, so its "
    "speakers' mistakes come mostly from articles, agreement, verb endings "
    "(the preterite and the imperfect), and ser and estar. A sentence may "
    "invite none of these mistakes."
)

_CHINESE_TO_FRENCH_SENTENCE_NOTE = (
    "Chinese puts time, place and manner before the verb and every modifier, "
    "a long one too, before its noun, where French puts most of them after; "
    "it marks neither articles, gender, plurals, person nor tense, so its "
    "speakers' mistakes come mostly from articles (du, de la included), "
    "agreement, verb endings (the passé composé with être or avoir, and the "
    "imparfait), and object pronouns before the verb. A sentence may invite "
    "none of these mistakes."
)

# Chinese speakers read Japanese kanji words at sight, and their phrase
# cards' notes slipped into Japanese (PHRASE_NOTES).
_CHINESE_TO_JAPANESE_SENTENCE_NOTE = (
    "Chinese puts the verb before its object, where Japanese puts it last, "
    "and has neither particles nor verb endings; its speakers read most "
    "kanji words at sight, so their mistakes come mostly from particles, "
    "verb and adjective forms, polite or plain speech, and verbs Chinese "
    "says one way and Japanese another. native_sentence is natural Chinese, "
    "never Japanese kanji words copied over. Notes are Chinese sentences, "
    "also when they compare two Japanese words; Japanese appears only in "
    "the words they quote. A sentence may invite none of these mistakes."
)

_CHINESE_TO_KOREAN_SENTENCE_NOTE = (
    "Chinese puts the verb before its object, where Korean puts it last, and "
    "has neither particles nor verb endings, so its speakers' mistakes come "
    "mostly from particles, verb and adjective endings, the speech level, "
    "and verbs Chinese says one way and Korean another. A sentence may invite "
    "none of these mistakes."
)

# What a sentence card's user message says about each native language, per
# target language (target → native → note): where its word order and
# grammar differ from the target language's, so the notes name that native
# speaker's mistakes. Unlike NATIVE_NOTES (false friends, for words), and
# with no example sentences: next to the input, models copy a note's
# examples.
_CHINESE_TO_GERMAN_SENTENCE_NOTE = (
    "Chinese puts time, place and manner before the verb and every modifier, "
    "a long one too, before its noun, where German keeps the verb second and "
    "sends participles, infinitives, separable prefixes and the verb of a "
    "subordinate clause to the end; it marks neither articles, gender, case, "
    "plurals, person nor tense, so its speakers' mistakes come mostly from the "
    "verb's place, the article and the case after a verb or preposition "
    "(accusative or dative), adjective endings, haben or sein in the Perfekt, "
    "and reflexive pronouns. A word Austria or Switzerland uses in the "
    "sentence gets its own note, saying which word Germany uses. A sentence "
    "may invite none of these mistakes."
)

# Chinese answers a negative question by agreeing with it or not, as Korean
# and Japanese do: stated the right way round, as for those (an answer "by
# the fact" alone left a card with the answers reversed).
_ENGLISH_TO_CHINESE_SENTENCE_NOTE = (
    "English puts time and place after the verb, where Chinese puts them "
    "before it, and long modifiers after the noun, where Chinese puts every "
    "modifier, with 的, before it; English marks tense on the verb, where "
    "Chinese shows whether something is done or has changed with 了 or 过, or "
    "by time words alone. Its speakers' mistakes come mostly from that word "
    "order, 了 put on every past action, 不 or 没, measure words, 是 before an "
    "adjective, and answers to a negative question: Chinese says 对 to agree "
    "with the question, so 对 means it didn't happen, where English says no. "
    "Notes are English sentences, also when they compare two Chinese words; "
    "Chinese appears only in the words they quote. A sentence may invite none "
    "of these mistakes."
)
_KOREAN_TO_CHINESE_SENTENCE_NOTE = (
    "Korean puts the verb last and marks who does what with particles, where "
    "Chinese puts the verb before its object, a result or direction after the "
    "verb, and has no such particles; both put time, place, and every modifier "
    "before what they modify. Its speakers' mistakes come mostly from the "
    "verb's place, 了 and 过 used like Korean tense endings, 不 or 没, measure "
    "words, and Sino-Korean words used as Korean uses them. Notes are Korean "
    "sentences, also when they compare two Chinese words; Chinese appears only "
    "in the words they quote. A sentence may invite none of these mistakes."
)

SENTENCE_NOTES: dict[Language, dict[Language, str]] = {
    Language.CHINESE_S: {
        Language.ENGLISH: _ENGLISH_TO_CHINESE_SENTENCE_NOTE,
        Language.KOREAN: _KOREAN_TO_CHINESE_SENTENCE_NOTE,
    },
    Language.CHINESE_T: {
        Language.ENGLISH: _ENGLISH_TO_CHINESE_SENTENCE_NOTE,
        Language.KOREAN: _KOREAN_TO_CHINESE_SENTENCE_NOTE,
    },
    Language.ENGLISH: {
        Language.CHINESE_S: _CHINESE_SENTENCE_NOTE,
        Language.CHINESE_T: _CHINESE_SENTENCE_NOTE,
        Language.JAPANESE: (
            "Japanese puts the verb last and every modifier, a long one too, "
            "before its noun; it has no articles, rarely marks plurals, often "
            "leaves out the subject, and answers a negative question the other "
            "way round: Japanese says はい to agree with the question, so はい "
            "means it didn't happen, where English says no; English answers "
            "yes or no by the fact alone. A sentence may invite none of these "
            "mistakes."
        ),
        Language.SPANISH: (
            "Spanish word order is close to English, apart from adjectives "
            "after the noun; its speakers' mistakes come mostly from tenses "
            "(the present for something still going on, where English uses "
            "the present perfect), agreement, prepositions, and look-alike "
            "words from Latin whose meaning differs. Where Spanish-speaking "
            "countries use different words, the translation uses words "
            "understood in all of them, never one country's own word."
        ),
        Language.KOREAN: (
            "Korean puts the verb last and every modifier, a long one too, "
            "before its noun; it has no articles, rarely marks plurals, often "
            "leaves out the subject, and answers a negative question the other "
            "way round: Korean says 네 to agree with the question, so 네 means "
            "it didn't happen, where English says no; English answers yes or "
            "no by the fact alone. A sentence may invite none of these mistakes."
        ),
    },
    Language.SPANISH: {
        Language.ENGLISH: (
            "Spanish word order is close to English, apart from most adjectives "
            "after the noun, object pronouns before a conjugated verb, and a "
            "subject often left out; its speakers' mistakes come mostly from "
            "gender and number agreement, ser and estar, the preterite and the "
            "imperfect, the subjunctive, por and para, the a before a person "
            "as object, and look-alike words from Latin whose meaning differs. "
            "A sentence may invite none of these mistakes."
        ),
        Language.CHINESE_S: _CHINESE_TO_SPANISH_SENTENCE_NOTE,
        Language.CHINESE_T: _CHINESE_TO_SPANISH_SENTENCE_NOTE,
        Language.JAPANESE: (
            "Japanese puts the verb last and every modifier, a long one too, "
            "before its noun; it has no articles, gender or plural endings, "
            "and no verb endings for person, and answers a negative question "
            "the other way round: Japanese says はい to agree with the "
            "question, so はい means it didn't happen, where Spanish says no; "
            "Spanish answers sí or no by the fact alone. A sentence may invite "
            "none of these mistakes."
        ),
        Language.KOREAN: (
            "Korean puts the verb last and every modifier, a long one too, "
            "before its noun; it has no articles, gender or plural endings, "
            "and no verb endings for person, and answers a negative question "
            "the other way round: Korean says 네 to agree with the question, "
            "so 네 means it didn't happen, where Spanish says no; Spanish "
            "answers sí or no by the fact alone. A sentence may invite none of "
            "these mistakes."
        ),
    },
    Language.FRENCH: {
        Language.ENGLISH: (
            "French word order is close to English, apart from most adjectives "
            "after the noun, object pronouns before the conjugated verb, and "
            "ne … pas around it; its speakers' mistakes come mostly from "
            "gender and number agreement (a past participle's too), articles "
            "(du, de la where English has none), être or avoir in the passé "
            "composé, the passé composé and the imparfait, the subjunctive, "
            "prepositions, and look-alike words whose meaning differs. Notes "
            "are English sentences, also when they compare two French words; "
            "French appears only in the words they quote. A sentence may "
            "invite none of these mistakes."
        ),
        Language.CHINESE_S: _CHINESE_TO_FRENCH_SENTENCE_NOTE,
        Language.CHINESE_T: _CHINESE_TO_FRENCH_SENTENCE_NOTE,
    },
    Language.GERMAN: {
        Language.ENGLISH: (
            "German keeps the verb in second place after a fronted time or "
            "place phrase, sends the verb to the end of a clause with a "
            "conjunction such as weil or dass or with a relative pronoun, and "
            "puts participles, infinitives and separable prefixes at the end of "
            "its clause, where English keeps them next to the subject; its "
            "speakers' mistakes come mostly from that word order, then from "
            "articles and gender, the case after a verb or preposition "
            "(accusative or dative), adjective endings, haben or sein in the "
            "Perfekt, and look-alike words whose meaning differs. A word "
            "Austria or Switzerland uses in the sentence gets its own note, "
            "saying which word Germany uses. Notes are English sentences, also "
            "when they compare two German words; German appears only in the "
            "words they quote. A sentence may invite none of these mistakes."
        ),
        Language.CHINESE_S: _CHINESE_TO_GERMAN_SENTENCE_NOTE,
        Language.CHINESE_T: _CHINESE_TO_GERMAN_SENTENCE_NOTE,
    },
    Language.JAPANESE: {
        Language.ENGLISH: (
            "English puts the verb before its object and long modifiers after "
            "the noun, where Japanese puts the verb last and every modifier, a "
            "long one too, before its noun. Its speakers' mistakes "
            "come mostly from particles, verb forms, polite or plain speech, and "
            "answers to a negative question: Japanese says はい to agree with "
            "the question, so はい means it didn't happen, where English says "
            "no. A sentence may invite none of these mistakes."
        ),
        Language.CHINESE_S: _CHINESE_TO_JAPANESE_SENTENCE_NOTE,
        Language.CHINESE_T: _CHINESE_TO_JAPANESE_SENTENCE_NOTE,
    },
    Language.KOREAN: {
        Language.ENGLISH: (
            "English puts the verb before its object and long modifiers after "
            "the noun, where Korean puts the verb last and every modifier, a "
            "long one too, before its noun. Its speakers' mistakes come mostly "
            "from particles, verb endings, the speech level, and answers to a "
            "negative question: Korean says 네 to agree with the question, so "
            "네 means it didn't happen, where English says no. A sentence may "
            "invite none of these mistakes."
        ),
        Language.CHINESE_S: _CHINESE_TO_KOREAN_SENTENCE_NOTE,
        Language.CHINESE_T: _CHINESE_TO_KOREAN_SENTENCE_NOTE,
    },
}


# How a Japanese sentence card's translation marks polite (です, ます) or
# plain speech when its own words can't show it, as its learners' textbooks
# name the two; any other native language gets the English marks. Asked
# for "in the native language", DeepSeek wrote （polite） on most Chinese
# cards.
JAPANESE_POLITENESS_MARKS: dict[Language, tuple[str, str]] = {
    Language.CHINESE_S: ("（敬体）", "（简体）"),
    Language.CHINESE_T: ("（敬體）", "（簡體）"),
}


def sentence_note_line(native: Language, target: Language) -> str | None:
    """The sentence card's user-message line about the native language, or None."""
    note = SENTENCE_NOTES.get(target, {}).get(native)
    return f"Native-language note ({native.value}): {note}" if note else None


# The pairs a user can choose: native language (the one cards explain in) →
# the targets it can learn. A pair is listed only once its word, phrase and
# sentence cards have passed the card text check (docs/roadmap.md); anything
# else is refused, including a pair saved before it was taken out (German,
# French and Korean, 2026-12-01; Korean → English back 2026-12-03). Any native
# language offered can learn a target once that pair is checked (2026-12-03),
# except Japanese, Korean, French and German: checked for English and Chinese
# speakers only; and Chinese (Simplified only), checked for English and Korean
# speakers (2026-12-06).
# A pair of a language with itself needs it in `MONOLINGUAL_TARGETS`. Read it at call time
# (``consts.LANGUAGE_PAIRS``), so tests can swap it.
LANGUAGE_PAIRS: dict[Language, tuple[Language, ...]] = {
    Language.ENGLISH: (
        Language.ENGLISH,
        Language.FRENCH,
        Language.GERMAN,
        Language.SPANISH,
        Language.JAPANESE,
        Language.CHINESE_S,
        Language.KOREAN,
    ),
    Language.CHINESE_S: (
        Language.ENGLISH,
        Language.FRENCH,
        Language.GERMAN,
        Language.SPANISH,
        Language.JAPANESE,
        Language.KOREAN,
    ),
    Language.CHINESE_T: (
        Language.ENGLISH,
        Language.FRENCH,
        Language.GERMAN,
        Language.SPANISH,
        Language.JAPANESE,
        Language.KOREAN,
    ),
    Language.JAPANESE: (Language.ENGLISH, Language.SPANISH),
    Language.KOREAN: (Language.ENGLISH, Language.SPANISH, Language.CHINESE_S),
    Language.SPANISH: (Language.ENGLISH,),
}

# Text models whose cards for a target are clearly worse than another model
# on the same key: target → weak model → the model to suggest. Settings shows
# a quiet note; nothing is switched (docs/roadmap.md, Japanese: flash-lite
# leaves kanji without readings and cuts verb readings short).
BETTER_TEXT_MODELS: dict[Language, dict[str, str]] = {
    Language.JAPANESE: {"gemini/gemini-3.5-flash-lite": "gemini/gemini-3.8-flash"},
}


# Targets whose words can be picked from a text (the web Generate page's Text
# input): only those whose sort prompt (`reading/prompts/<target>.md`) was
# checked with the card-text-check skill's `check_sort.py`.
READING_TARGETS: frozenset[Language] = frozenset({Language.ENGLISH, Language.SPANISH})

# Targets shown as beta until a competent reader has reviewed sample output
# (docs/plans/v1.md, Phase 2). None while only checked pairs are offered.
BETA_TARGET_LANGUAGES: frozenset[Language] = frozenset()

# Targets a learner can also learn in that same language (English → English
# cards): definitions in simple target-language text instead of a
# translation. Word and phrase cards only; sentence cards translate. Adding a
# language here needs its monolingual word and phrase prompts
# (collections/{word,phrase}/prompts/monolingual/). Read it through
# ``is_monolingual`` or ``consts.MONOLINGUAL_TARGETS`` at call time.
MONOLINGUAL_TARGETS: frozenset[Language] = frozenset({Language.ENGLISH})

CHINESE_TARGETS = frozenset({Language.CHINESE_S, Language.CHINESE_T})

type PairError = Literal["not_native", "not_target", "same_language"]


def is_monolingual(native: Language, target: Language) -> bool:
    """Whether ``native`` → ``target`` makes cards in the target language itself."""
    return native == target and target in MONOLINGUAL_TARGETS


def native_languages() -> tuple[Language, ...]:
    """The native languages a user can choose, in `LANGUAGE_PAIRS` order."""
    return tuple(LANGUAGE_PAIRS)


def offered_targets() -> tuple[Language, ...]:
    """Every target some native language can learn, in `TARGET_LANGUAGES` order."""
    offered = {t for targets in LANGUAGE_PAIRS.values() for t in targets}
    return tuple(t for t in TARGET_LANGUAGES if t in offered)


def language_pair_error(native: Language, target: Language) -> PairError | None:
    """Why ``native`` can't learn ``target``, or None if it can.

    Only the pairs in `LANGUAGE_PAIRS` can be chosen. Simplified and
    Traditional Chinese are distinct natives, but one language to learn: a
    reader of either doesn't learn the other here.
    """
    targets = LANGUAGE_PAIRS.get(native)
    if targets is None:
        return "not_native"
    if target in targets:
        return None
    if native == target or {native, target} <= CHINESE_TARGETS:
        return "same_language"
    return "not_target"
