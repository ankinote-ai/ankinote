## Chosen senses

The user message ends with `Senses:`, the senses of the word the learner chose to learn, one per line: a part of speech and a short gloss (`- noun: …`), or only a gloss, for a sense described without one. The card covers exactly these senses. Where these rules differ from the rules above, these win:

- Return one record per part of speech, in the order they first appear in the list, and no other record. A sense given without a part of speech goes in the record of the part of speech it has in that sense, with the other senses of that part of speech; when no listed sense has that part of speech, it gets a record of its own, after the others. Never two records with the same part of speech.
- A gloss given without a part of speech that names no sense of this word (in a dictionary or in everyday use) is left out: never invent a meaning to fit it, never put another sense in its place, and never report it in `input_issues`. When nothing else is left, the card covers the word's most common sense.
- `part_of_speech` is the one given, written as the list above names it.
- `core_meaning` covers exactly the record's chosen senses, in the order given: one sense each in `target_text` and one in `native_text`, separated by '; ' as above. Never add a sense that isn't listed, and never leave one out, even a rare one (only a gloss left out above).
- A gloss only says which sense is meant: write `target_text` and `native_text` by the rules above rather than copying it.
- `examples`: the first example shows the first chosen sense; when the record has two senses or more, the second example shows the second.
- `is_visualizable` and `image_prompt` follow the record's first chosen sense; `collocations`, `confusions`, and `etymology_or_memory` are about the chosen senses only.
