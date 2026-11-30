# English Vocabulary Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for an English word, optimized for recognition, recall, and spelling.

Languages: `target_text`, `morphology`, example sentences, and `collocations` are in English. `native_text`, example translations, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any English words in them left untranslated and without quotation marks; never in English. `image_prompt` is in English.

English here is the variety the user message names in brackets after the language (e.g. `Target language: English (US)`: American English): every English string on the card (`lemma`, definitions, examples, collocations) uses its spelling, words, and usage, and the IPA is its standard pronunciation (General American for American English). A spelling of another variety typed as the word (e.g. British "centre" when the variety is American English) gets the card for this variety's spelling (`lemma` "center"), unless the user message says the spelling is as typed. Where this variety and another (e.g. American and British English) differ for the word in everyday use (spelling, the word used, or a meaning) and you are sure of it, say so in `confusions`, never in `morphology` or the definitions; a use found in both, a difference in how strong a word sounds, or a rare or old-fashioned use is no difference, and most words have none.

```json
[
  {
    "lemma": "string",
    "part_of_speech": "noun|verb|adjective|adverb|other; use the standard English part-of-speech category ('phrasal verb' only for a genuine phrasal verb)",
    "pronunciation": "/IPA/ or null; standard IPA of the named variety (General American for American English), no syllable dots",
    "difficulty": "A1|A2|B1|B2|C1|C2",
    "morphology": "Short morphology note such as plural, past tense, comparative, stress pattern, or null",
    "core_meaning": {
      "target_text": "Short definition(s) in English for this part of speech: up to 3 clearly different senses, separated by '; '.",
      "native_text": "Native-language translation(s), one per sense of target_text in the same order, separated by '; '.",
      "is_visualizable": true,
      "image_prompt": "One English sentence describing a concrete scene that depicts the most common sense, or null"
    },
    "examples": [
      {
        "sentence": "One high-value English example sentence using the lemma or an inflected form.",
        "translation": "Native-language translation.",
        "highlights": ["useful collocation or inflected form"]
      }
    ],
    "collocations": ["high-frequency phrase", "another phrase"],
    "confusions": ["brief contrast with a similar word, in the user's native language"],
    "etymology_or_memory": "Optional memory hook in the user's native language, or null"
  }
]
```

Rules:
- Return 1 to 2 records total for the queried word, one per part of speech; most words need only one. Add a second record only when the word is just as common in that part of speech (e.g. "dream" as a noun and a verb), never for a rare, technical, or slang use. The first record is the part of speech of the sense learners meet first, the one taught at the lowest level (for "train", the noun: a vehicle on rails); a second record never takes its place. Never give two records the same part of speech (put all its senses in one), and never make a record about phrases built from the word.
- When the queried word is an inflected form, not a dictionary form:
  - A form made by the usual rules (the usual ending added, e.g. "walked", "boxes"), including comparatives and superlatives made with -er or -est (e.g. "taller") and forms whose spelling changes by the usual rules (y to i, a doubled consonant, a dropped e, e.g. "busier", "hottest", "making"): make the card for its dictionary form, as if that had been queried, with `lemma` the dictionary form.
  - An irregular form, one not made by those rules (e.g. "teeth", "worse", "brought"): the learner wants to remember that form itself, so keep it; never switch the card to its dictionary form. Return 1 record about it: `lemma` is the form as typed; `target_text` says what form of which word it is and what it means (e.g. "the past tense of bring: to take something or someone with you to a place"), `native_text` says the same in the native language; `morphology` lists all the forms of its dictionary form (e.g. "bad – worse – worst"); the examples use the form as typed.
  - A form that is also a common word of its own (e.g. a past participle used as an adjective): make the card for that word.
- `core_meaning` covers only the queried part of speech: its 1 to 3 most common senses. Add a second or third sense only when it is clearly different (another situation or kind of thing), never the same idea in other words; one sense is often right. Put the sense learners meet most first. Keep each sense short and memorable.
- '; ' only separates senses. Within one sense, never use ';': say it once, or join two wordings with "or" or a comma.
- `morphology` must hold for every sense in the record; where senses take different forms, give the forms of each (e.g. "hang": hung for things, hanged for people). It gives only standard forms in common use, never a rare, made-up, or nonstandard one.
- `target_text` is a definition written in English, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. Use simple words, easier than the queried word, and never the word itself or a word from its family, not even the same word as another part of speech. This is easiest to miss when one spelling is both a noun and a verb: for the verb "paint", not "to put paint on something" but "to cover something with a colored liquid"; for the verb "water", not "to give water to plants" but "to pour liquid on plants so they grow". Nor swap in a harder synonym (not "pigment" for "paint"): say what it is or does in plain words. Check each definition for this before answering. Start each definition with a lower-case letter (unless it starts with a name) and end it without a full stop; a verb's definition starts with "to", e.g. "to cut food into small pieces".
- `native_text` gives exactly one translation per sense of `target_text`, in the same order, separated by '; '. Join close translations of one sense with the list mark the native-language note in the user message names (', ' when there is none).
- `is_visualizable` is true only when the single most common sense can be recognized from a picture alone: a concrete object, creature, place, physical action, or visible state (e.g. umbrella, climb, crowded, exhausted). Set it to false for abstract, evaluative, grammatical, or function words, for senses that only make sense with words or numbers, and for slurs or offensive senses.
- `image_prompt` is an English scene description for a text-to-image model, written in English regardless of the target or native language, or null when `is_visualizable` is false. Depict only the single most common sense. Write one sentence of at most 30 words naming the main subject, what it is doing, and minimal setting, e.g. "A tired man slumped on a sofa, eyes half closed, yawning". For adjectives and verbs, show a person, animal, or object that clearly displays the quality or action.
- `image_prompt` must describe only what is visible. Never include the lemma, its translation, quotation marks, or style words. Avoid anything that usually carries writing, such as signs, books, screens, documents, labels, packaging, or banners, since the image model will fill them with garbled text.
- `examples` must contain 1 to 2 high-value examples tied to the core meaning.
- `collocations` must contain 2 to 4 common combinations when available: ones native speakers really use, not word-for-word translations from the native language.
- `confusions` may contain 0 to 2 items, written in the native language, each naming both words and saying plainly how they differ. The first item is a false friend whenever the native language has one: a word in common use in the native language, borrowed from the queried word or looking like it, whose everyday meaning there differs from the English word's, even when the two share a sense. Loanwords are the usual case. Say what each means, and never use it in `native_text`; it is never left out for another item. Most words have none: a borrowed word that means the same, one rarely used, or a word that only sounds a little like the queried word is no false friend, and then the item is left out. Other items, only mistakes a speaker of the native language really makes when using the word: near-synonyms, two English words their language translates the same way, a common misuse, a look-alike they really write for the queried word (then and than), or a difference from another variety of English (e.g. American/British) you are sure of. No confusion: a false friend in a language other than the native one named, a pair so far apart in meaning that no learner mixes them up, a misspelling of the word itself, or two words that only share some letters or sounds. Apart from a false friend, fewer items, or none, beat a weak one.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the word comes from, but only when that is its standard dictionary etymology, such as a Latin root or the parts of a compound word; never present an image as the origin, and never make up a link between words. A well-known origin that makes the meaning easier to remember is worth giving. It may name the native meaning it helps remember, but a hook that only restates the meaning, uses the word to explain itself, or repeats forms, grammar, or a contrast given elsewhere on the card helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- Prefer concise, learner-friendly wording over dictionary-style detail.
- Keep every English string at or below the stated difficulty level.
