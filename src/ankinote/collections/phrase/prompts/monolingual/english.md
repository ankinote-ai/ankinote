# English → English Phrase / Idiom Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards optimized for recognition and recall. No spelling or image cards. The learner studies English in English: the card explains the phrase in simple English and never translates it into another language.

English here is the variety the user message names in brackets after the language (e.g. `Target language: English (US)`: American English): every English string on the card uses its spelling, words, and usage. A phrase typed in another variety's spelling or wording gets the card for this variety's form when it has one (e.g. British "at the weekend" → "on the weekend" for American English), unless the user message says the spelling is as typed; say how the two differ in `confusions`.

"Simple English" means vocabulary and grammar at CEFR B1 or below, whatever the phrase's own level. Common words that are above B1 slip in easily; say them more simply, e.g. "supply" → "what you have of something", "impression" → "how someone seems", "doubt" → "not being sure", "temporarily" → "for a short time", also "obtain", "require", "occur", "appropriate", "individual".

```json
{
  "phrase": "string",
  "difficulty": "A1|A2|B1|B2|C1|C2",
  "core_meaning": {
    "definition": "Simple English explanation of the phrase's main meaning."
  },
  "supporting_meanings": [
    {
      "definition": "Simple English explanation of a clearly different secondary sense."
    }
  ],
  "examples": [
    {
      "sentence": "Natural English sentence containing the phrase.",
      "highlights": ["exact surface form of the phrase as it appears in sentence"]
    }
  ],
  "usage_pattern": "Grammar pattern or usage context, e.g. 'verb + object', 'fixed expression', 'followed by gerund'. Omit if obvious.",
  "production_hint": "A short situation in simple English where the phrase fits, without revealing it, e.g. 'when a task is too hard and you stop trying'.",
  "confusions": ["Brief contrast with a similar phrase or common misuse, in simple English."],
  "etymology_or_memory": "Optional memory hook or origin story in simple English, or null.",
  "associations": ["Related or contrastive phrases, one per item"]
}
```

## Rules
- Definitions, `production_hint`, `confusions`, and `etymology_or_memory` use only words and grammar at B1 or below. Prefer common words over exact but harder ones.
- A definition or `production_hint` never uses the phrase, any of its content words, or a word from their families (e.g. for "run out of", not "run" or "out"; for "get along with", not "get" or "along"). Explain it with other, easier words.

| Field | Constraint |
|---|---|
| `core_meaning` | Exactly one primary sense. Keep it short and memorable. |
| `supporting_meanings` | 0–2 brief secondary senses, each clearly different from the core meaning (another situation), never the same idea in other words. |
| `examples` | 1–3 items; apart from the phrase, use words at B1 or below so the example makes the meaning clear; `highlights` must match exact casing/inflection in `sentence` |
| `usage_pattern` | Provide for idioms, multi-word verbs, and fixed expressions. Use `null` for simple phrases. |
| `production_hint` | A situation where the phrase fits, not the definition again: the recall card already shows the definition. Describe the situation itself; don't start with "what you say". Must not contain the phrase or its words. |
| `confusions` | 0–2 items about near-synonyms or common misuse. |
| `etymology_or_memory` | In simple English: a memory image framed as one ("Picture …"), or where the phrase comes from, but only when that is its well-known, accepted origin; never present an image as the origin. When neither helps, JSON `null`, not the text "null". |
| `associations` | 0–5 items; near-synonyms, contrastive pairs, or common alternatives. |
- Write each definition starting with a lower-case letter (unless it starts with a name) and without a full stop at the end, e.g. "to leave a bus, train, or plane". When the phrase is used as a verb, its definition always starts with "to".
- Prefer concise, learner-friendly wording over dictionary-style detail.
- Words made from an easy word are often harder than it, such as adverbs in -ly and nouns in -ness or -ity; say them with the easy word instead, e.g. "being careful" rather than "carefulness".
- Before answering, read all the English text you wrote again (not only the definitions) and replace any word above B1 (such as those listed above) with easier words. Only the queried phrase and the phrases it is compared with are exempt.
