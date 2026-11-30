---
name: card-text-check
description: Check card text from a real model on a fixed set of test items, comparing old and new prompts. Use when changing or tuning a card prompt under src/ankinote/collections/*/prompts/.
---

# Card text check

Unit tests only prove a prompt parses; whether the cards are any good shows
only in real output. Judge a prompt change by the card text it produces, not
by reading the prompt.

## Item set

Each card kind and language pair being checked has a JSON file in
[`assets/`](assets/) (`{"items": [{"kind", "text", "context"?, "verb"?,
"group"}]}`; `verb: true` marks a phrase used as a verb, whose definitions
should start with "to"):

- `test`: items that exercise the known problems (the requester's words, the
  hard cases), plus one or two with a `context` sentence.
- `holdout`: a few items never quoted in any prompt. A change that helps
  `test` but not `holdout` is tuned to the test set.

Never put a test item, or an answer the model gave for one, into a prompt as
an example.

## Run

Text only: pictures, audio and Anki stay off. The key comes from `.env`
(`uv run --env-file .env …`), or `--profile <name>` uses a text provider the
user saved on the web Settings page; ask the user if neither has one.

1. Copy the prompt files you will change into a scratch baseline directory,
   as `<kind>/<file under prompts/>`, before editing them.
2. Edit the prompts.
3. Run [`scripts/compare_prompts.py`](scripts/compare_prompts.py) with
   `--baseline`, at least 3 runs per variant (one run is noise), with the
   default text model the app recommends unless the user names another.
   Each variant also prints its token usage (prompt, cached, cache written,
   completion, reasoning).
4. Read the cards in `--out`, not just the metrics: they are rough screens
   (word-family leaks, style, verb "to", sense count, mixed IPA, and for
   English words above B1 by the CEFR-J and Octanove lists) and miss wrong
   meanings, invented etymologies, odd hints and bad examples. The CEFR lists
   download on first use to `~/.cache/ankinote-card-text-check/`; never
   commit them (CEFR-J grants use with citation, not redistribution). Words
   in neither list are printed as `unlisted` for a look by eye.
5. Any `errors` count is a regression to fix first: run the failing item
   alone several times against both prompts, and look at the raw answer
   (generation logs it at DEBUG). Instructions inside the JSON schema of a
   prompt have broken the model's JSON before.

The script covers word and phrase cards. Another card kind needs its own
`senses_of`/`check` in the script and its own item set.

## Done

Report a before/after table per group, the remaining problems with examples
from the cards, and where the output files are. Stop when `holdout` is no
worse than baseline and the remaining problems are listed; the user decides
whether to tune further.
