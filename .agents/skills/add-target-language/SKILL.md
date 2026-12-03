---
name: add-target-language
description: Add a Latin-script target language (German, French, …) to word, phrase and sentence cards and offer it to the native languages. Use when starting a new target language; tuning an existing language's prompts is card-text-check's job.
---

# Add a target language

Spanish (Latin America, 2026-12-03) is the worked example: commits
cd01151 (word), 0cd3cc2 (phrase) and 32d85eb (sentence, offering) show
every file it touched, and `docs/roadmap.md` → Next → Spanish has its
numbers. This covers Latin-script targets; Japanese, Korean and Chinese
also need reading annotations (`RUBY_ANNOTATION_LANGUAGES`).

## Agree with the user first

- The variety: one entry in `VARIETIES` (`consts.py`), e.g. German
  (Germany). Another variety is another target, never a parameter.
- The natives: every native already offered except the target itself;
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
   screens where Spanish has its own (`target is Language.SPANISH`:
   stopwords for field language, IPA, gender, regional and other-variety
   words).
5. Check it with the card-text-check skill: rounds on the main provider,
   then once on the other three.

Decide these up front from Spanish rather than rediscovering them:

- Word: which inflected forms keep their own card (Spanish: every verb
  form; plurals and feminines go to the dictionary form); noun gender in
  `morphology`; the definition style of the language's own dictionaries;
  highlights exactly as written in the sentence; a spelling that is also
  an everyday verb form gets the verb record first.
- Phrase: the dictionary form with the language's own placeholders
  (alguien, algo, + infinitivo); `usage_pattern` says what follows the
  phrase. Asking it to note a grammar label (pronominal verbs) made it
  apply the label where it didn't belong.
- Sentence: `native_sentence` keeps what decides the target sentence
  (aspect, formal or informal "you"); an object pronoun in the sentence
  is no part of a phrase's verb.
- Variety: another variety's word typed stays as typed, with this
  variety's word in a note, and is never an input issue. A region is
  named only for a rude word or another variety's word; allowing
  "differences you are sure of" filled cards with "no difference" notes.
- Notes for Japanese and Korean speakers: the false friend is the
  loanword as written in that language, never the English word, and most
  words have none. For yes/no answers say the native "yes" means it
  didn't happen where the target says no; "answers by the fact" alone
  left a card with the answers reversed.

## Offer the pair

Once all three kinds pass:

- Add the target to each native's tuple in `LANGUAGE_PAIRS`, and update
  `tests/test_consts.py` and `tests/web/test_settings_api.py`.
- Make sure speech has a voice for the variety's tag (`services/tts.py`
  maps tags Google lacks, as es-419 → es-US).
- Update the language sentence in all six READMEs and in
  `docs/cli-usage.md`, and the roadmap.
- From text stays off (`READING_TARGETS`) until its sorter is checked
  for that language; see the roadmap's From text for Spanish.

## Known noise

- DeepSeek (the main provider) writes an English speaker's confusions
  in the target language when they compare two target-language items,
  and adds regional notes; Gemini, OpenAI and Haiku don't. Run the other
  providers before tuning against it.
- The leak screen counts the language's placeholders (algo, alguien);
  read those cards instead.
