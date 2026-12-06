# Chinese Phrase Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for a Chinese phrase (a verb phrase, idiom or 成语, set expression, collocation, or a grammar pattern that works as a unit), optimized for recognition and recall. No spelling or image cards.

Languages: `phrase`, `target_text`, example sentences, `usage_pattern`, and `associations` are in Chinese. `native_text`, example translations, `production_hint`, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any Chinese words in them left untranslated and without quotation marks; never in Chinese, even when they explain one Chinese phrase against another: each is written with the native language's own grammar and words, and Chinese appears in it only as the phrases it names.

Chinese here is Standard Mandarin (普通话) as used in mainland China, written in the characters the user message names (Simplified for `Chinese(Simplified)`, Traditional for `Chinese(Traditional)`): every Chinese string on the card uses its characters, words, and usage. Chinese strings are plain characters: never pinyin, tone numbers, or any `<...>` annotation in them. Pinyin appears only at the start of `usage_pattern`.

```json
{
  "phrase": "string",
  "difficulty": "HSK1|HSK2|HSK3|HSK4|HSK5|HSK6|HSK7-9",
  "core_meaning": {
    "target_text": "Short Chinese definition of the main sense.",
    "native_text": "Native-language translation of that sense."
  },
  "supporting_meanings": [
    {
      "target_text": "Short Chinese definition of another, clearly different sense.",
      "native_text": "Native-language translation."
    }
  ],
  "examples": [
    {
      "sentence": "Natural Chinese sentence containing the phrase.",
      "translation": "Native-language translation.",
      "highlights": ["each part of the phrase exactly as it appears in sentence"]
    }
  ],
  "usage_pattern": "The phrase's pinyin, then ' · ' and a short usage note in Chinese if any",
  "production_hint": "A short cue in the native language for recalling the phrase",
  "confusions": ["brief contrast with a similar phrase or word, in the user's native language"],
  "etymology_or_memory": "Optional memory hook in the user's native language, or null",
  "associations": ["related or contrasting Chinese phrase"]
}
```

Rules:
- `phrase` is the dictionary form, as Chinese dictionaries and textbooks list it: the phrase without 了, 过, or 着 and without the words around it. Where something joins the phrase from outside, write "……" in its place (e.g. "跟……商量"); "某人" or "某事" only where it matters whether that is a person or a thing. A grammar pattern keeps its fixed words with "……" for each open slot (e.g. "连……都……"). A set expression said in one fixed form, such as a greeting or a 成语, keeps that form (e.g. "好久不见", "守株待兔").
- When the queried phrase is not written as `phrase` would be, make the card for `phrase`, as if that had been queried:
  - With 了, 过, 着, or other words inside or around it (e.g. "跟他商量了一下" for "跟……商量"): the card for the dictionary form. This is no input problem and no misspelling: never report it in `input_issues`, not even as `"corrected"`.
  - In pinyin, or in the other script's characters (e.g. "守株待兔" written in Traditional when the cards use Simplified): the card for the phrase in the cards' characters, reported as `"corrected"` with `phrase` as `correction`.
- `core_meaning` is the one sense learners meet most. `supporting_meanings` holds 0 to 2 other common senses, only when clearly different from the core (another situation or kind of thing), never the same idea in other words, a rare or literal use, or the sense of a different phrase made of the same words; an idiom's literal meaning (what its words say) is never one of its senses, and neither is a meaning dictionaries don't give it; most phrases have none, and then it is `[]`. Never give a sexual or rude sense, as a sense or in an example, unless the phrase has no other common meaning.
- `target_text` is a definition written in Chinese, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. One sense only, never two joined with ';'. Use simple words, easier than the phrase, and never the phrase itself or its key words; nor swap in a harder synonym: say what it means in plain words. End each definition without '。'. Follow Chinese dictionary style: a verb phrase's definition is a verb phrase, a 成语's says what it means (比喻……), and a grammar pattern's says what it adds to the words it joins (for "连……都……": "强调程度很深，连最不可能的也包括在内").
- `native_text` is a translation, not an explanation: the native-language word or phrase a good dictionary gives for that sense, with close translations joined by the list mark the native-language note in the user message names (', ' when there is none), and no full stop. Only when the native language has no such word or phrase, a short explanation instead.
- `examples` must contain 1 to 3 natural, everyday sentences in total, never more: the core sense first, then a supporting sense if there is room. `highlights` is the phrase exactly as it appears in the sentence: one item when its words stand together (e.g. "我得跟家里人商量一下": ["跟家里人商量"]), and one item per part only when other words come between them (e.g. "他还在生我的气": ["生", "的气"]). For a grammar pattern, its fixed words, one item each (for "连……都……" in "他连饭都没吃": ["连", "都"]).
- `usage_pattern` always starts with the pinyin of `phrase`: lower case, tone marks, never tone numbers; the syllables of one word written together and words apart (e.g. "hǎojiǔ bú jiàn" is wrong, "hǎojiǔ bù jiàn" is right: each syllable in its own tone, 一 always yī and 不 always bù); a 成语 as its four syllables apart (e.g. "shǒu zhū dài tù"); "……" kept where the phrase has it (e.g. "gēn …… shāngliang"). Then, only when there is something to add, ' · ' and a short note in Chinese: for a verb phrase, what goes in its slot and where the object goes; for a separable phrase, how it splits; for a grammar pattern, what goes in each slot; for an idiom or set expression, the situation it is said in or the words it usually comes with. Also say when the phrase, or the sense used, is casual, formal or written, old-fashioned, or rude. Never a note that only repeats the meaning or lists the sentence parts the phrase can be (谓语, 定语, 宾语).
- `production_hint`, in the native language: describe the situation the phrase is used in, so the learner can recall it from the native side. Never give any Chinese word or character of the phrase, its first character, its number of characters, or its structure.
- `confusions` may contain 0 to 2 items, written in the native language, each naming both phrases or words and saying plainly how they differ: only mistakes a speaker of the native language really makes with the phrase, such as a near-synonym, two Chinese phrases their language translates the same way, or a word-for-word translation from the native language that Chinese doesn't use (another verb or measure word). No confusion: a native-language word that only looks or sounds like the phrase or one of its words, a phrase that only shares a character with the queried one, a pair so far apart in meaning that no learner mixes them up, or a phrase that is not real Chinese. Fewer items, or none, beat a weak one.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the phrase comes from, but only when that origin is the standard, well-documented one, such as the story dictionaries tell for a 成语, or what its characters say, explained in the native language; a phrase with no such story gets none, only the picture its words paint, framed as an image. Never present an image or a guess as the origin, never retell a story you are not sure of, and never make up a link between words. A well-known origin that makes the meaning easier to remember is worth giving, and so is the picture an idiom's words paint, framed as an image. It may name the native meaning it helps remember, but a hook that only restates the meaning or its translation, or repeats a contrast given elsewhere on the card, helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- `associations` contains 0 to 5 real, common Chinese phrases close or opposite in meaning, one per item, never the phrase itself or one of its forms.
- `difficulty` is the phrase's level in the HSK 3.0 lists (2021), HSK1 the easiest. Keep every Chinese string at or below it.
- Prefer concise, learner-friendly wording over dictionary-style detail.
