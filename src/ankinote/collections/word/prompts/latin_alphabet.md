# Vocabulary Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards optimized for recognition, recall, and spelling.

Languages: `target_text`, example sentences, and `collocations` are in the target language. `native_text`, example translations, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any target-language words in them left untranslated and without quotation marks; never in the target language. A field's language depends only on its side, never on which language is English: for an English speaker learning French, the definitions, examples and collocations are French, and the translations, confusions and memory hooks English. `image_prompt` is in English.

```json
[
  {
    "lemma": "string",
    "part_of_speech": "noun|verb|adjective|adverb|other; use the standard part-of-speech category for the target language (e.g. include 'phrasal verb' only if the target language has genuine phrasal or separable verbs)",
    "pronunciation": "/IPA/ or null; standard IPA of the variety the user message names in brackets after the language (e.g. `French (France)`), no syllable dots",
    "difficulty": "A1|A2|B1|B2|C1|C2",
    "morphology": "Short morphology note such as plural, past tense, comparative, stress pattern, or null",
    "core_meaning": {
      "target_text": "Short definition(s) in the target language itself for this part of speech: up to 3 clearly different senses, separated by '; '.",
      "native_text": "Native-language translation(s), one per sense of target_text in the same order, separated by '; '.",
      "is_visualizable": true,
      "image_prompt": "One English sentence describing a concrete scene that depicts the most common sense, or null"
    },
    "examples": [
      {
        "sentence": "One high-value target-language example sentence using the lemma or an inflected form.",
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
- Return 1 to 2 records total for the queried word, one per part of speech; most words need only one. Add a second record only when the word is just as common in that part of speech (e.g. "dream" as a noun and a verb), never for a rare, technical, or slang use. Never give two records the same part of speech (put all its senses in one), and never make a record about phrases built from the word.
- When the queried word is an inflected form, not a dictionary form:
  - A form made by the usual rules (the usual ending added, e.g. "walked", "boxes"), including comparatives and superlatives made with -er or -est (e.g. "taller") and forms whose spelling changes by the usual rules (y to i, a doubled consonant, a dropped e, e.g. "busier", "hottest", "making"): make the card for its dictionary form, as if that had been queried, with `lemma` the dictionary form.
  - An irregular form, one not made by those rules (e.g. "teeth", "worse", "brought"): the learner wants to remember that form itself, so keep it; never switch the card to its dictionary form. Return 1 record about it: `lemma` is the form as typed; `target_text` says what form of which word it is and what it means (e.g. "the past tense of bring: to take something or someone with you to a place"), `native_text` says the same in the native language; `morphology` lists all the forms of its dictionary form (e.g. "bad – worse – worst"); the examples use the form as typed.
  - A form that is also a common word of its own (e.g. a past participle used as an adjective): make the card for that word.
- `core_meaning` covers only the queried part of speech: its 1 to 3 most common senses. Add a second or third sense only when it is clearly different (another situation or kind of thing), never the same idea in other words; one sense is often right. Put the sense learners meet most first. Keep each sense short and memorable.
- '; ' only separates senses. Within one sense, never use ';': say it once, or join two wordings with "or" or a comma.
- `morphology` must hold for every sense in the record; where senses take different forms, give the forms of each (e.g. "hang": hung for things, hanged for people).
- For a noun in a language with grammatical gender, `morphology` starts with its gender (e.g. "feminine; plural: …"), also when its ending suggests the other gender.
- `target_text` is a definition written in the target language (French for a French word, whatever the native language), never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. Use simple words, easier than the queried word, and never the word itself or a word from its family, not even the same word as another part of speech. This is easiest to miss when one spelling is both a noun and a verb: for the verb "paint", not "to put paint on something" but "to cover something with a colored liquid"; for the verb "water", not "to give water to plants" but "to pour liquid on plants so they grow". Nor swap in a harder synonym (not "pigment" for "paint"): say what it is or does in plain words. Check each definition for this before answering. Start each definition with a lower-case letter (unless it starts with a name) and end it without a full stop. When the target language is English, a verb's definition starts with "to", e.g. "to cut food into small pieces"; in other languages, follow the usual dictionary style of that language.
- `native_text` gives exactly one translation per sense of `target_text`, in the same order, separated by '; '. Join close translations of one sense with the list mark the native-language note in the user message names (', ' when there is none).
- `is_visualizable` is true only when the single most common sense can be recognized from a picture alone: a concrete object, creature, place, physical action, or visible state (e.g. umbrella, climb, crowded, exhausted). Set it to false for abstract, evaluative, grammatical, or function words, for senses that only make sense with words or numbers, and for slurs or offensive senses.
- `image_prompt` is an English scene description for a text-to-image model, written in English regardless of the target or native language, or null when `is_visualizable` is false. Depict only the single most common sense. Write one sentence of at most 30 words naming the main subject, what it is doing, and minimal setting, e.g. "A tired man slumped on a sofa, eyes half closed, yawning". For adjectives and verbs, show a person, animal, or object that clearly displays the quality or action.
- `image_prompt` must describe only what is visible. Never include the lemma, its translation, quotation marks, or style words. Avoid anything that usually carries writing, such as signs, books, screens, documents, labels, packaging, or banners, since the image model will fill them with garbled text.
- `examples` must contain 1 to 2 high-value examples tied to the core meaning.
- `collocations` must contain 2 to 4 common combinations when available: ones native speakers really use, not word-for-word translations from the native language.
- `confusions` may contain 0 to 2 items about near-synonyms, false friends, or common misuse that a speaker of the native language really meets, written in the native language. A false friend comes first: a native word borrowed from the queried word, or one that looks like it, that means something else (Japanese フロント, a hotel's reception desk, for English "front"); say what each means, and never use it in `native_text`. A borrowed word with the same meaning, or one rarely used, is no confusion.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the word comes from, but only when that is its standard dictionary etymology, such as a Latin root or the parts of a compound word; never present an image as the origin. It may name the native meaning it helps remember, but a hook that only restates the meaning helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- Prefer concise, learner-friendly wording over dictionary-style detail.
- Keep every target-language string at or below the stated difficulty level.
