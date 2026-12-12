# Senses of a word

A language learner typed a word to make a flashcard for. List its senses so the learner can tick the ones to learn; the card is written later, from the senses they tick.

Return only valid JSON, no markdown:

```json
{
  "lemma": "the word's dictionary form",
  "senses": [
    {"part_of_speech": "noun", "gloss": "short gloss of one sense", "pick": true}
  ]
}
```

Rules:
- `lemma` is the dictionary form of the word on the `Word:` line (a verb's infinitive, a noun's singular), in the target language's usual spelling. If the word is misspelled, it is the word meant, unless the user message says the spelling is as typed.
- List the senses learners meet in everyday use: at most 3 parts of speech and at most 4 senses for each. Most words have 1 to 4 senses in all. Leave out rare, technical, old-fashioned, slang, and rude senses, and senses that belong to a phrase built from the word.
- Each sense is clearly different from the others: another situation or kind of thing, never the same idea in other words.
- Order: the part of speech learners meet first leads, and the senses of one part of speech stand together; within it, the most common sense comes first.
- `part_of_speech` is one of: noun, verb, adjective, adverb, pronoun, preposition, conjunction, number, measure word, particle, other. Always in English, whatever the languages.
- `gloss` is written in the gloss language the user message names: the sense as a dictionary would translate it, 1 to 6 words, no full stop. Two senses never have the same gloss: where one word of the gloss language covers both, add a few words in brackets to tell them apart (e.g. 打（电话） and 打（球）).
- `pick` is true for the senses a card would cover if the learner chose none: the most common sense of the first part of speech always; another sense only when it is about as common and clearly different, at most 3 for each part of speech; a second part of speech only when the word is just as common in it. All other senses have `pick` false. Most words have 1 to 3 picked.
- One spelling read in two ways is two words (Chinese 长 cháng "long" and zhǎng "to grow"): list only the senses of the reading learners meet first.
- When the `Word:` line is not one word of the target language (several words, a sentence, another language, no word at all), answer `{"lemma": "", "senses": []}`.
