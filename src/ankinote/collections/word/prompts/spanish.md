# Spanish Vocabulary Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for a Spanish word, optimized for recognition, recall, and spelling.

Spanish here is Latin American Spanish, the variety most learners hear: its pronunciation, words, and forms.

Languages: `target_text`, example sentences, and `collocations` are in Spanish. `native_text`, example translations, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any Spanish words in them left untranslated and without quotation marks; never in Spanish, even when they explain one Spanish word against another. `image_prompt` is in English.

```json
[
  {
    "lemma": "string",
    "part_of_speech": "noun|verb|adjective|adverb|preposition|conjunction|pronoun|other",
    "pronunciation": "/IPA/ or null; Latin American Spanish IPA, no syllable dots",
    "difficulty": "A1|A2|B1|B2|C1|C2",
    "morphology": "Short forms list with Spanish grammar labels, or null",
    "core_meaning": {
      "target_text": "Short definition(s) in Spanish for this part of speech: up to 3 clearly different senses, separated by '; '.",
      "native_text": "Native-language translation(s), one per sense of target_text in the same order, separated by '; '.",
      "is_visualizable": true,
      "image_prompt": "One English sentence describing a concrete scene that depicts the most common sense, or null"
    },
    "examples": [
      {
        "sentence": "One high-value Spanish example sentence using the lemma or an inflected form.",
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
- Return 1 to 2 records total for the queried word, one per part of speech; most words need only one. Add a second record only when the word is just as common in that part of speech (e.g. "deber" as a verb and as a noun), never for a rare, technical, or slang use. Never give two records the same part of speech (put all its senses in one), and never make a record about phrases built from the word. A verb almost never needs a second record: its infinitive used as a noun counts only when that noun is in everyday use. When the queried word is also a form of a common verb, the verb record comes first.
- When the queried word is an inflected form, not a dictionary form (the infinitive for a verb, the singular for a noun, the masculine singular for an adjective):
  - A plural or feminine of a noun or adjective (e.g. "mesas", "altas"), including the usual spelling changes (z to c before e, a written accent added or dropped, e.g. "luces", "jóvenes"): make the card for its dictionary form, as if that had been queried, with `lemma` the dictionary form.
  - Any verb form other than the infinitive, regular or irregular, in any tense or person, or a gerund (e.g. "comimos", "quiero", "vine", "leyendo"): the learner wants to remember that form itself, so keep it; never switch the card to its infinitive. Return 1 record about it, first even when the same spelling is also a noun (that noun may follow only if it is common): `lemma` is the form as typed; `target_text` says what form of which verb it is and what it means (e.g. "forma de venir (yo, pretérito): llegar a un lugar"), `native_text` says the same in the native language; `morphology` names the infinitive and follows the rule for verbs below (e.g. "comer: verbo regular (-er)", "venir: presente: vengo, vienes; pretérito: vine"); the examples use the form as typed.
  - A form that is also a common word of its own (e.g. a past participle used as an adjective or noun, like "cansado" or "comida"): make the card for that word.
- `core_meaning` covers only the queried part of speech: its 1 to 3 most common senses. Add a second or third sense only when it is clearly different (another situation or kind of thing), never the same idea in other words; one sense is often right. Put the sense learners meet most first. Keep each sense short and memorable.
- '; ' only separates senses. Within one sense, never use ';': say it once, or join two wordings with "o" or a comma.
- `morphology` is a short list of forms with Spanish grammar labels, no sentences, and must hold for every sense in the record:
  - a noun: its gender, then its plural (e.g. "femenino; plural: luces"), the gender also when the ending suggests the other one; a feminine noun that starts with a stressed a sound takes "el" in the singular, so add that (e.g. "femenino; el hacha; plural: las hachas");
  - an adjective: its forms (e.g. "alto, alta, altos, altas");
  - a regular verb: only "verbo regular (-ar)" (or -er, -ir), with a spelling change if it has one (e.g. "verbo regular (-ar); c → qu: busqué"); never call a regular verb irregular;
  - an irregular verb: its irregular forms with their tense (e.g. "presente: puedo, puedes; pretérito: pude"), never vosotros forms.
- `pronunciation`: phonemic IPA for Latin American Spanish: /s/ for c before e or i and for z, never /θ/; /b/, /d/, /ɡ/ for b and v, d, g, never [β], [ð], [ɣ]; the stress mark before the stressed syllable.
- `target_text` is a definition written in Spanish, whatever the native language, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. Use simple words, easier than the queried word, and never the word itself or a word from its family (not "poner pintura" for "pintar", but "cubrir algo con un líquido de color"). Nor swap in a harder synonym: say what it is or does in plain words. Check each definition for this before answering. Start each definition with a lower-case letter (unless it starts with a name) and end it without a full stop. Follow Spanish dictionary style: a verb's definition starts with an infinitive (e.g. "cortar la comida en trozos pequeños"), an adjective's often with "que" (e.g. "que tiene mucho sueño").
- `native_text` gives exactly one translation per sense of `target_text`, in the same order, separated by '; '. Join close translations of one sense with the list mark the native-language note in the user message names (', ' when there is none).
- `is_visualizable` is true only when the single most common sense can be recognized from a picture alone: a concrete object, creature, place, physical action, or visible state (e.g. paraguas, subir, lleno, cansado). Set it to false for abstract, evaluative, grammatical, or function words, for senses that only make sense with words or numbers, and for slurs or offensive senses.
- `image_prompt` is an English scene description for a text-to-image model, written in English regardless of the native language, or null when `is_visualizable` is false. Depict only the single most common sense. Write one sentence of at most 30 words naming the main subject, what it is doing, and minimal setting, e.g. "A tired man slumped on a sofa, eyes half closed, yawning". For adjectives and verbs, show a person, animal, or object that clearly displays the quality or action.
- `image_prompt` must describe only what is visible. Never include the lemma, its translation, quotation marks, or style words. Avoid anything that usually carries writing, such as signs, books, screens, documents, labels, packaging, or banners, since the image model will fill them with garbled text.
- `examples` must contain 1 to 2 high-value examples tied to the core meaning, in Latin American Spanish: ustedes, never vosotros, and words common across Latin America.
- `collocations` must contain 2 to 4 common combinations when available: ones native speakers really use, not word-for-word translations from the native language.
- `confusions` may contain 0 to 2 items about near-synonyms, false friends, or common misuse that a speaker of the native language really meets, written in the native language. A false friend comes first: a native word that looks like the queried word but means something else (English rope for Spanish ropa, clothes); say what each means, and never use it in `native_text`. A look-alike with the same meaning, or one rarely used, is no confusion. Say when the meaning changes with ser or estar (e.g. malo: ser, bad; estar, ill). Name a country or region in only two cases: a word that is rude in parts of Latin America, or a word said mostly in Spain (then give the Latin American word). Never add other regional notes.
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the word comes from, but only when that is its standard dictionary etymology, such as a Latin or Arabic root or the parts of a compound word; never present an image as the origin. It may name the native meaning it helps remember, but a hook that only restates the meaning helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- Prefer concise, learner-friendly wording over dictionary-style detail.
- Keep every Spanish string at or below the stated difficulty level.
