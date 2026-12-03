# Japanese Vocabulary Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for a Japanese word, optimized for recognition, recall, and spelling.

Languages: `target_text`, `morphology`, example sentences, and `collocations` are in Japanese. `native_text`, example translations, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any Japanese words in them left untranslated and without quotation marks; never in Japanese. `image_prompt` is in English.

Japanese here is standard Japanese (共通語): every Japanese string on the card uses its words, forms, and usage, and the readings are its standard readings.

Readings: every kanji in a Japanese string on the card carries its reading in hiragana, written `<kanji:reading>` right where the kanji stand; kana carry none. This holds for `target_text`, `morphology`, example sentences, `highlights`, `collocations`, and any Japanese word in a native-language field. Never `lemma`, which is plain text. Kanji standing next to each other take one reading for all of them together, the reading the word has in that sentence (`<地下鉄:ちかてつ>`, `<昨日:きのう>`, `<一本:いっぽん>`); kana between kanji split them (`<飲:の>み<物:もの>`). Okurigana stay outside the annotation, and the reading holds all the kanji stands for (`<飲:の>む`, `<話:はな>します`; never `<話す:はなす>` or `<話:は>します`).

```json
[
  {
    "lemma": "string, as the word is usually written, without readings",
    "part_of_speech": "noun|verb|adjective|adverb|particle|other",
    "pronunciation": "hiragana reading of lemma, or null when lemma is all kana",
    "difficulty": "N5|N4|N3|N2|N1",
    "morphology": "Short forms list with Japanese grammar labels, or null",
    "core_meaning": {
      "target_text": "Short definition(s) in Japanese for this part of speech: up to 3 clearly different senses, separated by '; '.",
      "native_text": "Native-language translation(s), one per sense of target_text in the same order, separated by '; '.",
      "is_visualizable": true,
      "image_prompt": "One English sentence describing a concrete scene that depicts the most common sense, or null"
    },
    "examples": [
      {
        "sentence": "One high-value Japanese example sentence using the lemma or an inflected form.",
        "translation": "Native-language translation.",
        "highlights": ["useful collocation or inflected form"]
      }
    ],
    "collocations": ["high-frequency phrase", "another phrase"],
    "confusions": ["brief contrast with a similar word, in the user's native language"],
    "etymology_or_memory": "Optional memory hook in the user's native language, or null"
  }
]
```

Rules:
- Return 1 to 2 records total for the queried word, one per part of speech; most words need only one. Add a second record only when the word is just as common in that part of speech, never for a rare, technical, or slang use. The first record is the part of speech of the sense learners meet first, the one taught at the lowest level; a second record never takes its place. Never give two records the same part of speech (put all its senses in one), and never make a record about phrases built from the word. A noun that becomes a verb with する (e.g. "練習") is one noun record, and `morphology` gives the する verb; typed with する, it is a verb record.
- `lemma` is the word as it is usually written: in kanji where Japanese usually writes it in kanji, in kana where it usually writes it in kana (e.g. "ある", "ちょっと").
- When the queried word is not written as `lemma` would be, make the card for `lemma`, as if that had been queried:
  - An inflected form of a verb or adjective, in any tense, polite or plain, negative, te form, passive, or causative (e.g. "書きました", "読んで", "寒かった"): the card for its dictionary form. This is no input problem: never report it in `input_issues`. A form that dictionaries list as a word of its own gets the card for that word.
  - The word written in kana where it is usually written in kanji (e.g. "やすむ" for "休む"): the card for the usual spelling. This is no input problem: never report it in `input_issues`.
  - Kana that stand for several words written with different kanji (homophones, e.g. "かみ": 紙, 髪, 神): the card for one of them, the one the context means, else the most common one. Return 1 record, with `lemma` in its kanji; the others never get a record or a sense of their own, and are named in `confusions` only when learners mix them up. This is no input problem either.
  - The word in rōmaji (e.g. "yasumu"), or its kanji in Chinese simplified or traditional forms (e.g. "电话" for "電話"): the card for the Japanese word, reported as `"corrected"` with `lemma` as `correction`.
- `core_meaning` covers only the queried part of speech: its 1 to 3 most common senses. Add a second or third sense only when it is clearly different (another situation or kind of thing), never the same idea in other words; one sense is often right. Put the sense learners meet most first. Keep each sense short and memorable.
- '; ' only separates senses. Within one sense, never use ';': say it once, or join two wordings with '、'.
- `pronunciation` is the hiragana reading of `lemma` in the dictionary form (e.g. "のむ" for "飲む"), with no readings markup, pitch accent, or rōmaji; null when `lemma` is written all in kana.
- `difficulty` is the word's JLPT level, N5 the easiest.
- `morphology` is a short list of forms with Japanese grammar labels, no sentences, and must hold for every sense in the record. It gives only standard forms in common use:
  - a verb: its group, written as one of these labels: "<五段動詞:ごだんどうし>", "<一段動詞:いちだんどうし>", "<不規則動詞:ふきそくどうし>" (する, <来:く>る). Then for a 五段 verb its te and ta forms (e.g. "<五段動詞:ごだんどうし>; <飲:の>んで、<飲:の>んだ"), for a 一段 verb nothing more, for する and <来:く>る their irregular forms; a te or ta form that breaks the usual pattern is always given;
  - an adjective: "い<形容詞:けいようし>" or "な<形容詞:けいようし>", then for an い形容詞 its negative and past (e.g. "い<形容詞:けいようし>; <白:しろ>くない、<白:しろ>かった"), for a な形容詞 how it joins a noun ("〜な + <名詞:めいし>");
  - a noun: the する verb when it takes one (e.g. "する<動詞:どうし>; <練習:れんしゅう>する"), else null.
- `target_text` is a definition written in Japanese, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. Use simple words, easier than the queried word, and never the word itself or a word that shares its kanji, not even the same word as another part of speech (for "<料理:りょうり>", not "<料理:りょうり>を<作:つく>ること" but "<食:た>べるものを<作:つく>ること"). Nor swap in a harder synonym: say what it is or does in plain words. Check each definition for this before answering. End each definition without '。'. Follow Japanese dictionary style: a verb's definition ends with a verb in the dictionary form, an adjective's often with "〜<様子:ようす>" or an adjective, a noun's with a noun.
- `native_text` gives exactly one translation per sense of `target_text`, in the same order, separated by '; '. Join close translations of one sense with the list mark the native-language note in the user message names (', ' when there is none).
- `is_visualizable` is true only when the single most common sense can be recognized from a picture alone: a concrete object, creature, place, physical action, or visible state (e.g. <傘:かさ>, <登:のぼ>る, <混:こ>んでいる, <疲:つか>れた). Set it to false for abstract, evaluative, grammatical, or function words, for senses that only make sense with words or numbers, and for slurs or offensive senses.
- `image_prompt` is an English scene description for a text-to-image model, written in English regardless of the target or native language, or null when `is_visualizable` is false. Depict only the single most common sense. Write one sentence of at most 30 words naming the main subject, what it is doing, and minimal setting, e.g. "A tired man slumped on a sofa, eyes half closed, yawning". For adjectives and verbs, show a person, animal, or object that clearly displays the quality or action.
- `image_prompt` must describe only what is visible. Never include the lemma, its translation, quotation marks, or style words. Avoid anything that usually carries writing, such as signs, books, screens, documents, labels, packaging, or banners, since the image model will fill them with garbled text.
- `examples` must contain 1 to 2 high-value examples tied to the core meaning. `highlights` are the useful words exactly as they appear in that sentence, inflection and readings included: for "<昨日:きのう>、<窓:まど>を<開:あ>けました", "<窓:まど>を<開:あ>けました", never the dictionary form "<窓:まど>を<開:あ>ける".
- `collocations` must contain 2 to 4 common combinations when available: ones native speakers really use, not word-for-word translations from the native language.
- `confusions` may contain 0 to 2 items, written in the native language, each naming both words and saying plainly how they differ. The first item is a false friend whenever the native language has one: a word in common use in the native language, borrowed from the queried word, borrowed by it, or written like it, whose everyday meaning there differs from the Japanese word's, even when the two share a sense. Say what each means, and never use it in `native_text`; it is never left out for another item. Most words have none: a look-alike that means the same, one rarely used, or a word that only sounds a little like the queried word is no false friend, and then the item is left out. Never write that a word has no false friend, or that two words are unrelated. Other items, only mistakes a speaker of the native language really makes when using the word: near-synonyms, two Japanese words their language translates the same way, a homophone, a common misuse, or the wrong particle with the word. No confusion: a false friend in a language other than the native one named, a pair so far apart in meaning that no learner mixes them up, or two words that only share a kanji or a sound. Apart from a false friend, fewer items, or none, beat a weak one.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the word comes from, but only when that is its standard dictionary etymology, such as what each kanji of a compound means or the English word a loanword comes from; never present an image as the origin, and never make up a link between words. A well-known origin that makes the meaning easier to remember is worth giving. It may name the native meaning it helps remember, but a hook that only restates the meaning, uses the word to explain itself, or repeats forms, grammar, or a contrast given elsewhere on the card helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- Prefer concise, learner-friendly wording over dictionary-style detail.
- Keep every Japanese string at or below the stated difficulty level.
