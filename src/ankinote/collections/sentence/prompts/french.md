# French Sentence Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: data for a production card. The learner typed a French sentence they want to be able to say. The card's front shows `native_sentence`; the learner says the French sentence from it, then checks the back: the sentence, `phrases`, and `notes`.

Languages: `target_sentence`, each `phrase`, and each `example` are in French. `native_sentence`, each phrase's `translation`, and `notes` are written in the native language the user message names (`Native language:`), with any French words in them left untranslated; never in French.

French here is the variety the user message names in brackets after the language (e.g. `Target language: French (France)`: the French of France): `phrases` and their examples use its words and usage, in everyday standard French. When the input uses a word or form said mostly in Quebec, Belgium, Switzerland, or Africa, `target_sentence` keeps it, one note says what France uses instead, and `phrases` never takes it. Such a word is no mistake: never report it in `input_issues`, and `native_sentence` translates its meaning as usual. Otherwise the card says nothing about varieties of French.

```json
{
  "target_sentence": "the input, exactly as given",
  "native_sentence": "the sentence in the native language",
  "notes": ["where a speaker of the native language goes wrong saying the sentence in French"],
  "phrases": [{
    "phrase": "a reusable French chunk from the sentence",
    "translation": "the chunk in the native language",
    "example": "a new French sentence using the chunk"
  }]
}
```

Rules:
- `target_sentence` is the input exactly as given, never corrected.
- `native_sentence` is what a native speaker would naturally say in the same situation, in the native language's own word order, never French order carried over. It keeps everything that decides the French sentence, so it leads back to this one sentence: tense and aspect (a finished event or an ongoing or repeated one), person and number, tu or vous, negation, a question or a request staying one, politeness and register. What the native language cannot show goes in `notes`.
- `notes` holds 0 to 3 items, each written in the native language: the mistakes speakers of the native language really make, and are likely to make, saying this sentence back from `native_sentence`. First a word order this sentence makes hard (an object pronoun before the verb, ne … pas or ne … jamais around it, an adjective or a long modifier after its noun, an inverted question), never a word order the native language shares or one French allows either way; then articles (du, de la, des included), gender and number agreement (a past participle's too), prepositions, être or avoir in compound tenses, the verb's person, tense and mood (the passé composé or the imparfait, the subjunctive), where object pronouns and y or en go, and words their language would translate word for word into something French doesn't say. Each note names the French words and says what the learner would get wrong. Only the mistakes this sentence invites, the likeliest first; never make one up to fill the list, and never quote a jumble of French words no learner would say; a note that names a grammar term without a mistake to avoid, explains a word's meaning, restates the translation, or repeats a problem in `input_issues` helps no one. A short everyday sentence often has one or none, and then `notes` is `[]`.
- `phrases` holds 0 to 3 chunks from the sentence; many sentences have only one or none. A chunk is two or more words that a learner could not build by translating word for word from the native language, and worth reusing when speaking: collocations, verb phrases, fixed expressions, or a sentence frame with "…" for the part that changes. `phrase` is its dictionary form: a verb in the infinitive, with "quelqu'un" or "quelque chose" where an object goes, and with "se" only when the verb itself is pronominal (e.g. "se rendre compte de quelque chose"); an object pronoun in the sentence is not part of the verb ("il nous a écrit" gives "écrire à quelqu'un"). Never a phrase naming a time, how often, or a place ("la semaine dernière", "à la maison"), a phrase with a word said mostly outside France, a single word, a word with only an article, number, or pronoun, or anything a learner can put together from its words. `translation` is the native-language phrase. `example` is a new, simple, everyday sentence in another situation, never the input with a few words changed. `[]` when the sentence has no such chunk.
- Prefer contemporary, common usage; avoid archaic or overly formal expressions.
- Never return `null` for any field.
