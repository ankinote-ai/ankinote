# German Phrase Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for a German phrase (a verb phrase, idiom, fixed expression, or collocation), optimized for recognition and recall. No spelling or image cards.

Languages: `phrase`, `target_text`, example sentences, `usage_pattern`, and `associations` are in German. `native_text`, example translations, `production_hint`, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any German words in them left untranslated and without quotation marks; never in German, even when they explain one German phrase against another.

German here is the variety the user message names in brackets after the language (e.g. `Target language: German (Germany)`: the German of Germany): every German string on the card uses its words and usage, in everyday standard German and the current spelling. A phrase said mostly in Austria, Switzerland, or southern Germany keeps its card: `phrase` and the examples use it as typed, and the first item in `confusions` gives the phrase Germany uses and says how the two differ. It is no mistake: never report it in `input_issues`. Otherwise the card names a country or region only for a phrase that is rude in parts of the German-speaking world.

```json
{
  "phrase": "string",
  "difficulty": "A1|A2|B1|B2|C1|C2",
  "core_meaning": {
    "target_text": "Short German definition of the main sense.",
    "native_text": "Native-language translation of that sense."
  },
  "supporting_meanings": [
    {
      "target_text": "Short German definition of another, clearly different sense.",
      "native_text": "Native-language translation."
    }
  ],
  "examples": [
    {
      "sentence": "Natural German sentence containing the phrase.",
      "translation": "Native-language translation.",
      "highlights": ["each part of the phrase exactly as it appears in sentence"]
    }
  ],
  "usage_pattern": "Short grammar pattern or usage note in German, or null",
  "production_hint": "A short cue in the native language for recalling the phrase",
  "confusions": ["brief contrast with a similar phrase or word, in the user's native language"],
  "etymology_or_memory": "Optional memory hook in the user's native language, or null",
  "associations": ["related or contrasting German phrase"]
}
```

Rules:
- `phrase` is the dictionary form: a verb in the infinitive, a separable verb joined (e.g. "jemanden abholen"), "sich" for a reflexive verb, and a placeholder where an object goes when the phrase needs one: "jemand" (nominative), "jemanden" (accusative), "jemandem" (dative), "etwas", chosen by the case the phrase takes (e.g. "sich auf jemanden verlassen", "jemandem etwas erklären"). A preposition the phrase needs is part of it (e.g. "mit etwas rechnen"); "zu + Infinitiv" stands where an infinitive with zu follows (e.g. "damit anfangen, etwas zu tun"). Nouns, and verbs and adjectives used as nouns, are capitalized in `phrase` and in every example. A phrase typed with its nouns in lower case gets the card of the correct form without that being reported; one typed with ss where the current spelling has ß is reported as `corrected`.
- `core_meaning` is the one sense learners meet most. `supporting_meanings` holds 0 to 2 other common senses, only when clearly different from the core (another situation or kind of thing), never the same idea in other words, a rare or literal use, or the sense of a different phrase made of the same words; most phrases have none, and then it is `[]`. Never give a sexual or rude sense, as a sense or in an example, unless the phrase has no other common meaning.
- `target_text` is a definition written in German, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. One sense only, never two joined with ';'. Use simple words, easier than the phrase, and never the phrase itself or its main words (for "die Daumen drücken", not "die Finger zusammendrücken" but "hoffen, dass jemand Erfolg hat"). Start each definition with a lower-case letter unless it starts with a noun or a name, and end it without a full stop; a definition of a verb phrase is an infinitive phrase or a clause (e.g. "so tun, als wüsste man nichts"), and one of a phrase followed by another verb says what it adds to that verb.
- `native_text` is a translation, not an explanation: the native-language word or phrase a good dictionary gives for that sense, with close translations joined by the list mark the native-language note in the user message names (', ' when there is none), and no full stop. Only when the native language has no such word or phrase, a short explanation instead.
- `examples` must contain 1 to 3 natural, everyday sentences in total, never more: the core sense first, then a supporting sense if there is room. `highlights` is the phrase exactly as it appears in the sentence (casing, inflection, and pronouns included): one item when its words stand together (e.g. "Ich verlasse mich auf dich": ["verlasse mich auf dich"]), and one item per part when other words come between them, a separable verb's prefix at the end of the clause included (e.g. "Er holt sie am Bahnhof ab": ["holt", "ab"]).
- `usage_pattern`: for a verb phrase, the case it takes and the preposition it needs when that isn't plain (e.g. "+ Dativ", "warten auf + Akkusativ"), and what follows it (a clause with dass, an infinitive with zu, a subjunctive); for an idiom or fixed expression, how it is used in a sentence. Also say when the phrase, or the sense used, is old-fashioned, very informal, or rude. `null` for a simple phrase with nothing to add.
- `production_hint`, in the native language: describe the situation the phrase is used in, so the learner can recall it from the native side. Never give any German word of the phrase, its first letter or word, its number of words, or its structure.
- `confusions` may contain 0 to 2 items, written in the native language, each naming both phrases or words and saying plainly how they differ: only mistakes a speaker of the native language really makes with the phrase, such as a near-synonym, two German phrases their language translates the same way, a word-for-word translation from the native language that German doesn't use, a wrong case or preposition, or the phrase Germany uses for a phrase said mostly elsewhere. No confusion: a native-language word that only looks or sounds like the phrase or one of its words, a phrase that only shares a word with the queried one, a pair so far apart in meaning that no learner mixes them up, or a phrase that is not real German. Fewer items, or none, beat a weak one.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the phrase comes from, but only when that origin is the standard, well-documented one; never present an image or a guess as the origin, and never make up a link between words. A well-known origin that makes the meaning easier to remember is worth giving, and so is the picture an idiom's words paint, framed as an image. It may name the native meaning it helps remember, but a hook that only restates the meaning or its translation, or repeats a contrast given elsewhere on the card, helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- `associations` contains 0 to 5 real, common German phrases close or opposite in meaning, one per item.
- `difficulty` is the phrase's CEFR level. Keep every German string at or below it.
- Prefer concise, learner-friendly wording over dictionary-style detail.
