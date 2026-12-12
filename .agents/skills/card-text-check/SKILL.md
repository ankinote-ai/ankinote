---
name: card-text-check
description: Check card text from a real model on a fixed set of test items, comparing old and new prompts. Use when changing or tuning a card prompt under src/ankinote/collections/*/prompts/.
---

# Card text check

Unit tests only prove a prompt parses; whether the cards are any good shows
only in real output. Judge a prompt change by the card text it produces, not
by reading the prompt.

## Item set

Each card kind and language pair being checked (a target language with one
native language, or a monolingual target) has a JSON file in
[`assets/`](assets/) (`{"items": [{"kind", "text", "context"?, "verb"?,
"expect_lemma"?, "false_friend"?, "sentinel"?, "group"}]}`; `verb: true`
marks a phrase used as a verb, whose definitions should start with "to";
`expect_lemma` is the lemma (for a phrase, the phrase) the first card
should have; `false_friend` is a
look-alike the confusions should explain and the translation must not use;
`sentinel: true` marks the set's 5 typical items, see Sentinels).

A set has 30 items, as different from each other as possible: spread over
difficulty (A1 to C1) and parts of speech (nouns, verbs, adjectives, adverbs,
function words), each testing something the others don't. Within the 30:

- `test`: items that exercise the known problems (the requester's words, the
  hard cases), plus one or two with a `context` sentence.
- `holdout`: about 8 items never quoted in any prompt. A change that helps
  `test` but not `holdout` is tuned to the test set.

Never put a test item, or an answer the model gave for one, into a prompt as
an example.

## Run

Text only: pictures, audio and Anki stay off.

1. Copy the prompt files you will change into a scratch baseline directory,
   as `<kind>/<file under prompts/>`, before editing them.
2. Edit the prompts.
3. Run [`scripts/compare_prompts.py`](scripts/compare_prompts.py) in the
   rounds below, on the main test provider only: the text profile the user
   named for tuning, saved on the web Settings page (`--profile <name>`);
   ask the user if none was named.
4. Read the cards in `--out`, not just the metrics: they are rough screens
   (word-family leaks, style, verb "to", sense count, mixed IPA, highlights
   missing from their sentence, field
   language, false friends, expected lemma, for Spanish /θ/, gender and
   regional notes, for French /r/ for /ʁ/, stress marks, syllable dots,
   gender and regional notes, for German /ʁ/, a stress mark on words of
   two syllables or more, syllable dots, article and plural, capitalized
   nouns and regional notes, for Japanese the readings: kanji without one, readings
   not in kana, brackets around words without a reading (the card drops
   them), and words SudachiPy reads differently, a list to read, not
   errors (run with `uv run --with sudachipy --with sudachidict_core`),
   for Korean hanja or annotations in Korean strings, the pronunciation's
   shape, and field language by the share of Hangul (the Latin-script
   phrase screens don't apply), for Chinese pinyin, annotations or
   Traditional characters in Chinese strings, Chinese fields in another
   language, the pinyin's shape (a phrase's from the start of
   `usage_pattern`) and readings pypinyin gives differently, a list to read
   (run with `uv run --with pypinyin`; it misses neutral tones and
   polyphones), and for English words above B1 by the CEFR-J and Octanove
   lists) and miss wrong meanings, invented etymologies, odd hints and bad
   examples. The CEFR lists download on first use to
   `~/.cache/ankinote-card-text-check/`; never commit them (CEFR-J grants use
   with citation, not redistribution). Words in neither list are printed as
   `unlisted` for a look by eye.
5. Any `errors` count is a regression to fix first: run the failing item
   alone several times against both prompts, and look at the raw answer
   (kept in the output as `raw` for a failed item). Instructions inside the
   JSON schema of a prompt have broken the model's JSON before.
6. Only once the main provider is nearly done (see Done), run every item
   once on each of `gemini/gemini-3.8-flash`, `openai/gpt-6-luna` and
   `anthropic/claude-haiku-5-5` (`--model`, keys from `.env` via
   `uv run --env-file .env …`) and compare them with the main provider's
   final cards. Never tune on these providers before the main one is done.

### Rounds

Kept small to save tokens (since 2026-11-30; change it if problems slip
through). For a subset, write an items file of the same format to scratch.

1. First round, prompts unchanged, no `--baseline`: every item twice
   (`--runs 2`). Report what you found and fix nothing yet; the user decides.
   These cards are the baseline for the later rounds.
2. Fix rounds: only the items that failed or had content problems in the
   previous round, 3 runs each (one run can't tell a fix from luck), plus 3–4
   items that were fine, some of them `holdout`, once each to catch a fix
   that breaks other cards. Compare with the first round's saved cards
   instead of re-running the old prompts; re-run a sentinel that looks off.
3. Once the problems are fixed or accepted with a reason and there are no
   `errors`: every item three times, compared with the first round. Then
   the other providers (Run, step 6). For 30 items that is 60 cards in the
   first round, 90 in the last, and 90 on the other providers.

### Sentinels

One target-language prompt serves every native language, and a check runs
only one pair. Whenever a change touches what other pairs share (a shared
prompt such as `word/prompts/english.md`, or a generator), also run the
sentinels of every other checked set once (`--sentinels --runs 1`, about 5
cards each) and compare them with that set's last saved cards. Say which
sets you will run before running them. A note in `NATIVE_NOTES`
(word cards) or `SENTENCE_NOTES` (sentence cards, `consts.py`, target →
native → note) reaches only its own pair: a change there needs no
sentinels. Native-language
details (false-friend sources, list marks, word-order and grammar
differences) go in those notes, never in a shared prompt. A new card kind or
target language starts from this structure (one prompt per target language,
one user-message line per language pair; for a whole new target, the
`add-target-language` skill) and the lessons recorded in
`docs/roadmap.md`, before its first round.

Phrase cards have no false-friend rule (user, 2026-12-01), so the
`false_friend` screen on the phrase sets only shows how often one comes up.

The script covers word, phrase and sentence cards (sentence items:
`kind: "sentence"`, `expect_issue` for the one input problem kind the
card should report) and STEM cards (`kind: "stem"`, `card_type`, `lang`
`zh` or `en` for the language the card must be in; no `--pair`; 10 items
per card type, `stem-<type>.json`; `--stem-thinking high` overrides the
thinking level the app sends; `card_type: "auto"` with `expect_type`,
alternatives joined by `|`, runs the app's classifier first, as in
`stem-auto.json`; `stem-general.json` holds 30 Auto items outside STEM
courses: grammar, law, history, everyday know-how, and words or phrases
to learn, with `target` the language being learned (default English) and
`expect_item` `word`, `phrase` or `either` for the word or phrase card
the row should offer, screened as `item_missed`/`item_extra`). The text
checks make no diagrams; `stem-diagram.json`
(`expect_image` yes/no/either, screened as `image_missed`/`image_extra`)
checks which cards ask for one, and
[`scripts/render_diagrams.py`](scripts/render_diagrams.py) draws the
descriptions of one output file with the saved image profile. Pictures cost
money: agree a total with the user first and pass it as `--budget`, with one
`--budget-file` for the whole check; look at every picture. STEM output
keeps each card's rendered fields as `html`;
[`scripts/stem_cards_page.py`](scripts/stem_cards_page.py) shows the cards
as Anki does. Read the facts, not only the screens.
Another card kind needs its own `check` in the script and its own item
set.

### Sorting marks (From text)

The reading sorter (one prompt per target,
`src/ankinote/reading/prompts/<target>.md`, and `settle` in `sorter.py`) has
its own script, [`scripts/check_sort.py`](scripts/check_sort.py): one call
per run sorts every sentence of an item set,
`assets/reading-sort-<target>-<native>.json` (`--pair native:target`; marks
with their accepted items as regexes; `holdout` sentences are never quoted
in the prompt), and grades the item each mark lands in, the word/phrase
kind and the gloss. Each run's raw answer is saved; read it when a mark
lands wrong, since `settle` can hide or cause the error. Run 3 runs on each
of the four tested providers after a change to a prompt (its target's set)
or to `settle` (every set); it is one call per run, so the main-provider-first
order above doesn't apply.

## Done

The main provider is nearly done when it has no `errors`, `holdout` is no
worse than baseline, and the remaining problems are listed with examples
from the cards. Report a before/after table per group, the remaining
problems, the other providers' results, and where the
output files are; the user decides whether to tune further.
