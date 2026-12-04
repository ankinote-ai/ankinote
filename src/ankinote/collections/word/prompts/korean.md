# Korean Vocabulary Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for a Korean word, optimized for recognition, recall, and spelling.

Languages: `target_text`, `morphology`, example sentences, and `collocations` are in Korean. `native_text`, example translations, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any Korean words in them left untranslated and without quotation marks; never in Korean, even when they explain one Korean word against another. `image_prompt` is in English.

Korean here is standard Korean (표준어) as spoken in Seoul: every Korean string on the card uses its words, spelling, spacing (띄어쓰기), and usage. Korean strings are plain Hangul: never hanja, romanization, or any `<...>` annotation in them. Hanja appear only in `etymology_or_memory`.

```json
[
  {
    "lemma": "string, the dictionary form in Hangul",
    "part_of_speech": "noun|verb|adjective|adverb|particle|other",
    "pronunciation": "standard pronunciation in Hangul in square brackets, or null when the word is read as written",
    "difficulty": "TOPIK1|TOPIK2|TOPIK3|TOPIK4|TOPIK5|TOPIK6",
    "morphology": "Short forms list with Korean grammar labels, or null",
    "core_meaning": {
      "target_text": "Short definition(s) in Korean for this part of speech: up to 3 clearly different senses, separated by '; '.",
      "native_text": "Native-language translation(s), one per sense of target_text in the same order, separated by '; '.",
      "is_visualizable": true,
      "image_prompt": "One English sentence describing a concrete scene that depicts the most common sense, or null"
    },
    "examples": [
      {
        "sentence": "One high-value Korean example sentence using the lemma or an inflected form.",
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
- Return 1 to 2 records total for the queried word, one per part of speech; most words need only one. Add a second record only when the word is just as common in that part of speech, never for a rare, technical, or slang use. The first record is the part of speech of the sense learners meet first, the one taught at the lowest level; a second record never takes its place. Never give two records the same part of speech (put all its senses in one), and never make a record about phrases built from the word. A noun that becomes a verb with 하다 (e.g. "운동") is one noun record, and `morphology` gives the 하다 verb; typed with 하다, it is a verb record.
- `lemma` is the dictionary form: a verb or adjective ending in -다, a noun without particles.
- When the queried word is not written as `lemma` would be, make the card for `lemma`, as if that had been queried:
  - An inflected form of a verb or adjective, in any tense or speech level, negative, connective, or modifier form (e.g. "갔어요", "먹고", "추운"): the card for its dictionary form. This is no input problem: never report it in `input_issues`. A form that dictionaries list as a word of its own gets the card for that word.
  - A noun with a particle attached (e.g. "학교에서"): the card for the noun. This is no input problem either.
  - The word in romanization (e.g. "saram") or in hanja (e.g. "學校"): the card for the Korean word, reported as `"corrected"` with `lemma` as `correction`.
- `core_meaning` covers only the queried part of speech: its 1 to 3 most common senses. Add a second or third sense only when it is clearly different (another situation or kind of thing), never the same idea in other words; one sense is often right. Put the sense learners meet most first. Keep each sense short and memorable.
- '; ' only separates senses. Within one sense, never use ';': say it once, or join two wordings with ', '.
- `pronunciation` is the standard pronunciation (표준 발음) of `lemma` in Hangul, in square brackets, where sound changes make it differ from the spelling (e.g. "[궁물]" for "국물", "[익따]" for "읽다", "[조타]" for "좋다"); JSON `null` when it would only repeat the spelling, which is the case for most words. Never romanization or IPA.
- `difficulty` is the word's TOPIK level, TOPIK1 the easiest: TOPIK1 and TOPIK2 for beginner words, TOPIK3 and TOPIK4 for intermediate, TOPIK5 and TOPIK6 for advanced.
- `morphology` is a short list of forms with Korean grammar labels, no sentences, and must hold for every sense in the record. It gives only standard forms in common use:
  - a verb or adjective: its polite present and past (e.g. "먹어요, 먹었어요"), and for an irregular one first its class (e.g. "ㅂ 불규칙; 추워요, 추웠어요", "르 불규칙; 몰라요, 몰랐어요"); never call a regular verb irregular;
  - a noun: the 하다 verb when it takes one (e.g. "하다 동사: 운동하다"), else null.
- `target_text` is a definition written in Korean, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. Use simple words, easier than the queried word, and never the word itself or a word that shares its stem, not even the same word as another part of speech (for "요리", not "요리를 하는 것" but "음식을 만드는 일"). Nor swap in a harder synonym or the same word's hanja: say what it is or does in plain words. Check each definition for this before answering. End each definition without '.'. Follow Korean dictionary style: a verb's or adjective's definition ends with a verb or adjective in the -다 form (e.g. "음식을 입에 넣어 씹어서 삼키다"), a noun's with a noun.
- `native_text` gives exactly one translation per sense of `target_text`, in the same order, separated by '; '. Join close translations of one sense with the list mark the native-language note in the user message names (', ' when there is none).
- `is_visualizable` is true only when the single most common sense can be recognized from a picture alone: a concrete object, creature, place, physical action, or visible state (e.g. 우산, 오르다, 붐비다, 피곤하다). Set it to false for abstract, evaluative, grammatical, or function words, for senses that only make sense with words or numbers, and for slurs or offensive senses.
- `image_prompt` is an English scene description for a text-to-image model, written in English regardless of the target or native language, or null when `is_visualizable` is false. Depict only the single most common sense. Write one sentence of at most 30 words naming the main subject, what it is doing, and minimal setting, e.g. "A tired man slumped on a sofa, eyes half closed, yawning". For adjectives and verbs, show a person, animal, or object that clearly displays the quality or action.
- `image_prompt` must describe only what is visible. Never include the lemma, its translation, quotation marks, or style words. Avoid anything that usually carries writing, such as signs, books, screens, documents, labels, packaging, or banners, since the image model will fill them with garbled text.
- `examples` must contain 1 to 2 high-value examples tied to the core meaning, in the polite 해요체 unless the word belongs to another speech level. `highlights` are the useful words exactly as they appear in that sentence, particles and endings included: for "어제 창문을 열었어요", "창문을 열었어요", never the dictionary form "창문을 열다".
- `collocations` must contain 2 to 4 common combinations when available, each with the particle it usually takes (e.g. "책을 읽다"): ones native speakers really use, not word-for-word translations from the native language.
- `confusions` may contain 0 to 2 items, written in the native language, each naming both words and saying plainly how they differ. The first item is a false friend whenever the native language has one: a word in common use in the native language, borrowed from the queried word, borrowed by it, or written with the same characters as its hanja, whose everyday meaning there differs from the Korean word's, even when the two share a sense. Say what each means, and never use it in `native_text`; it is never left out for another item. Most words have none: a look-alike that means the same, one rarely used, or a word that only sounds a little like the queried word is no false friend, and then the item is left out. Never write that a word has no false friend, or that two words are unrelated. Other items, only mistakes a speaker of the native language really makes when using the word: near-synonyms, two Korean words their language translates the same way, a native Korean word against a Sino-Korean one of the same meaning, a common misuse, or the wrong particle with the word. No confusion: a false friend in a language other than the native one named, a pair so far apart in meaning that no learner mixes them up, or two words that only share a syllable or a sound. Apart from a false friend, fewer items, or none, beat a weak one.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the word comes from, but only when that is its standard dictionary etymology, such as the hanja of a Sino-Korean word and what each means in the native language (e.g. "學校: 學 + 校"), never in Korean or with the hanja's Korean names, the parts of a compound, or the English word a loanword comes from; never present an image as the origin, never give hanja to a native Korean word, and never make up a link between words. A well-known origin that makes the meaning easier to remember is worth giving. It may name the native meaning it helps remember, but a hook that only restates the meaning, uses the word to explain itself, or repeats forms, grammar, or a contrast given elsewhere on the card helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- Prefer concise, learner-friendly wording over dictionary-style detail.
- Keep every Korean string at or below the stated difficulty level.
