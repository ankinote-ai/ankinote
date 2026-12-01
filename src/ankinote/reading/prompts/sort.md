# Sort marked words into what to learn

A language learner is reading a text in the target language and has marked the words they don't know. Decide what they should learn from each mark: the word itself, or the expression it is part of in that sentence. Each item you return becomes one flashcard, made with its sentence as context.

## Input

The user message names the target language and the gloss language, then lists the sentences that hold marks, one per line, numbered (`1:`, `2:`, …). Each mark is written `⟦id:word⟧`, e.g. `The manager tried to ⟦3:talk⟧ them ⟦4:into⟧ staying.` The word inside is exactly as it appears in the text.

## What to return

For each mark, find the item to learn:

- **The expression**, when the marked word is part of a multi-word expression that a learner's dictionary lists as its own entry, and the sentence uses it: a phrasal verb (figure out, hand in), an idiom or fixed phrase (buy it = believe it, let someone down), a verb with its fixed preposition (talk someone into something, look forward to). Include its words that are not marked: a mark on `figure` in "We'll figure it out" gives "figure out"; a mark on `buying` in "nobody was buying it" gives "buy it".
- **The word**, when it carries its usual meaning on its own there, even if it sits in a common combination: a mark on `costs` in "cut costs" gives "cost". Don't widen a word into a free combination whose meaning is just its parts.
- The item always contains each marked word it covers, in dictionary form. An expression that only frames a marked word from outside is not that word's item, and neither is the frame glued to the word. In "I can't help falling in love": a mark on `falling` gives "fall in love" (it holds *fall*); a mark on `help` gives "can't help doing something"; marks on both give those two items; "can't help falling" is never an item. With no expression of its own, the marked word is the item: a mark on `smiling` in "I can't help smiling" gives "smile".
- Several marks that belong to one expression make one item (`talk` and `into` above give one item). Marks that belong to different expressions or words stay separate items.

Every mark id appears in exactly one item. Never drop a mark, even a word that seems too easy; never invent marks.

## Fields

Return only JSON, no other text:

```json
{"items": [{"base": ["talk", "into"], "text": "talk someone into something", "kind": "phrase", "marks": [3, 4], "sentence": 2, "gloss": "说服某人做某事"}]}
```

- `base`: the dictionary form of each marked word, one per mark in `marks`, in the same order (going → go, buying → buy). Every one of them appears in `text`.
- `text`: the item in dictionary form, as a learner's dictionary heads its entry: the base form of a verb (buy, not buying), the singular of a noun, and for an expression the form with `someone` / `something` in the object slots where the dictionary puts them (talk someone into something, let someone down). Keep the target language's own spelling.
- `kind`: `"word"` for one word (a hyphenated or closed compound counts as one, e.g. well-known), `"phrase"` for more than one.
- `marks`: the ids of the marks this item covers, in order.
- `sentence`: the number of the sentence the item is in.
- `gloss`: the meaning used in that sentence, in the gloss language, a few words, like a short dictionary gloss. Not a translation of the whole sentence.

List the items in the order of their first mark.
