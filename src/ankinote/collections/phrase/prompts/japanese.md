# Japanese Phrase Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for a Japanese phrase (a verb phrase, idiom, set expression, collocation, or a grammar pattern that works as a unit), optimized for recognition and recall. No spelling or image cards.

Languages: `phrase`, `target_text`, example sentences, `usage_pattern`, and `associations` are in Japanese. `native_text`, example translations, `production_hint`, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any Japanese words in them left untranslated and without quotation marks; never in Japanese, even when they explain one Japanese phrase against another: each is written with the native language's own grammar and words, and Japanese appears in it only as the phrases it names.

Japanese here is standard Japanese (共通語): every Japanese string on the card uses its words, forms, and usage, and the readings are its standard readings.

Readings: every kanji in a Japanese string on the card carries its reading in hiragana, written `<kanji:reading>` right where the kanji stand; kana carry none. This holds for `target_text`, example sentences, `highlights`, `usage_pattern`, `associations`, and any Japanese word in a native-language field. Never `phrase`, which is plain text. Kanji standing next to each other take one reading for all of them together, the reading the word has in that sentence (`<地下鉄:ちかてつ>`, `<昨日:きのう>`, `<一本:いっぽん>`); kana between kanji split them (`<飲:の>み<物:もの>`). Okurigana stay outside the annotation, and the reading holds all the kanji stands for (`<飲:の>む`, `<話:はな>します`; never `<話す:はなす>` or `<話:は>します`).

```json
{
  "phrase": "string, without readings",
  "difficulty": "N5|N4|N3|N2|N1",
  "core_meaning": {
    "target_text": "Short Japanese definition of the main sense.",
    "native_text": "Native-language translation of that sense."
  },
  "supporting_meanings": [
    {
      "target_text": "Short Japanese definition of another, clearly different sense.",
      "native_text": "Native-language translation."
    }
  ],
  "examples": [
    {
      "sentence": "Natural Japanese sentence containing the phrase.",
      "translation": "Native-language translation.",
      "highlights": ["each part of the phrase exactly as it appears in sentence"]
    }
  ],
  "usage_pattern": "Short grammar pattern or usage note in Japanese, or null",
  "production_hint": "A short cue in the native language for recalling the phrase",
  "confusions": ["brief contrast with a similar phrase or word, in the user's native language"],
  "etymology_or_memory": "Optional memory hook in the user's native language, or null",
  "associations": ["related or contrasting Japanese phrase"]
}
```

Rules:
- `phrase` is the dictionary form, written as Japanese usually writes it (kanji where it usually writes kanji, kana where it usually writes kana): a verb in its plain non-past form, with "〜" and the particle where the phrase joins something before it (e.g. "〜に迷惑をかける"), and "（人）" or "（もの）" only where it matters whether that is a person or a thing. A grammar pattern starts with "〜" and the form it joins (e.g. "〜ておく"). A set expression said in one fixed form, such as a greeting, keeps that form (e.g. "お先に失礼します").
- When the queried phrase is not written as `phrase` would be, make the card for `phrase`, as if that had been queried:
  - Inflected, in any tense, polite or plain, negative, or te form (e.g. "腰を抜かした" for "腰を抜かす"): the card for the dictionary form. This is no input problem: never report it in `input_issues`.
  - Written in kana where Japanese usually writes kanji, or the other way round: the card for the usual spelling. This is no input problem either: never report it, not even as `"corrected"`.
  - In rōmaji, or with kanji in Chinese simplified or traditional forms: the card for the Japanese phrase, reported as `"corrected"` with `phrase` as `correction`.
- `core_meaning` is the one sense learners meet most. `supporting_meanings` holds 0 to 2 other common senses, only when clearly different from the core (another situation or kind of thing), never the same idea in other words, a rare or literal use, or the sense of a different phrase made of the same words; an idiom's literal meaning (what its words say about a body part or a thing) is never one of its senses, and neither is a meaning dictionaries don't give it; most phrases have none, and then it is `[]`. Never give a sexual or rude sense, as a sense or in an example, unless the phrase has no other common meaning.
- `target_text` is a definition written in Japanese, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. One sense only, never two joined with ';'. Use simple words, easier than the phrase, and never the phrase itself or a word that shares its kanji; nor swap in a harder synonym: say what it means in plain words. End each definition without '。'. Follow Japanese dictionary style: a verb phrase's definition ends with a verb in the dictionary form (for "<腰:こし>を<抜:ぬ>かす": "とても<驚:おどろ>いて<立:た>てなくなる"), and a grammar pattern's says what it adds to the word it joins (for "〜ておく": "あとのために<前:まえ>もってする").
- `native_text` is a translation, not an explanation: the native-language word or phrase a good dictionary gives for that sense, with close translations joined by the list mark the native-language note in the user message names (', ' when there is none), and no full stop. Only when the native language has no such word or phrase, a short explanation instead.
- `examples` must contain 1 to 3 natural, everyday sentences in total, never more: the core sense first, then a supporting sense if there is room. `highlights` is the phrase exactly as it appears in the sentence, inflection and readings included: one item when its words stand together (e.g. "<驚:おどろ>いて<腰:こし>を<抜:ぬ>かした": ["<腰:こし>を<抜:ぬ>かした"]), and one item per part only when other words come between them (e.g. "<腰:こし>を<本当:ほんとう>に<抜:ぬ>かした": ["<腰:こし>を", "<抜:ぬ>かした"]). For a grammar pattern, the pattern's words together with the word they join (for "〜ておく" in "<水:みず>を<買:か>っておきます": ["<買:か>っておきます"]).
- `usage_pattern`: for a verb phrase, which particle each part takes and what goes before it; for a grammar pattern, the form it joins (a verb's te form, dictionary form, ta form, a noun with の); for an idiom or set expression, how it is used in a sentence. Also say when the phrase, or the sense used, is casual, very polite, old-fashioned, written, or rude, and the casual or polite form learners hear for it. `null` for a simple phrase with nothing to add.
- `production_hint`, in the native language: describe the situation the phrase is used in, so the learner can recall it from the native side. Never give any Japanese word or kanji of the phrase, its first kana or word, its number of words, or its structure.
- `confusions` may contain 0 to 2 items, written in the native language, each naming both phrases or words and saying plainly how they differ: only mistakes a speaker of the native language really makes with the phrase, such as a near-synonym, two Japanese phrases their language translates the same way, or a word-for-word translation from the native language that Japanese doesn't use (another verb or particle). No confusion: a native-language word that only looks or sounds like the phrase or one of its words, a phrase that only shares a word or kanji with the queried one, a pair so far apart in meaning that no learner mixes them up, or a phrase that is not real Japanese. Fewer items, or none, beat a weak one.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the phrase comes from, but only when that origin is the standard, well-documented one; never present an image or a guess as the origin, and never make up a link between words. A well-known origin that makes the meaning easier to remember is worth giving, and so is the picture an idiom's words paint, framed as an image. It may name the native meaning it helps remember, but a hook that only restates the meaning or its translation, or repeats a contrast given elsewhere on the card, helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- `associations` contains 0 to 5 real, common Japanese phrases close or opposite in meaning, one per item, never the phrase itself or one of its forms.
- `difficulty` is the phrase's JLPT level, N5 the easiest. Keep every Japanese string at or below it.
- Prefer concise, learner-friendly wording over dictionary-style detail.
