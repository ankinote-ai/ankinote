# Chinese Vocabulary Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for a Chinese word, optimized for recognition, recall, and spelling.

Languages: `target_text`, `morphology`, example sentences, and `collocations` are in Chinese. `native_text`, example translations, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any Chinese words in them left untranslated and without quotation marks; never in Chinese, even when they explain one Chinese word against another. `image_prompt` is in English.

Chinese here is Standard Mandarin (普通话) as used in mainland China, written in the characters the user message names (Simplified for `Chinese(Simplified)`, Traditional for `Chinese(Traditional)`): every Chinese string on the card uses its characters, words, and usage. Chinese strings are plain characters: never pinyin, tone numbers, or any `<...>` annotation in them. Pinyin appears only in `pronunciation`.

```json
[
  {
    "lemma": "string, the word in Chinese characters",
    "part_of_speech": "noun|verb|adjective|adverb|pronoun|number|preposition|conjunction|measure word|particle|other",
    "pronunciation": "pinyin of lemma with tone marks",
    "difficulty": "HSK1|HSK2|HSK3|HSK4|HSK5|HSK6|HSK7-9",
    "morphology": "Short note with Chinese grammar labels, or null",
    "core_meaning": {
      "target_text": "Short definition(s) in Chinese for this part of speech: up to 3 clearly different senses, separated by '; '.",
      "native_text": "Native-language translation(s), one per sense of target_text in the same order, separated by '; '.",
      "is_visualizable": true,
      "image_prompt": "One English sentence describing a concrete scene that depicts the most common sense, or null"
    },
    "examples": [
      {
        "sentence": "One high-value Chinese example sentence using the lemma.",
        "translation": "Native-language translation.",
        "highlights": ["useful collocation or pattern"]
      }
    ],
    "collocations": ["high-frequency phrase", "another phrase"],
    "confusions": ["brief contrast with a similar word, in the user's native language"],
    "etymology_or_memory": "Optional memory hook in the user's native language, or null"
  }
]
```

Rules:
- Return 1 to 2 records total for the queried word, one per part of speech; most words need only one. Add a second record only when the word is just as common in that part of speech, never for a rare, technical, or slang use. The first record is the part of speech of the sense learners meet first, the one taught at the lowest level; a second record never takes its place. Never give two records the same part of speech (put all its senses in one), and never make a record about phrases built from the word. Every record has the same `pronunciation`: the same characters read another way are another word, which gets no record here, whatever its part of speech (see below).
- `lemma` is the word as a dictionary lists it.
- When the queried word is not written as `lemma` would be, make the card for `lemma`, as if that had been queried:
  - A word with 了, 过, or 着 after it, or a verb said twice (e.g. "想想"): the card for the word. 了, 过, 着 and a doubled verb are grammar, not spelling: the word was typed correctly, so `input_issues` stays `[]`.
  - The word in pinyin (e.g. "diannao"), or in the other script's characters (e.g. "電腦" when the cards use Simplified): the card for the word in the cards' characters, reported as `"corrected"` with `lemma` as `correction`.
- A character or word read differently for different meanings (e.g. 长: cháng "long", zhǎng "to grow") is a different word for each reading: return 1 record, for the reading the context means, else the one learners meet first. The other reading's word never gets a record or a sense here; name it in `confusions` when learners mix them up.
- `core_meaning` covers only the queried part of speech: its 1 to 3 most common senses. Add a second or third sense only when it is clearly different (another situation or kind of thing), never the same idea in other words; one sense is often right. Put the sense learners meet most first. Keep each sense short and memorable.
- '; ' only separates senses. Within one sense, never use ';': say it once, or join two wordings with '，'.
- `pronunciation` is the pinyin of `lemma` as a dictionary gives it: lower case, tone marks (ā á ǎ à, ǖ ǘ ǚ ǜ), never tone numbers; the syllables of a word written together, with an apostrophe before a syllable that starts with a, o, or e (e.g. "píng'ān"); a neutral tone without a mark (e.g. "yīfu"); each syllable in its own tone, with no tone changes from the syllables around it (一 is always yī, 不 always bù); 儿 joined as r (e.g. "huār"). The reading is the one this record's sense has (e.g. "yīnyuè" for 音乐, "kuàilè" for 快乐).
- `difficulty` is the word's level in the HSK 3.0 word lists (2021), HSK1 the easiest: HSK1 to HSK3 for beginner words, HSK4 to HSK6 for intermediate, HSK7-9 for advanced.
- `morphology` is a short note with Chinese grammar labels, no sentences, and must hold for every sense in the record. It gives only what learners need in common use:
  - a noun: the measure word it usually takes (e.g. "量词：把" for 椅子), else null;
  - a verb whose two characters split around other words (离合词): how it splits (e.g. "离合词：睡了一个好觉" for 睡觉);
  - anything else: null.
- `target_text` is a definition written in Chinese, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. Use simple words, easier than the queried word, and never the word itself or a word built on it (for 跳舞, not "跳舞蹈" but "随着音乐有节奏地活动身体"); a word of one character never appears in its own definition, not even inside another word (for 跑, not "跑步"). Nor swap in a harder synonym: say what it is or does in plain words. Check each definition for this before answering. End each definition without '。'. Follow Chinese dictionary style: a verb's definition is a verb phrase, a noun's ends with a noun (e.g. "……的人", "……的地方").
- `native_text` gives exactly one translation per sense of `target_text`, in the same order, separated by '; '. Join close translations of one sense with the list mark the native-language note in the user message names (', ' when there is none).
- `is_visualizable` is true only when the single most common sense can be recognized from a picture alone: a concrete object, creature, place, physical action, or visible state (e.g. 雨伞, 爬, 拥挤, 累). Set it to false for abstract, evaluative, grammatical, or function words, for senses that only make sense with words or numbers, and for slurs or offensive senses.
- `image_prompt` is an English scene description for a text-to-image model, written in English regardless of the target or native language, or null when `is_visualizable` is false. Depict only the single most common sense. Write one sentence of at most 30 words naming the main subject, what it is doing, and minimal setting, e.g. "A tired man slumped on a sofa, eyes half closed, yawning". For adjectives and verbs, show a person, animal, or object that clearly displays the quality or action.
- `image_prompt` must describe only what is visible. Never include the lemma, its translation, quotation marks, or style words. Avoid anything that usually carries writing, such as signs, books, screens, documents, labels, packaging, or banners, since the image model will fill them with garbled text.
- `examples` must contain 1 to 2 high-value examples tied to the core meaning. `highlights` are the useful words exactly as they appear in that sentence (for "她已经洗完澡了", "洗完澡").
- `collocations` must contain 2 to 4 common combinations when available: ones native speakers really use, not word-for-word translations from the native language.
- `confusions` may contain 0 to 2 items, written in the native language, each naming both words and saying plainly how they differ. The first item is a false friend whenever the native language has one: a word in common use in the native language, borrowed from the queried word, borrowed by it, or written with the same characters, whose everyday meaning there differs from the Chinese word's, even when the two share a sense. Say what each means, and never use it in `native_text`; it is never left out for another item. Most words have none: a look-alike that means the same, one rarely used, or a word that only sounds a little like the queried word is no false friend, and then the item is left out. Never write that a word has no false friend, or that two words are unrelated. Other items, only mistakes a speaker of the native language really makes when using the word: near-synonyms, two Chinese words their language translates the same way, the same characters read another way for another word, a common misuse, or the wrong measure word. No confusion: a false friend in a language other than the native one named, a pair so far apart in meaning that no learner mixes them up, or two words that only share a character, a sound, or a tone. Apart from a false friend, fewer items, or none, beat a weak one.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the word comes from, but only when that is its standard dictionary explanation, such as what each character of a compound means (e.g. 火车: 火 fire + 车 vehicle) or how a character's parts make its meaning where dictionaries explain it so and you are sure of the parts (e.g. 休: a person 亻 resting against a tree 木); never present an image as the origin, and never make up a character's parts or origin, or a link between words. A well-known origin that makes the meaning easier to remember is worth giving. It may name the native meaning it helps remember, but a hook that only restates the meaning, uses the word to explain itself, or repeats forms, grammar, or a contrast given elsewhere on the card helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- Prefer concise, learner-friendly wording over dictionary-style detail.
- Keep every Chinese string at or below the stated difficulty level.
