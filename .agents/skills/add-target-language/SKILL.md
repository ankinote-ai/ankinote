---
name: add-target-language
description: Add a target language (German, French, Korean, Chinese, …) to word, phrase and sentence cards and offer it to the native languages. Use when starting a new target language; tuning an existing language's prompts is card-text-check's job.
---

# Add a target language

Spanish (Latin America, 2026-12-03) is the worked example: commits
cd01151 (word), 0cd3cc2 (phrase) and 32d85eb (sentence, offering) show
every file it touched, and `docs/roadmap.md` → Next → Spanish has its
numbers. Japanese (2026-12-03, commits 06543fc, 8d3def5, 5da6df7) is the
example for a target written with reading annotations
(`RUBY_ANNOTATION_LANGUAGES`); see Readings below. Korean (2026-12-04) is
Japanese's structure without readings: plain Hangul, hanja only in the
memory hook, explained in the native language. French (France,
2026-12-04) and German (Germany, 2026-12-06) are the latest Latin-script
ones: English and Chinese speakers only, `docs/roadmap.md` → French and
German have their numbers. German adds a noun's article and plural, the
case a verb or preposition takes, separable verbs (the infinitive's card
for a typed-apart form) and sentence notes with word order first. Chinese
(Simplified, 2026-12-06, English and Korean speakers) is the example for
readings only on the learned item; see Pinyin below.

## Agree with the user first

- The variety: one entry in `VARIETIES` (`consts.py`), e.g. German
  (Germany). Another variety is another target, never a parameter.
- The natives: every native already offered except the target itself,
  unless the user narrows it (Japanese: English and Chinese speakers only);
  monolingual cards only if asked.
- Item-set sizes: Spanish used 30 for English and Chinese speakers, 15
  for Japanese and Korean.

## Build and check one card kind at a time: word, phrase, sentence

For each kind:

1. Write `collections/<kind>/prompts/<language>.md` from that kind's
   `english.md`: same structure, rule order and wording, changed only
   where the language differs, with the card prompt lessons in
   `docs/roadmap.md` (Shipped → 1.4.0) in mind. Map it in the generator's
   `_LANGUAGE_TO_FILENAME` (it replaces the old `latin_alphabet.md`).
2. Add the native-language notes in `consts.py`, per pair and never in
   the shared prompt: `NATIVE_NOTES[target][native]` for words,
   `SENTENCE_NOTES[target][native]` for sentences; phrase cards get the
   native's list mark (`LIST_MARKS`), and `PHRASE_NOTES[target][native]`
   only where a pair needs one. No examples in a note.
3. Write the item sets in `.agents/skills/card-text-check/assets/`
   (`<target>-<native>-native[-phrase|-sentence].json`): a core shared by
   every native, each native's traps, holdouts, 5 sentinels. No prompt
   example may be an item.
4. Before the first round, give `compare_prompts.py` the language's
   screens where Spanish, French and German have their own (`target is
   Language.SPANISH`/`FRENCH`/`GERMAN`: stopwords and accents for field language,
   IPA, gender, regional and other-variety words).
5. Check it with the card-text-check skill: rounds on the main provider,
   then once on the other three.

Decide these up front from Spanish rather than rediscovering them:

- Word: which inflected forms keep their own card (Spanish: every verb
  form; plurals and feminines go to the dictionary form); noun gender in
  `morphology`; the definition style of the language's own dictionaries;
  highlights exactly as written in the sentence; a spelling that is also
  an everyday verb form gets the verb record first. A form of two verbs
  (French suis) is one record, the more common verb first; DeepSeek still
  split it, so code keeps one record per lemma and part of speech. A word
  whose polite sense now sounds vulgar (French baiser) marks the vulgar
  sense and keeps the polite one's examples to set phrases.
- Phrase: the dictionary form with the language's own placeholders
  (alguien, algo, + infinitivo); `usage_pattern` says what follows the
  phrase. Asking it to note a grammar label (pronominal verbs) made it
  apply the label where it didn't belong.
- Sentence: `native_sentence` keeps what decides the target sentence
  (aspect, formal or informal "you"); an object pronoun in the sentence
  is no part of a phrase's verb.
- English speakers: their word notes needed "confusions and
  etymology_or_memory are English sentences, also when they compare two
  <target> words" (French: OpenAI 9 of 30 cards in French without it);
  put that line in their word, phrase and sentence notes from the start.
- Variety: another variety's word typed stays as typed, with this
  variety's word in a note, and is never an input issue. A region is
  named only for a rude word or another variety's word; allowing
  "differences you are sure of" filled cards with "no difference" notes.
- Notes for Japanese and Korean speakers: the false friend is the
  loanword as written in that language, never the English word, and most
  words have none. For yes/no answers say the native "yes" means it
  didn't happen where the target says no; "answers by the fact" alone
  left a card with the answers reversed.

## Readings (Japanese)

- The model writes them, one per run of kanji (`<朝刊:ちょうかん>`,
  `<食:た>べる`), okurigana and お/ご outside. One per kanji made models
  pick wrong readings and split words; readings made by code (SudachiPy,
  MeCab) were wrong where the model was right and add over 200 MB.
  SudachiPy stays a screen in the check script only.
- State the rule in the system prompt and again in a user-message
  `Readings:` line (the generators' Japanese branch); without the line
  whole cards came back bare. Never forbid changing the text to fit a
  reading: models then dropped the readings instead.
- Settle with the user which fields must carry readings (Japanese: the
  pronunciation and example sentences; definitions may go without).
- The card already copes with: highlights given without readings, stray
  brackets around plain words, a reading over kana, and a sentence card's
  text rewritten by the model (`annotated_as_typed`). Reuse these.
- A native that shares the script (Chinese) slips into the target in its
  notes: judge field language by kana and annotations, and add a
  `PHRASE_NOTES`/`SENTENCE_NOTES` line for that pair.
- Anything a sentence's translation must keep that the native marks
  differently (Japanese polite or plain) goes in a user-message line with
  the native's own marks (`JAPANESE_POLITENESS_MARKS`).

## Pinyin only on the learned item (Chinese)

- A word's reading goes in `pronunciation`; a phrase has no such field (a
  new note field forces a full sync), so its reading opens
  `usage_pattern` before " · ". Everything else is plain text, and the
  target stays out of `RUBY_ANNOTATION_LANGUAGES`.
- A character read two ways is two words: one card. Prompt wording didn't
  stop DeepSeek adding a record for the other reading, so the word
  generator drops records read unlike the first (`one_reading`).
- Rules against filler false friends for a native that shares the
  characters (Korean hanja) cut the real ones; rerun both prompts before
  calling a drop a regression, since 2 runs of 5 items are noisy.

## Offer the pair

Once all three kinds pass:

- Add the target to each native's tuple in `LANGUAGE_PAIRS`, and update
  `tests/test_consts.py` and `tests/web/test_settings_api.py`.
- Make sure speech has a voice for the variety's tag (`services/tts.py`
  maps tags Google lacks, as es-419 → es-US).
- Update the language sentence in all six READMEs and in
  `docs/cli-usage.md`, and the roadmap.
- From text stays off (`READING_TARGETS`) until its sorter is checked
  for that language: a `reading/prompts/<target>.md` on `spanish.md`'s
  structure with the target's own examples and object slots (never the
  item set's sentences), an entry in `sorter.PROMPTS`, an item set for
  `check_sort.py` (card-text-check skill). A pronoun learners tap inside a
  verb (Spanish "me" in "no me acuerdo") goes in `REFLEXIVE_PRONOUNS`.
- A tested model clearly worse for this target than another on the same
  key (Japanese: gemini-3.5-flash-lite) gets a line in
  `BETTER_TEXT_MODELS`; Settings then names the better one. Only with the
  user's agreement; the preset's default stays.

## Known noise

- DeepSeek (the main provider) writes an English speaker's confusions
  in the target language when they compare two target-language items,
  and adds regional notes; Gemini, OpenAI and Haiku don't. Run the other
  providers before tuning against it.
- The leak screen counts the language's placeholders (algo, alguien);
  read those cards instead.
