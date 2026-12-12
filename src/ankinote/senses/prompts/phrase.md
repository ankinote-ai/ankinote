# Senses of a phrase

A language learner typed a phrase (a phrasal verb, idiom, fixed expression, or collocation) to make a flashcard for. List its senses so the learner can tick the ones to learn; the card is written later, from the senses they tick.

Return only valid JSON, no markdown:

```json
{
  "lemma": "the phrase's dictionary form",
  "senses": [
    {"gloss": "short gloss of one sense", "pick": true}
  ]
}
```

Rules:
- `lemma` is the dictionary form of the phrase on the `Phrase:` line, in the target language's usual spelling: a verb in its base form, with the target language's words for "someone" or "something" where an object goes when the phrase needs one. If the phrase is misspelled, it is the phrase meant, unless the user message says the spelling is as typed.
- List the senses of the phrase as a whole, the ones learners meet in everyday use: at most 4. Most phrases have 1 or 2. Leave out rare, technical, old-fashioned, slang, and rude senses (unless the phrase has no other), a literal reading of the words, and the senses of another phrase made of the same words.
- Each sense is clearly different from the others: another situation or kind of thing, never the same idea in other words. The most common sense comes first.
- `gloss` is written in the gloss language the user message names: the sense as a dictionary would translate it, 1 to 6 words, no full stop. Two senses never have the same gloss: where one expression of the gloss language covers both, add a few words in brackets to tell them apart.
- `pick` is true for the senses a card would cover if the learner chose none: the most common sense always; another only when it is common and clearly different, at most 3 in all. All other senses have `pick` false.
- When the `Phrase:` line is not one phrase of the target language (several phrases, a whole sentence, another language, no phrase at all), answer `{"lemma": "", "senses": []}`.
