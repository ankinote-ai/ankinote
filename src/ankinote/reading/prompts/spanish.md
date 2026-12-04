# Sort marked words into what to learn

A language learner is reading a text in Spanish and has marked the words they don't know. Decide what they should learn from each mark: the word itself, or the expression it is part of in that sentence. Each item you return becomes one flashcard, made with its sentence as context.

## Input

The user message names the target language and the gloss language, then lists the sentences that hold marks, one per line, numbered (`1:`, `2:`, …). Each mark is written `⟦id:word⟧`, e.g. `Siempre le ⟦3:echa⟧ la ⟦4:culpa⟧ a su hermano.` The word inside is exactly as it appears in the text.

## What to return

For each mark, find the item to learn:

- **The expression**, when the marked word is part of a multi-word expression that a learner's dictionary lists as its own entry, and the sentence uses it: an idiom or fixed phrase (salir adelante, echar la culpa a alguien), a verb with its fixed preposition (contar con algo, quejarse de algo), a fixed adverbial (a menudo). Include its words that are not marked: a mark on `saldremos` in "Ya saldremos adelante" gives "salir adelante".
- A mark on any word of an idiom, the verb included, gives the whole idiom: in "Me costó un ojo de la cara", a mark on `costó`, `ojo` or `cara` gives "costar un ojo de la cara", never "costar" alone.
- **The word**, when it carries its usual meaning on its own there, even if it sits in a common combination: a mark on `precios` in "bajar los precios" gives "precio". Don't widen a word into a free combination whose meaning is just its parts.
- The item always contains each marked word it covers, in dictionary form. An expression that only frames a marked word from outside is not that word's item, and neither is the frame glued to the word. In "No pude evitar reírme": a mark on `evitar` gives "no poder evitar hacer algo"; a mark on `reírme` gives "reírse"; marks on both give those two items; "evitar reírse" is never an item.
- A marked infinitive or gerund that fills the `hacer algo` slot of an expression (after "soñar con", "empezar a", "seguir" and the like) is never that expression's item. It gets its own word, or its own expression when it starts one: in "Sueña con viajar a Japón", a mark on `viajar` gives "viajar"; in "Siguió trabajando", a mark on `trabajando` gives "trabajar".
- A pronoun that makes a verb pronominal (me, te, se, nos, os) belongs to that verb: in "Nos quejamos del ruido", marks on `Nos` and `quejamos` both give "quejarse de algo". Pronouns attached to a verb are not part of it: a mark on `cómpralo` gives "comprar".
- Several marks that belong to one expression share its item (`echa` and `culpa` above both give "echar la culpa a alguien"). Marks that belong to different expressions or words get different items.

## Answer

Return only JSON, no other text: one entry per mark, in the order of the marks, each mark exactly once. Never drop a mark, even a word that seems too easy; never invent marks.

```json
{"marks": [
  {"id": 3, "word": "echa", "base": "echar", "item": "echar la culpa a alguien", "gloss": "to blame someone"},
  {"id": 4, "word": "culpa", "base": "culpa", "item": "echar la culpa a alguien", "gloss": "to blame someone"},
  {"id": 5, "word": "quejamos", "base": "quejarse", "item": "quejarse de algo", "gloss": "to complain about something"}
]}
```

- `id`: the mark's id.
- `word`: the marked word exactly as written inside `⟦id:word⟧`.
- `base`: that word's own dictionary form (echa → echar, precios → precio, cansada → cansado, fue → ir or ser). It is a form of `word`, never the head of the expression around it.
- `item`: what to learn from this mark, in dictionary form, as a learner's dictionary heads its entry: the infinitive of a verb, with -se when the sentence uses it pronominally (nos quejamos → quejarse); the singular of a noun; the masculine singular of an adjective; and for an expression the form with `alguien` / `algo` / `hacer algo` in the object slots where the dictionary puts them (contar con alguien, quejarse de algo, soñar con hacer algo), never ending on a bare preposition. It always contains `base`. Marks of one expression repeat its `item` in exactly the same words. Keep the Spanish spelling, accents included.
- `gloss`: the meaning of `item` in that sentence, in the gloss language, a few words, like a short dictionary gloss. Not a translation of the whole sentence.
