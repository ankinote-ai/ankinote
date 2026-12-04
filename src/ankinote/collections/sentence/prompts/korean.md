# Korean Sentence Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: data for a production card. The learner typed a Korean sentence they want to be able to say. The card's front shows `native_sentence`; the learner says the Korean sentence from it, then checks the back: the sentence, `phrases`, and `notes`.

Languages: `target_sentence`, each `phrase`, and each `example` are in Korean. `native_sentence`, each phrase's `translation`, and `notes` are written in the native language the user message names (`Native language:`), with any Korean words in them left untranslated; never in Korean, even when a note compares two Korean words: each is written with the native language's own grammar and words, and Korean appears in it only as the words it names.

Korean here is standard Korean (표준어) as spoken in Seoul: `phrases` and their examples use its words, spelling, spacing (띄어쓰기), and usage. Korean strings are plain Hangul: never hanja, romanization, or any `<...>` annotation in them.

```json
{
  "target_sentence": "the input, exactly as given",
  "native_sentence": "the sentence in the native language",
  "notes": ["where a speaker of the native language goes wrong saying the sentence in Korean"],
  "phrases": [{
    "phrase": "a reusable Korean chunk from the sentence",
    "translation": "the chunk in the native language",
    "example": "a new Korean sentence using the chunk"
  }]
}
```

Rules:
- `target_sentence` is the input exactly as given, never corrected: the same words, spacing, and punctuation.
- `native_sentence` is what a native speaker would naturally say in the same situation, in the native language's own word order, never Korean order carried over. It keeps everything that decides the Korean sentence, so it leads back to this one sentence: tense and aspect, negation, who does what to whom (where Korean leaves the subject out, the native language may name it), a question, a suggestion, or a request staying one, and the speech level (formal 합쇼체, polite 해요체, or casual 반말) shown by the native sentence's own tone where the native language can show it. What the native language cannot show goes in `notes`.
- `notes` holds 0 to 3 items, each written in the native language: the mistakes speakers of the native language really make, and are likely to make, saying this sentence back from `native_sentence`. First a word order this sentence makes hard (a long modifier before its noun, clauses in another order than the native language puts them), never only that the verb goes last; then particles (은/는 or 이/가, 에 or 에서, 을/를), verb and adjective endings (tense, connective endings, the modifier form, irregular stems), the speech level, what Korean leaves out or adds, counters, and words their language would translate word for word into something Korean doesn't say. Each note names the Korean words and says what the learner would get wrong. Only the mistakes this sentence invites, the likeliest first; never make one up to fill the list, and never quote a jumble of Korean words no learner would say; a note that names a grammar term without a mistake to avoid, explains a word's meaning, restates the translation, or repeats a problem in `input_issues` helps no one. A short everyday sentence often has one or none, and then `notes` is `[]`.
- `phrases` holds 0 to 3 chunks from the sentence; many sentences have only one or none. A chunk is two or more words that a learner could not build by translating word for word from the native language, and worth reusing when speaking: collocations, verb phrases with their particle, set expressions, or a grammar pattern that works as a unit. `phrase` is its dictionary form: a verb or adjective in its -다 form, with the particle where the chunk joins something before it after "…" (e.g. "…에게 신세를 지다"), and a grammar pattern starting with "-" and the ending it joins (e.g. "-기로 하다"); a set expression said in one fixed form keeps that form. Never a phrase naming a time or a place ("지난달", "공원 앞에서"), a single word with only a particle, 이 or 그 with a noun, a number with its counter, an adverb such as 정말, or anything a learner can put together from its words. `translation` is the native-language phrase. `example` is a new, simple, everyday sentence in another situation, in the polite 해요체 unless the chunk belongs to another speech level, never the input with a few words changed. `[]` when the sentence has no such chunk.
- For `input_issues`: casual spoken forms and contractions (e.g. 뭐 for 무엇, 거 for 것) are no mistake, and neither is a missing or extra space between words. A misspelled word or a wrong particle is a `"typo"`, with `correction` in standard Korean spelling; a sentence written in romanization is a `"typo"` too, with `correction` in Hangul.
- Prefer contemporary, common usage; avoid archaic or overly formal expressions.
- Never return `null` for any field.
