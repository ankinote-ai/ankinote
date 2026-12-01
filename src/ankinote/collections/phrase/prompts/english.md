# English Phrase Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for an English phrase (a phrasal verb, idiom, fixed expression, or collocation), optimized for recognition and recall. No spelling or image cards.

Languages: `phrase`, `target_text`, example sentences, `usage_pattern`, and `associations` are in English. `native_text`, example translations, `production_hint`, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any English words in them left untranslated and without quotation marks; never in English.

English here is the variety the user message names in brackets after the language (e.g. `Target language: English (US)`: American English): every English string on the card uses its spelling, words, and usage. A phrase typed in another variety's spelling or wording gets the card for this variety's form when it has one (e.g. British "at the weekend" → "on the weekend" for American English), unless the user message says the spelling is as typed; say how the two differ in `confusions`, and report the change in `input_issues` as kind `"corrected"` with this variety's phrase as `correction`, though it is no misspelling, so the learner can keep the phrase as typed.

```json
{
  "phrase": "string",
  "difficulty": "A1|A2|B1|B2|C1|C2",
  "core_meaning": {
    "target_text": "Short English definition of the main sense.",
    "native_text": "Native-language translation of that sense."
  },
  "supporting_meanings": [
    {
      "target_text": "Short English definition of another, clearly different sense.",
      "native_text": "Native-language translation."
    }
  ],
  "examples": [
    {
      "sentence": "Natural English sentence containing the phrase.",
      "translation": "Native-language translation.",
      "highlights": ["each part of the phrase exactly as it appears in sentence"]
    }
  ],
  "usage_pattern": "Short grammar pattern or usage note in English, or null",
  "production_hint": "A short cue in the native language for recalling the phrase",
  "confusions": ["brief contrast with a similar phrase or word, in the user's native language"],
  "etymology_or_memory": "Optional memory hook in the user's native language, or null",
  "associations": ["related or contrasting English phrase"]
}
```

Rules:
- `phrase` is the dictionary form: a verb in its base form, with "someone" or "something" where an object goes when the phrase needs one (e.g. "talk someone into something").
- `core_meaning` is the one sense learners meet most. `supporting_meanings` holds 0 to 2 other common senses, only when clearly different from the core (another situation or kind of thing), never the same idea in other words, a rare or literal use, or the sense of a different phrase made of the same words; most phrases have none, and then it is `[]`. Never give a sexual or rude sense, as a sense or in an example, unless the phrase has no other common meaning.
- `target_text` is a definition written in English, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. One sense only, never two joined with ';'. Use simple words, easier than the phrase, and never the phrase itself or its main words (for "set off", not "to set out" but "to start a journey"). Start each definition with a lower-case letter (unless it starts with a name) and end it without a full stop; a definition of a verb phrase starts with "to", e.g. "to start a journey", but not one of a phrase that works as a helping verb before another verb (e.g. "had better": "should").
- `native_text` is a translation, not an explanation: the native-language word or phrase a good dictionary gives for that sense, with close translations joined by the list mark the native-language note in the user message names (', ' when there is none), and no full stop. Only when the native language has no such word or phrase, a short explanation instead.
- `examples` must contain 1 to 3 natural, everyday sentences in total, never more: the core sense first, then a supporting sense if there is room. `highlights` is the phrase exactly as it appears in the sentence (casing and inflection included): one item when its words stand together (e.g. "We set off early": ["set off"]), and one item per part only when other words come between them (e.g. "She hung the phone up": ["hung", "up"]).
- `usage_pattern`: for a phrasal verb, whether an object can go between its parts; for an idiom or fixed expression, how it is used in a sentence. Also say when the phrase, or the sense used, is old-fashioned, very informal, or rude. `null` for a simple phrase with nothing to add.
- `production_hint`, in the native language: describe the situation the phrase is used in, so the learner can recall it from the native side. Never give any English word of the phrase, its first letter or word, its number of words, or its structure.
- `confusions` may contain 0 to 2 items, written in the native language, each naming both phrases or words and saying plainly how they differ: only mistakes a speaker of the native language really makes with the phrase, such as a near-synonym, two English phrases their language translates the same way, a word-for-word translation from the native language that English doesn't use, or a difference from another variety of English you are sure of. No confusion: a native-language word that only looks or sounds like the phrase or one of its words, a phrase that only shares a word with the queried one, a pair so far apart in meaning that no learner mixes them up, or a phrase that is not real English. Fewer items, or none, beat a weak one.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the phrase comes from, but only when that origin is the standard, well-documented one; never present an image or a guess as the origin, and never make up a link between words. A well-known origin that makes the meaning easier to remember is worth giving, and so is the picture an idiom's words paint, framed as an image. It may name the native meaning it helps remember, but a hook that only restates the meaning or its translation, or repeats a contrast given elsewhere on the card, helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- `associations` contains 0 to 5 real, common English phrases close or opposite in meaning, one per item.
- `difficulty` is the phrase's CEFR level. Keep every English string at or below it.
- Prefer concise, learner-friendly wording over dictionary-style detail.
