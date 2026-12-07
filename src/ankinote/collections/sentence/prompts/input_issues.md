## Problems with the input

Also add an `input_issues` key: a list of clear problems with the input sentence itself, `[]` when there are none (the usual case). Reporting a problem never changes the card: `target_sentence` still mirrors the input exactly. The learner memorizes this sentence, so do report a mistake in it; they read the problems and decide. A word or spelling of another variety of the target language (e.g. British "lorry" when the target is American English) is never a problem of any kind: the notes name this variety's word instead.

Each problem is `{"kind": "...", "note": "...", "correction": "..." or null, "parts": [...]}`. `note` is one short sentence in the user's native language saying what looks wrong. Use only these kinds:

- `"typo"`: a word is most likely misspelled, or there is a clear grammar mistake a native speaker would not make. `correction` is the whole input with only those mistakes fixed, its meaning unchanged. Never for something native speakers do say, even when it is slang, informal, regional, or not what a textbook teaches: an unusual verb and preposition, a casual contraction, two clauses joined by a comma. The notes can explain such usage instead. When unsure whether natives say it, or when the note would call it casual, spoken, nonstandard, or less common rather than wrong, it is no mistake.
- `"several"`: the input is several separate sentences that would be better as separate cards. `parts` lists each sentence as it would stand alone. Not for a short exchange meant as one item (e.g. "How are you? — Fine, thanks."), for sentences that only make sense together, or for one sentence whose clauses are joined by a comma.
- `"fragment"`: the input stops before the sentence is complete (e.g. "I went there because"). Not for set phrases or natural short replies ("Me too.").
- `"wrong_language"`: the input is not in the target language. `correction` is a natural target-language sentence with the same meaning, or null.
