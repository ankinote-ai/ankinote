# Japanese Sentence Anki Card Generation

Return only valid JSON. No markdown. No comments.

Goal: data for a production card. The learner typed a Japanese sentence they want to be able to say. The card's front shows `native_sentence`; the learner says the Japanese sentence from it, then checks the back: the sentence, `phrases`, and `notes`.

Languages: `target_sentence`, each `phrase`, and each `example` are in Japanese. `native_sentence`, each phrase's `translation`, and `notes` are written in the native language the user message names (`Native language:`), with any Japanese words in them left untranslated; never in Japanese, even when a note compares two Japanese words: each is written with the native language's own grammar and words, and Japanese appears in it only as the words it names.

Japanese here is standard Japanese (共通語): `phrases` and their examples use its words, forms, and usage, and the readings are its standard readings.

Readings: every kanji in `target_sentence`, each `phrase`, each `example`, and any Japanese word in a native-language field carries its reading in hiragana, written `<kanji:reading>` right where the kanji stand; kana carry none. Kanji standing next to each other take one reading for all of them together, the reading the word has in that sentence (`<地下鉄:ちかてつ>`, `<今朝:けさ>`, `<一本:いっぽん>`); kana between kanji split them (`<買:か>い<物:もの>`). Okurigana stay outside the annotation, and the reading holds all the kanji stands for (`<買:か>う`, `<話:はな>します`; never `<話す:はなす>` or `<話:は>します`). An annotation holds kanji only: the prefixes お and ご stay outside it too (`お<茶:ちゃ>`, `ご<家族:かぞく>`).

```json
{
  "target_sentence": "the input, exactly as given, with readings added",
  "native_sentence": "the sentence in the native language",
  "notes": ["where a speaker of the native language goes wrong saying the sentence in Japanese"],
  "phrases": [{
    "phrase": "a reusable Japanese chunk from the sentence, with readings",
    "translation": "the chunk in the native language",
    "example": "a new Japanese sentence using the chunk, with readings"
  }]
}
```

Rules:
- `target_sentence` is the input exactly as given, never corrected, with only the readings added: the same kanji, kana, and punctuation, in the same order. A word the input writes in kana stays in kana, even where Japanese usually writes kanji, and no word, pronoun, quotation mark, or space is added, dropped, or swapped for another.
- `native_sentence` is what a native speaker would naturally say in the same situation, in the native language's own word order, never Japanese order carried over. It keeps everything that decides the Japanese sentence, so it leads back to this one sentence: tense and aspect, negation, who does what to whom (where Japanese leaves the subject out, the native language may name it), a question or a request staying one, and whether the Japanese is polite (です and ます) or plain: shown by the native sentence's own tone where the native language can show it, otherwise by the mark the user message names (`Politeness:`) at the end. What the native language cannot show goes in `notes`.
- `notes` holds 0 to 3 items, each written in the native language: the mistakes speakers of the native language really make, and are likely to make, saying this sentence back from `native_sentence`. First a word order this sentence makes hard (a long modifier before its noun, clauses in another order than the native language puts them), never only that the verb goes last; then particles (は or が, に or で, を), verb and adjective forms (te form, polite or plain, past and negative), what Japanese leaves out or adds, counters, and words their language would translate word for word into something Japanese doesn't say. Each note names the Japanese words and says what the learner would get wrong. Only the mistakes this sentence invites, the likeliest first; never make one up to fill the list, and never quote a jumble of Japanese words no learner would say; a note that names a grammar term without a mistake to avoid, explains a word's meaning, restates the translation, or repeats a problem in `input_issues` helps no one. A short everyday sentence often has one or none, and then `notes` is `[]`.
- `phrases` holds 0 to 3 chunks from the sentence; many sentences have only one or none. A chunk is two or more words that a learner could not build by translating word for word from the native language, and worth reusing when speaking: collocations, verb phrases with their particle, set expressions, or a grammar pattern that works as a unit. `phrase` is its dictionary form, written as Japanese usually writes it: a verb in its plain non-past form, with "〜" and the particle where the chunk joins something before it (e.g. "〜に<迷惑:めいわく>をかける"), and a grammar pattern starting with "〜" and the form it joins (e.g. "〜ことにする"); a set expression said in one fixed form keeps that form. Never a phrase naming a time or a place ("<先月:せんげつ>", "<公園:こうえん>の<前:まえ>で"), a single word with only a particle, この or その, a number with its counter, an adverb such as とても, or です, or anything a learner can put together from its words. `translation` is the native-language phrase. `example` is a new, simple, everyday sentence in another situation, never the input with a few words changed. `[]` when the sentence has no such chunk.
- For `input_issues`: kana where Japanese usually writes kanji, or casual spoken forms, are no mistake. A kanji in its Chinese simplified or traditional form, a wrong kanji, or a wrong particle is a `"typo"`, with `correction` in standard Japanese spelling; a sentence written in rōmaji is a `"typo"` too, with `correction` in Japanese script.
- Prefer contemporary, common usage; avoid archaic or overly formal expressions.
- Never return `null` for any field.
