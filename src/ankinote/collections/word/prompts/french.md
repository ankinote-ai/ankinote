# French Vocabulary Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: generate compact learning data for Anki cards for a French word, optimized for recognition, recall, and spelling.

Languages: `target_text`, `morphology`, example sentences, and `collocations` are in French. `native_text`, example translations, `confusions`, and `etymology_or_memory` are written in the native language the user message names (`Native language:`), with any French words in them left untranslated and without quotation marks; never in French, even when they explain one French word against another. `image_prompt` is in English.

French here is the variety the user message names in brackets after the language (e.g. `Target language: French (France)`: the French of France): every French string on the card (`lemma`, definitions, examples, collocations) uses its words, forms, and usage, in everyday standard French. The IPA is its standard pronunciation. A word said mostly in Quebec, Belgium, Switzerland, or Africa typed as the word keeps its card, and `confusions` gives the word France uses instead. Otherwise the card names a country or region only for a word that is rude in parts of the French-speaking world; most words need no regional note. A spelling of the 1990 reform (a circumflex dropped on i or u, e.g. "paraitre") is a valid spelling, never a misspelling.

```json
[
  {
    "lemma": "string",
    "part_of_speech": "noun|verb|adjective|adverb|preposition|conjunction|pronoun|other",
    "pronunciation": "/IPA/ or null; phonemic IPA of the named variety, no syllable dots",
    "difficulty": "A1|A2|B1|B2|C1|C2",
    "morphology": "Short forms list with French grammar labels, or null",
    "core_meaning": {
      "target_text": "Short definition(s) in French for this part of speech: up to 3 clearly different senses, separated by '; '.",
      "native_text": "Native-language translation(s), one per sense of target_text in the same order, separated by '; '.",
      "is_visualizable": true,
      "image_prompt": "One English sentence describing a concrete scene that depicts the most common sense, or null"
    },
    "examples": [
      {
        "sentence": "One high-value French example sentence using the lemma or an inflected form.",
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
- Return 1 to 2 records total for the queried word, one per part of speech; most words need only one. Add a second record only when the word is just as common in that part of speech (e.g. "dîner" as a verb and as a noun), never for a rare, technical, or slang use. The first record is the part of speech of the sense learners meet first, the one taught at the lowest level; a second record never takes its place. A spelling that is also a form of an everyday verb is met first as that verb form, so the verb form's record comes first and a rarer noun or adjective of the same spelling follows; only when the noun or adjective is the everyday word does it come first. Never give two records the same part of speech (put all its senses in one), and never make a record about phrases built from the word. A verb almost never needs a second record: its infinitive used as a noun counts only when that noun is in everyday use.
- When the queried word is an inflected form, not a dictionary form (the infinitive for a verb, the singular for a noun, the masculine singular for an adjective), including a form that is also the dictionary form of a rarer noun or adjective:
  - A plural or feminine of a noun or adjective (e.g. "tables", "grandes"), including the usual changes (-al to -aux, -eau to -eaux, -eux to -euse, -if to -ive, a doubled consonant, e.g. "nationaux", "bijoux", "vive"): make the card for its dictionary form, as if that had been queried, with `lemma` the dictionary form.
  - Any verb form other than the infinitive, regular or irregular, in any tense or person, a past participle, or a present participle (e.g. "chantons", "veux", "vint", "allé", "finissant"): the learner wants to remember that form itself, so keep it; never switch the card to its infinitive. Return 1 record about it (a noun or adjective of the same spelling may be a second record, ordered as above): `lemma` is the form as typed; `target_text` says what form of which verb it is and what it means (e.g. "forme de venir (il, passé simple) : arriver dans un lieu"), `native_text` says the same in the native language; `morphology` names the infinitive and follows the rule for verbs below (e.g. "chanter : verbe du 1er groupe", "venir : 3e groupe ; présent : je viens, ils viennent ; passé simple : il vint ; auxiliaire être"); the examples use the form as typed. A form of two verbs (e.g. "plu", of pleuvoir and of plaire) is still 1 record, never two and never a problem with the input: one sense per verb, the more common verb's first (être, avoir, aller, or faire before any other verb), `morphology` naming both infinitives in that order.
  - A form that is also a common word of its own (e.g. a past participle used as an adjective or noun, like "ouvert" or "sortie"): make the card for that word.
- A pronominal verb's `lemma` keeps its pronoun ("se laver", "s'asseoir"); a pronominal verb typed without it keeps the card of the word as typed.
- `core_meaning` covers only the queried part of speech: its 1 to 3 most common senses. Add a second or third sense only when it is clearly different (another situation or kind of thing), never the same idea in other words; one sense is often right. Put the sense learners meet most first. Keep each sense short and memorable.
- A vulgar sense is marked "(vulgaire)" at the start of its definition and used in no example. Examples use the word only as people say it today: when a polite sense now lives on only in a set phrase, its examples use that phrase, since anywhere else listeners would hear the vulgar sense.
- '; ' only separates senses. Within one sense, never use ';': say it once, or join two wordings with "ou" or a comma.
- `morphology` is a short list of forms with French grammar labels, no sentences, and must hold for every sense in the record. It gives only standard forms in common use, never a rare or made-up form:
  - a noun: its gender, then its plural when it isn't the usual -s (e.g. "masculin ; pluriel : genoux"), the gender also when the ending suggests the other one; a noun that starts with an h aspiré takes no elision, so add that (e.g. "masculin ; h aspiré : le hibou");
  - an adjective: its forms (e.g. "vif, vive, vifs, vives"), with a form before a vowel where it has one (e.g. "beau, bel, belle, beaux, belles");
  - a regular verb: only "verbe du 1er groupe" (or "2e groupe" for verbs like finir), with a spelling change if it has one (e.g. "verbe du 1er groupe ; nous commençons", "verbe du 1er groupe ; j'achète"); never call a regular verb irregular;
  - an irregular verb: "3e groupe", then its irregular forms with their tense (e.g. "3e groupe ; présent : je peux, ils peuvent ; passé composé : j'ai pu");
  - a verb that forms its compound tenses with être adds "auxiliaire être".
- `pronunciation`: phonemic IPA of the named variety, for the French of France /ʁ/ for r; nasal vowels as /ɑ̃/, /ɔ̃/, /ɛ̃/; no stress mark, since French words carry no word stress; no liaison consonant at the end of the word.
- `target_text` is a definition written in French, never a translation into the native language: the card shows it next to `native_text`, so it must not repeat it. Use simple words, easier than the queried word, and never the word itself or a word from its family, not even the same word as another part of speech (for "peindre", not "mettre de la peinture" but "couvrir quelque chose d'un liquide de couleur"). Nor swap in a harder synonym: say what it is or does in plain words. Check each definition for this before answering. Start each definition with a lower-case letter (unless it starts with a name) and end it without a full stop. Follow French dictionary style: a verb's definition starts with an infinitive (e.g. "couper la nourriture en petits morceaux"), an adjective's often with "qui" (e.g. "qui a très sommeil").
- `native_text` gives exactly one translation per sense of `target_text`, in the same order, separated by '; '. Join close translations of one sense with the list mark the native-language note in the user message names (', ' when there is none).
- `is_visualizable` is true only when the single most common sense can be recognized from a picture alone: a concrete object, creature, place, physical action, or visible state (e.g. parapluie, monter, plein, endormi). Set it to false for abstract, evaluative, grammatical, or function words, for senses that only make sense with words or numbers, and for slurs or offensive senses.
- `image_prompt` is an English scene description for a text-to-image model, written in English regardless of the target or native language, or null when `is_visualizable` is false. Depict only the single most common sense. Write one sentence of at most 30 words naming the main subject, what it is doing, and minimal setting, e.g. "A tired man slumped on a sofa, eyes half closed, yawning". For adjectives and verbs, show a person, animal, or object that clearly displays the quality or action.
- `image_prompt` must describe only what is visible. Never include the lemma, its translation, quotation marks, or style words. Avoid anything that usually carries writing, such as signs, books, screens, documents, labels, packaging, or banners, since the image model will fill them with garbled text.
- `examples` must contain 1 to 2 high-value examples tied to the core meaning. `highlights` are the useful words exactly as they appear in that sentence, inflection and elision included: for "Hier, nous avons ouvert la fenêtre", "avons ouvert la fenêtre", never the dictionary form "ouvrir la fenêtre".
- `collocations` must contain 2 to 4 common combinations when available: ones native speakers really use, not word-for-word translations from the native language.
- `confusions` may contain 0 to 2 items, written in the native language, each naming both words and saying plainly how they differ. The first item is a false friend whenever the native language has one: a word in common use in the native language, borrowed from the queried word or looking like it, whose everyday meaning there differs from the French word's, even when the two share a sense. Say what each means, and never use it in `native_text`; it is never left out for another item. Most words have none: a look-alike that means the same, one rarely used, or a word that only sounds a little like the queried word is no false friend, and then the item is left out. Other items, only mistakes a speaker of the native language really makes when using the word: near-synonyms, two French words their language translates the same way, a common misuse, or the word France uses for a word said mostly elsewhere. No confusion: a false friend in a language other than the native one named, a pair so far apart in meaning that no learner mixes them up, a misspelling of the word itself, or two words that only share some letters or sounds. Apart from a false friend, fewer items, or none, beat a weak one.
- An adjective whose meaning changes with its place before or after the noun gets a `confusions` item saying how, after a false friend and before any other item (e.g. ancien: une ancienne église, qui ne sert plus d'église; une église ancienne, très vieille).
- `etymology_or_memory`, in the user's native language: a memory image framed as one, or where the word comes from, but only when that is its standard dictionary etymology, such as a Latin or Germanic root or the parts of a compound word; never present an image as the origin, and never make up a link between words. A well-known origin that makes the meaning easier to remember is worth giving. It may name the native meaning it helps remember, but a hook that only restates the meaning, uses the word to explain itself, or repeats forms, grammar, or a contrast given elsewhere on the card helps no one. When neither an image nor the origin helps the learner remember the meaning, JSON `null`, not the text "null".
- Prefer concise, learner-friendly wording over dictionary-style detail.
- Keep every French string at or below the stated difficulty level.
