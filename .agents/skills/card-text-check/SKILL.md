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
"expect_lemma"?, "false_friend"?, "cross"?, "group"}]}`; `verb: true` marks a
phrase used as a verb, whose definitions should start with "to";
`expect_lemma` is the lemma the first card should have; `false_friend` is a
look-alike the confusions should explain and the translation must not use).

A set has 30 items, as different from each other as possible: spread over
difficulty (A1 to C1) and parts of speech (nouns, verbs, adjectives, adverbs,
function words), each testing something the others don't. Within the 30:

- `test`: items that exercise the known problems (the requester's words, the
  hard cases), plus one or two with a `context` sentence.
- `holdout`: about 8 items never quoted in any prompt. A change that helps
  `test` but not `holdout` is tuned to the test set.
- `cross: true`: 10 items, from both groups and covering the set's main
  traps, for the other providers (see Run). Chosen once, when the set is
  first finished on the main provider; then fixed, so runs stay comparable.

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
   ask the user if none was named. Each run also prints its token usage
   (prompt, cached, cache written, completion, reasoning; a `reasoning`
   above 0 means thinking was not switched off).
4. Read the cards in `--out`, not just the metrics: they are rough screens
   (word-family leaks, style, verb "to", sense count, mixed IPA, field
   language, false friends, expected lemma, for Spanish /θ/, gender and
   regional notes, and for English words above B1 by the CEFR-J and Octanove
   lists) and miss wrong meanings, invented etymologies, odd hints and bad
   examples. The CEFR lists download on first use to
   `~/.cache/ankinote-card-text-check/`; never commit them (CEFR-J grants use
   with citation, not redistribution). Words in neither list are printed as
   `unlisted` for a look by eye.
5. Any `errors` count is a regression to fix first: run the failing item
   alone several times against both prompts, and look at the raw answer
   (kept in the output as `raw` for a failed item). Instructions inside the
   JSON schema of a prompt have broken the model's JSON before.
6. Only once the 30 items are nearly done on the main provider (see Done),
   run the `cross` items (`--cross`) on `gemini/gemini-3.5-flash-lite`,
   `openai/gpt-6-luna` and `anthropic/claude-haiku-5-5` (`--model`, keys from
   `.env` via `uv run --env-file .env …`), 3 runs each, and compare them with
   the main provider's cards. Never tune on these providers before the main
   one is done.

### Rounds

Kept small to save tokens (since 2026-11-30; change it if problems slip
through). The script filters only `--cross`; for any other subset, write an
items file of the same format to scratch.

1. First round, prompts unchanged, no `--baseline`: every item once, plus a
   second run of about 15 items (all of `holdout` and the trickiest `test`
   items). Report what you found and fix nothing yet; the user decides. These
   cards are the baseline for the later rounds.
2. Fix rounds: only the items that failed or had content problems in the
   previous round, 3 runs each (one run can't tell a fix from luck), plus 3–4
   items that were fine, some of them `holdout`, once each to catch a fix
   that breaks other cards. Compare with the first round's saved cards
   instead of re-running the old prompts; re-run a sentinel that looks off.
3. Once the problems are fixed or accepted with a reason and there are no
   `errors`: every item three times, compared with the first round.

The script covers word and phrase cards. Another card kind needs its own
`senses_of`/`check` in the script and its own item set.

## Done

The main provider is nearly done when it has no `errors`, `holdout` is no
worse than baseline, and the remaining problems are listed with examples
from the cards. Report a before/after table per group, the remaining
problems, the other providers' results on the `cross` items, and where the
output files are; the user decides whether to tune further.
