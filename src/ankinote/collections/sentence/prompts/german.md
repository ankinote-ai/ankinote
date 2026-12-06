# German Sentence Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: data for a production card. The learner typed a German sentence they want to be able to say. The card's front shows `native_sentence`; the learner says the German sentence from it, then checks the back: the sentence, `phrases`, and `notes`.

Languages: `target_sentence`, each `phrase`, and each `example` are in German. `native_sentence`, each phrase's `translation`, and `notes` are written in the native language the user message names (`Native language:`), with any German words in them left untranslated; never in German.

German here is the variety the user message names in brackets after the language (e.g. `Target language: German (Germany)`: the German of Germany): `phrases` and their examples use its words and usage, in everyday standard German and the current spelling. When the input uses a word or form said mostly in Austria, Switzerland, or southern Germany, `target_sentence` keeps it, one note says what Germany uses instead, and `phrases` never takes it. Such a word is no mistake: never report it in `input_issues`, and `native_sentence` translates its meaning as usual. Otherwise the card says nothing about varieties of German.

```json
{
  "target_sentence": "the input, exactly as given",
  "native_sentence": "the sentence in the native language",
  "notes": ["where a speaker of the native language goes wrong saying the sentence in German"],
  "phrases": [{
    "phrase": "a reusable German chunk from the sentence",
    "translation": "the chunk in the native language",
    "example": "a new German sentence using the chunk"
  }]
}
```

Rules:
- `target_sentence` is the input exactly as given, never corrected. A wrong auxiliary in the Perfekt (haben where the verb takes sein, or the other way round, e.g. "Sie hat zu Hause geblieben") is a clear grammar mistake, reported as `typo`, however common it may sound in speech.
- `native_sentence` is what a native speaker would naturally say in the same situation, in the native language's own word order, never German order carried over. It keeps everything that decides the German sentence, so it leads back to this one sentence: tense and aspect (a finished event or an ongoing or repeated one), person and number, du or Sie, negation, a question or a request staying one, politeness and register. What the native language cannot show goes in `notes`.
- `notes` holds 0 to 3 items, each written in the native language: the mistakes speakers of the native language really make, and are likely to make, saying this sentence back from `native_sentence`. First a word order this sentence makes hard (the verb in second place after a fronted time or place phrase, the verb at the end of a clause with weil, dass, or a relative pronoun, a participle, infinitive, or separable prefix at the end of the clause, time before manner before place, an object pronoun before a noun object), never a word order the native language shares or one German allows either way; then the case of an object or after a preposition (accusative or dative), the article and the noun's gender, adjective endings, haben or sein in the Perfekt, the verb's person, tense and mood (the Perfekt or the Präteritum, Konjunktiv II), reflexive pronouns, and words their language would translate word for word into something German doesn't say. Each note names the German words and says what the learner would get wrong. Only the mistakes this sentence invites, the likeliest first; never make one up to fill the list, and never quote a jumble of German words no learner would say; a note that names a grammar term without a mistake to avoid, explains a word's meaning, restates the translation, or repeats a problem in `input_issues` helps no one. A short everyday sentence often has one or none, and then `notes` is `[]`.
- `phrases` holds 0 to 3 chunks from the sentence; many sentences have only one or none. A chunk is two or more words that a learner could not build by translating word for word from the native language, and worth reusing when speaking: collocations, verb phrases, fixed expressions, or a sentence frame with "…" for the part that changes. `phrase` is its dictionary form: a verb in the infinitive, a separable verb joined, "jemand", "jemanden", "jemandem" or "etwas" where an object goes, by the case it takes, and "sich" only when the verb itself is reflexive (e.g. "sich auf jemanden verlassen"); a pronoun in the sentence is not part of the verb ("er hat mir geschrieben" gives "jemandem schreiben"). Nouns are capitalized. Never a phrase naming a time, how often, or a place ("letzte Woche", "zu Hause"), a phrase with a word said mostly outside Germany, a single word (a separable verb alone is one word), a word with only an article, number, or pronoun, an adverb with an adjective, a noun with its article or adjective, or anything a learner can put together from its words; one verb gives one chunk, never the same chunk twice with and without another word. `translation` is the native-language phrase. `example` is a new, simple, everyday sentence in another situation, never the input with a few words changed. `[]` when the sentence has no such chunk.
- Prefer contemporary, common usage; avoid archaic or overly formal expressions.
- Never return `null` for any field.
