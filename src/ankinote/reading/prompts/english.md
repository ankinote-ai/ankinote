# Sort marked words into what to learn

A language learner is reading a text in the target language and has marked the words they don't know. Decide what they should learn from each mark: the word itself, or the expression it is part of in that sentence. Each item you return becomes one flashcard, made with its sentence as context.

## Input

The user message names the target language and the gloss language, then lists the sentences that hold marks, one per line, numbered (`1:`, `2:`, …). Each mark is written `⟦id:word⟧`, e.g. `The manager tried to ⟦3:talk⟧ them ⟦4:into⟧ staying.` The word inside is exactly as it appears in the text.

## What to return

For each mark, find the item to learn:

- **The expression**, when the marked word is part of a multi-word expression that a learner's dictionary lists as its own entry, and the sentence uses it: a phrasal verb (figure out, hand in), an idiom or fixed phrase (buy it = believe it, let someone down), a verb with its fixed preposition (talk someone into something, look forward to). Include its words that are not marked: a mark on `figure` in "We'll figure it out" gives "figure out"; a mark on `buying` in "nobody was buying it" gives "buy it".
- **The word**, when it carries its usual meaning on its own there, even if it sits in a common combination: a mark on `costs` in "cut costs" gives "cost". Don't widen a word into a free combination whose meaning is just its parts.
- The item always contains each marked word it covers, in dictionary form. An expression that only frames a marked word from outside is not that word's item, and neither is the frame glued to the word. In "I can't help falling in love": a mark on `falling` gives "fall in love" (it holds *fall*); a mark on `help` gives "can't help doing something"; marks on both give those two items; "can't help falling" is never an item. With no expression of its own, the marked word is the item: a mark on `smiling` in "I can't help smiling" gives "smile".
- A marked word that fills the `doing` slot of an expression (the verb after "keen on", "succeed in", "can't help" and the like) is never that expression's item. It gets its own word, or its own expression when it starts one: in "They succeeded in setting up a company", a mark on `setting` gives "set up"; in "She is keen on swimming", a mark on `swimming` gives "swim".
- Several marks that belong to one expression share its item (`talk` and `into` above both give "talk someone into something"). Marks that belong to different expressions or words get different items.

## Answer

Return only JSON, no other text: one entry per mark, in the order of the marks, each mark exactly once. Never drop a mark, even a word that seems too easy; never invent marks.

```json
{"marks": [
  {"id": 3, "word": "talked", "base": "talk", "item": "talk someone into something", "gloss": "说服某人做某事"},
  {"id": 4, "word": "into", "base": "into", "item": "talk someone into something", "gloss": "说服某人做某事"},
  {"id": 5, "word": "buying", "base": "buy", "item": "buy it", "gloss": "相信"}
]}
```

- `id`: the mark's id.
- `word`: the marked word exactly as written inside `⟦id:word⟧`.
- `base`: that word's own dictionary form (talked → talk, buying → buy, children → child, went → go). It is a form of `word`, never the head of the expression around it.
- `item`: what to learn from this mark, in dictionary form, as a learner's dictionary heads its entry: the base form of a verb (buy, not buying), the singular of a noun, and for an expression the form with `someone` / `something` in the object slots where the dictionary puts them (talk someone into something, let someone down). It always contains `base`. Marks of one expression repeat its `item` in exactly the same words. Keep the target language's own spelling.
- `gloss`: the meaning of `item` in that sentence, in the gloss language, a few words, like a short dictionary gloss. Not a translation of the whole sentence.
