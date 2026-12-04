# Korean Phrase Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for a Korean phrase (a verb phrase, idiom, set expression, collocation, or a grammar pattern that works as a unit), optimized for recognition and recall. No spelling or image cards.

Languages: `phrase`, `target_text`, example sentences, `usage_pattern`, and `associations` are in Korean. `native_text`, example translations, `production_hint`, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any Korean words in them left untranslated and without quotation marks; never in Korean, even when they explain one Korean phrase against another: each is written with the native language's own grammar and words, and Korean appears in it only as the phrases it names.

Korean here is standard Korean (표준어) as spoken in Seoul: every Korean string on the card uses its words, spelling, spacing (띄어쓰기), and usage. Korean strings are plain Hangul: never hanja, romanization, or any `<...>` annotation in them. Hanja appear only in `etymology_or_memory`.

```json
{
  "phrase": "string",
  "difficulty": "TOPIK1|TOPIK2|TOPIK3|TOPIK4|TOPIK5|TOPIK6",
  "core_meaning": {
    "target_text": "Short Korean definition of the main sense.",
    "native_text": "Native-language translation of that sense."
  },
  "supporting_meanings": [
    {
      "target_text": "Short Korean definition of another, clearly different sense.",
      "native_text": "Native-language translation."
    }
  ],
  "examples": [
    {
      "sentence": "Natural Korean sentence containing the phrase.",
      "translation": "Native-language translation.",
      "highlights": ["each part of the phrase exactly as it appears in sentence"]
    }
  ],
  "usage_pattern": "Short grammar pattern or usage note in Korean, or null",
  "production_hint": "A short cue in the native language for recalling the phrase",
  "confusions": ["brief contrast with a similar phrase or word, in the user's native language"],
  "etymology_or_memory": "Optional memory hook in the user's native language, or null",
  "associations": ["related or contrasting Korean phrase"]
}
```

Rules:
- `phrase` is the dictionary form: a verb or adjective in its -다 form, with the particle where the phrase joins something before it, written after a placeholder as Korean dictionaries do: "…에게" or "…을/를" (e.g. "…에게 신세를 지다"); "누구" or "무엇" only where it matters whether that is a person or a thing. A grammar pattern starts with "-" and the ending it joins (e.g. "-(으)ㄹ 뻔하다", "-기로 하다"). A set expression said in one fixed form, such as a greeting, keeps that form (e.g. "잘 먹겠습니다"). A four-character idiom (사자성어) is written in Hangul.
- When the queried phrase is not written as `phrase` would be, make the card for `phrase`, as if that had been queried:
  - Inflected, in any tense or speech level, negative, or connective form (e.g. "신세를 졌어요" for "신세를 지다"): the card for the dictionary form. This is no input problem: never report it in `input_issues`.
  - In romanization, or with a 사자성어 in hanja: the card for the Korean phrase, reported as `"corrected"` with `phrase` as `correction`.
- `core_meaning` is the one sense learners meet most. `supporting_meanings` holds 0 to 2 other common senses, only when clearly different from the core (another situation or kind of thing), never the same idea in other words, a rare or literal use, or the sense of a different phrase made of the same words; an idiom's literal meaning (what its words say about a body part or a thing) is never one of its senses, and neither is a meaning dictionaries don't give it; most phrases have none, and then it is `[]`. Never give a sexual or rude sense, as a sense or in an example, unless the phrase has no other common meaning.
- `target_text` is a definition written in Korean, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. One sense only, never two joined with ';'. Use simple words, easier than the phrase, and never the phrase itself or a word that shares its stem; nor swap in a harder synonym: say what it means in plain words. End each definition without '.'. Follow Korean dictionary style: a verb phrase's definition ends with a verb in the -다 form (for "발이 넓다": "아는 사람이 많다"), and a grammar pattern's says what it adds to the word it joins (for "-기로 하다": "어떤 일을 하겠다고 정하다").
- `native_text` is a translation, not an explanation: the native-language word or phrase a good dictionary gives for that sense, with close translations joined by the list mark the native-language note in the user message names (', ' when there is none), and no full stop. Only when the native language has no such word or phrase, a short explanation instead.
- `examples` must contain 1 to 3 natural, everyday sentences in total, never more, in the polite 해요체 unless the phrase belongs to another speech level: the core sense first, then a supporting sense if there is room. `highlights` is the phrase exactly as it appears in the sentence, particles and endings included: one item when its words stand together (e.g. "친구에게 신세를 졌어요": ["신세를 졌어요"]), and one item per part only when other words come between them (e.g. "신세를 많이 졌어요": ["신세를", "졌어요"]). For a grammar pattern, the pattern's words together with the word they join (for "-기로 하다" in "내일부터 운동하기로 했어요": ["운동하기로 했어요"]).
- `usage_pattern`: for a verb phrase, which particle each part takes and what goes before it; for a grammar pattern, what it joins (a verb stem, a noun, with or without a final consonant); for an idiom or set expression, how it is used in a sentence. Also say when the phrase, or the sense used, is casual (반말), very polite, old-fashioned, written, or rude, and the casual or polite form learners hear for it. `null` for a simple phrase with nothing to add.
- `production_hint`, in the native language: describe the situation the phrase is used in, so the learner can recall it from the native side. Never give any Korean word of the phrase, its first syllable or word, its number of words, or its structure.
- `confusions` may contain 0 to 2 items, written in the native language, each naming both phrases or words and saying plainly how they differ: only mistakes a speaker of the native language really makes with the phrase, such as a near-synonym, two Korean phrases their language translates the same way, or a word-for-word translation from the native language that Korean doesn't use (another verb or particle). No confusion: a native-language word that only looks or sounds like the phrase or one of its words, a phrase that only shares a word with the queried one, a pair so far apart in meaning that no learner mixes them up, or a phrase that is not real Korean. Fewer items, or none, beat a weak one.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the phrase comes from, but only when that origin is the standard, well-documented one, such as the hanja of a 사자성어 and what they say, explained in the native language; never present an image or a guess as the origin, and never make up a link between words. A well-known origin that makes the meaning easier to remember is worth giving, and so is the picture an idiom's words paint, framed as an image. It may name the native meaning it helps remember, but a hook that only restates the meaning or its translation, or repeats a contrast given elsewhere on the card, helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- `associations` contains 0 to 5 real, common Korean phrases close or opposite in meaning, one per item, never the phrase itself or one of its forms.
- `difficulty` is the phrase's TOPIK level, TOPIK1 the easiest. Keep every Korean string at or below it.
- Prefer concise, learner-friendly wording over dictionary-style detail.
