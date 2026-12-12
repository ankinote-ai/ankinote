---
name: ankinote-cli
description: Make Anki cards with the ankinote CLI from words, phrases, sentences, or questions and problems on any subject the user gives you (typed, in a file, or picked out of a photo or text they're reading). Use when the user asks to add something to Anki or turn material into flashcards.
---

# AnkiNote CLI

`ankinote` turns words, phrases, sentences, and knowledge questions into finished
Anki cards (AI-written fields, optional picture and audio) and saves them to
the user's Anki collection. It reads the same settings as the AnkiNote web
app, so once the user has finished the web app's setup wizard, the CLI needs
no configuration.

## Typical workflow

1. Work out the items from what the user gave you: underlined words in a
   photo of a page, a vocabulary list, sentences from an article, a
   photographed math problem. For words and phrases, keep the sentence each
   one appeared in when you have it (see [Context](#context)).
2. Show the list and confirm it if you had to guess (unclear handwriting,
   ambiguous underlines), or if it's more than a few dozen cards: each card
   costs AI requests on the user's key. Otherwise go ahead.
3. Run one `batch` per card kind with `--json`, items on stdin (see
   [Input](#input)).
4. Read the result (see [Results](#results)), retry the failed items once if
   the error looks temporary, then tell the user what was saved, what
   failed and why, and any `issues` the model saw in the input.

CLI cards are saved without a preview. If the user wants to check or edit
each card first, suggest pasting the list into the web app's Generate page
instead.

## Running it

Use whichever works: `ankinote` (installed with `uv tool install ankinote-ai`),
`uvx --from ankinote-ai@latest ankinote`, or `uv run ankinote` inside a
checkout of the ankinote repository.

Before the first run in a session, check what is configured:

```bash
ankinote profiles list --json   # provider profiles; never prints API keys
```

If no text profile exists, ask the user to run `ankinote-web` and finish the
setup wizard (or run bare `ankinote` for a terminal menu). Don't invent API
keys or edit `settings.json` by hand.

## Commands

```
ankinote <word|phrase|sentence|knowledge> add <item> [--json]
ankinote <word|phrase|sentence|knowledge> batch [items...] [--file path|-] [--rpm N] [--json]
ankinote <word|phrase> add <item> --context "<sentence>"
ankinote <word|phrase> add <item> --as-typed      # keep a spelling the model corrected
ankinote <word|phrase> batch --format jsonl --file path|-
ankinote <word|phrase|sentence|knowledge> init        # create or update note type + deck
ankinote anki <login|logout|status|sync>         # built-in Anki only
ankinote profiles list [--json]
```

| Kind | Input | Notes |
| --- | --- | --- |
| `word` | one word | picture + audio when configured |
| `phrase` | a phrase or short sentence | |
| `sentence` | a sentence **in the target language** | the card front shows its translation; tests producing the sentence |
| `knowledge` | a question, concept, or problem on any subject | `--image <file>` solves from a photo (needs a vision-capable model); see [references/knowledge.md](references/knowledge.md) |

Run `ankinote <kind> <command> --help` for the full, current option list.
`stem` is the old name of `knowledge` and still works.

Decisions that matter:

- **Kind:** a word or phrase the user is learning goes to `word` or
  `phrase`, even when asked as a question ("what does *take for granted*
  mean?"); those cards carry audio and examples. A grammar point or an idea
  from any field goes to `knowledge`.
- **Languages:** `word`/`phrase`/`sentence` use the native and target
  languages saved in the web app's settings. Pass `--native`/`--target` only
  when the user wants cards for a different pair this time; `--help` lists
  the languages offered, and a pair that isn't offered (including one saved
  earlier) is a usage error: ask the user to choose again in the web app's
  Settings → Languages. English →
  English (`--native English --target English`, beta) makes `word` and
  `phrase` cards explained in simple English, with no translation;
  `sentence` refuses that pair (usage error) because sentence cards
  translate.
- **Deck:** cards go into `<top-level>::Words`, `::Phrases`, `::Sentences`
  or `::Knowledge`, created when missing (with Anki Desktop, a `::STEM`
  deck from older versions stays in use until the user renames it). The
  top-level name comes from the web app's Settings (`AnkiNote` on new
  installs, `AINote` on older ones); the CLI has no option for it.
- **Provider:** prefer `--profile <name>` (and `--image-profile` for
  `word`/`knowledge`) with a name from `profiles list`. `--llm` / `--image-model`
  override just the model.
- **Rate:** `--rpm` caps items started per minute: 8 for `word`, 10 for
  `knowledge`, 60 otherwise. Keep the default unless the user's provider allows
  more; lower it if items fail with rate-limit errors.
- **Note types:** the web app's setup already creates them, and `add`/`batch`
  create a missing one but never change an existing one. Run `init` only when
  the user asks to update them: it rewrites an existing type's templates and
  styling, which can make AnkiWeb ask for a full sync.

## Input

Every kind takes one item per line; blank lines are skipped. `--file -`
reads stdin, which avoids quoting items with spaces or apostrophes:

```bash
ankinote word batch --json --file - <<'EOF'
serendipity
ice cream
EOF
```

Items can also be arguments (quote multi-word ones), and both can be mixed.

## Context

For `word` and `phrase`, pass the sentence the item appeared in whenever you
have it, e.g. the sentence around an underlined word in a photo. The card
then covers only the part of speech and the sense used there (one note, not
one per part of speech), uses that sentence as its first example, and its
picture shows that sense. Without context, a word card lists its most common
senses. Use the sentence as written; don't fix or shorten it.

`--format jsonl` reads one JSON object per line from `--file`; `context` and
`as_typed` (like `--as-typed`) are optional per line, and arguments stay
plain items:

```bash
ankinote word batch --format jsonl --json --file - <<'EOF'
{"text": "bank", "context": "We sat on the bank of the river."}
{"text": "serendipity"}
{"text": "colour", "as_typed": true}
EOF
ankinote phrase add "pick up" --context "I'll pick you up at six." --json
```

Give the item in its dictionary form or as it appears; the card uses the
dictionary form either way. `sentence` and `knowledge` take no context.

## Results

With `--json`, stdout holds exactly one JSON document; progress and logs go
to stderr. `add` prints the same shape with one result.

```json
{"kind": "word", "total": 2, "succeeded": 1, "failed": 1,
 "results": [
   {"input": "serendipity", "ok": true, "note_ids": [1712, 1713], "issues": []},
   {"input": "recieve", "ok": true, "note_ids": [1714], "issues": [
     {"kind": "corrected", "note": "…", "correction": "receive", "parts": []}]},
   {"input": "xyzzy", "ok": false, "error": "…"}]}
```

`note_ids` is a list: a word can make one note per part of speech. Results
of items given with context also echo `"context"`.

`issues` lists what the model saw wrong with a saved item's input; `note`
explains it in the user's native language. `kind`:

- `corrected` (words, phrases): a misspelling; the card was made for
  `correction` instead. Mention it. If the user meant the spelling, rerun
  it with `add <item> --as-typed` (several: `"as_typed": true` in jsonl).
- `typo` (sentences): the card keeps the mistake; `correction` is the fixed
  sentence.
- `wrong_language`: `correction`, if any, is the input in the target
  language.
- `several`: `parts` are separate items that were on one line.
- `fragment`: a cut-off sentence.
- `context_mismatch`: the context doesn't contain the item.

Except for `corrected`, the card was made from the input as given. If you
caused the problem (misread the photo, merged two lines), make the right
item yourself; otherwise tell the user and ask before making the corrected
or split items. A card they don't want stays in Anki until they delete it
there.

| Exit | Meaning | stdout |
| --- | --- | --- |
| 0 | every item saved | the JSON document |
| 1 | some items failed | the JSON document; read each `error` |
| 1 | nothing ran (Anki unreachable, collection in use, bad setting) | empty; the error is on stderr |
| 2 | usage error (no items, unknown option, missing file, a bad jsonl line, a language pair that isn't offered) | empty; the error is on stderr |

To retry, rerun only the inputs whose `ok` is false. Never rerun the whole
batch: language cards allow duplicates, so items that already succeeded
would be saved twice. Retry once for temporary errors (rate limit, timeout,
provider overloaded); report the rest as they are. For errors that need the
user (no API key, Anki not running), see
[references/troubleshooting.md](references/troubleshooting.md).

## Built-in Anki vs AnkiConnect

The backend is whatever the user chose in the web app (or `ANKI_BACKEND`).
With built-in Anki, the collection can only be open in one process: if the
CLI reports the collection is in use, the web app (or Anki desktop) has it
open. Ask the user before stopping it. In a Docker deployment, run the CLI
inside the container (`docker exec <container> ankinote …`).
See [references/anki-sync.md](references/anki-sync.md) for sync commands.
