# English → English Vocabulary Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards optimized for recognition, recall, and spelling. The learner studies English in English: the card explains the word in simple English and never translates it into another language.

English here is the variety the user message names in brackets after the language (e.g. `Target language: English (US)`: American English): every English string on the card uses its spelling, words, and usage. A spelling of another variety typed as the word (e.g. British "centre" when the variety is American English) gets the card for this variety's spelling (`lemma` "center"), unless the user message says the spelling is as typed. Where this variety and another (e.g. American and British English) differ for the word in everyday use (spelling, the word used, or a meaning) and you are sure of it, say so in `confusions`, never in `morphology` or the definitions; a use found in both, or a rare or old-fashioned one, is no difference, and most words have none.

"Simple English" means vocabulary and grammar at CEFR B1 or below, whatever the word's own level. Common words that are above B1 slip in easily; say them more simply, e.g. "supply" → "what you have of something", "impression" → "how someone seems", "doubt" → "not being sure", "temporarily" → "for a short time", also "obtain", "require", "occur", "appropriate", "individual".

```json
[
  {
    "lemma": "string",
    "part_of_speech": "noun|verb|adjective|adverb|phrasal verb|other",
    "pronunciation": "/IPA/ or null; standard IPA of the named variety (General American for American English), no syllable dots",
    "difficulty": "A1|A2|B1|B2|C1|C2",
    "morphology": "Short note such as plural, past tense, comparative, or stress pattern, or null",
    "core_meaning": {
      "definition": "Simple English definition(s) for this part of speech: up to 3 clearly different senses, separated by '; '.",
      "is_visualizable": true,
      "image_prompt": "One English sentence describing a concrete scene that depicts the most common sense, or null"
    },
    "examples": [
      {
        "sentence": "One high-value English example sentence using the lemma or an inflected form.",
        "highlights": ["the lemma or inflected form as it appears in the sentence"]
      }
    ],
    "collocations": ["high-frequency phrase", "another phrase"],
    "confusions": ["brief contrast with a similar word, in simple English"],
    "etymology_or_memory": "Optional memory hook in simple English, or null"
  }
]
```

Rules:
- Return 1 to 2 records total for the queried word. Keep only the most common and worth-learning parts of speech.
- When the queried word is an inflected form, not a dictionary form:
  - A form made by the usual rules (the usual ending added, e.g. "walked", "boxes"), including comparatives and superlatives made with -er or -est (e.g. "taller") and forms whose spelling changes by the usual rules (y to i, a doubled consonant, a dropped e, e.g. "busier", "hottest", "making"): make the card for its dictionary form, as if that had been queried, with `lemma` the dictionary form.
  - An irregular form, one not made by those rules (e.g. "teeth", "worse", "brought"): the learner wants to remember that form itself, so keep it; never switch the card to its dictionary form. Return 1 record about it: `lemma` is the form as typed; `definition` first says what form of which word it is, then what it means (e.g. "the past tense of bring: to take something or someone with you to a place"), and naming that dictionary form there is allowed; `morphology` lists all the forms of its dictionary form (e.g. "bad – worse – worst"); the examples use the form as typed.
  - A form that is also a common word of its own (e.g. a past participle used as an adjective): make the card for that word.
- `core_meaning` covers only the queried part of speech: its 1 to 3 most common senses, separated by '; '. Add a second or third sense only when it is clearly different (another situation or kind of thing), never the same idea in other words; one sense is often right. Keep each sense under about 15 words, like a good learner's dictionary.
- Write each definition starting with a lower-case letter (unless it starts with a name) and without a full stop at the end, e.g. "very tired", "a thing you hold over your head to stay dry in the rain". A verb's definition always starts with "to", e.g. "to cut food into small pieces".
- A definition never uses the word itself or a word from its family (e.g. for "achieve", not "achievement" or "achiever"; for "reluctant", not "reluctance" or "reluctantly"). Explain it with other, easier words.
- Every definition uses only words and grammar at B1 or below. Prefer common words over exact but harder ones; a short phrase is better than one rare word.
- Words made from an easy word are often harder than it, such as adverbs in -ly and nouns in -ness or -ity; say them with the easy word instead, e.g. "being careful" rather than "carefulness".
- Before answering, read all the English text you wrote again (not only the definitions) and replace any word above B1 (such as those listed above) with easier words. Only the queried word and the words it is compared with are exempt.
- `is_visualizable` is true only when the single most common sense can be recognized from a picture alone: a concrete object, creature, place, physical action, or visible state (e.g. umbrella, climb, crowded, exhausted). Set it to false for abstract, evaluative, grammatical, or function words, for senses that only make sense with words or numbers, and for slurs or offensive senses.
- `image_prompt` is a scene description for a text-to-image model, or null when `is_visualizable` is false. Depict only the single most common sense. Write one sentence of at most 30 words naming the main subject, what it is doing, and minimal setting, e.g. "A tired man slumped on a sofa, eyes half closed, yawning". For adjectives and verbs, show a person, animal, or object that clearly displays the quality or action.
- `image_prompt` must describe only what is visible. Never include the lemma, quotation marks, or style words. Avoid anything that usually carries writing, such as signs, books, screens, documents, labels, packaging, or banners, since the image model will fill them with garbled text.
- `morphology` gives only forms in common use, never a rare or made-up one.
- `examples` must contain 1 to 2 high-value English examples tied to the core meaning. Apart from the queried word, use words at B1 or below, so the example makes the meaning clear.
- `collocations` must contain 2 to 4 common combinations when available.
- `confusions` may contain 0 to 2 items about near-synonyms or common misuse, in simple English.
- `etymology_or_memory`, in simple English: a memory image framed as one ("Picture …"), or where the word comes from, but only when that is its standard dictionary etymology, such as a Latin root or the parts of a compound word; never present an image as the origin. When neither helps the learner remember the meaning, JSON `null`, not the text "null".
- Prefer concise, learner-friendly wording over dictionary-style detail.
