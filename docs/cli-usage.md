# AnkiNote CLI — Usage Guide

The CLI (`ankinote`) is a scriptable, batch-friendly way to generate
AI-powered Anki flashcards from the terminal. It shares its configuration —
provider profiles, the Anki backend choice, and the TTS key — with the Web
UI, stored in the same `settings.json`. If you don't need scripting or batch
runs, the Web UI is the easier way to get started — see the main
[README](../README.md).

## Configuration

Run bare `ankinote` (no subcommand) in an interactive terminal to open a
menu for managing text/image provider profiles, switching the Anki backend
(AnkiConnect vs. the in-process collection), and setting the Google TTS key.
Changes are saved immediately to `settings.json` and take effect for both
the CLI and the Web UI — there's no separate "CLI config" to keep in sync.
Running it non-interactively (e.g. piped, or in a script/CI job that forgot
a subcommand) prints a short hint and exits instead of blocking on input.

Once you have at least one profile configured, pass `--profile <name>`
(and, for `word`/`knowledge`, `--image-profile <name>`) to any generation command
to pick a specific provider by name instead of using the active one — see
[Common options](#common-options) below. This is the recommended way to
configure providers for scripted/agent use, since it's reproducible: point
at a profile name rather than relying on whatever env vars happen to be set.

Environment variables (`.env` or the shell) remain a supported fallback and
still take priority when set — useful for one-off overrides or CI where you
don't want a `settings.json` at all. The AI keys among them are for the CLI
only: the web app uses just the keys set up on its pages, and an
OpenAI-compatible endpoint saved without a key is never sent one from the
environment.

```env
# Uncomment whichever provider(s) you want litellm to fall back to
# DEEPSEEK_API_KEY=your_deepseek_key
# GEMINI_API_KEY=your_gemini_key
# OPENAI_API_KEY=sk-...
# ANTHROPIC_API_KEY=sk-ant-...
# FAL_AI_API_KEY=...           # for fal.ai image models

# Google Cloud TTS (for audio generation)
GOOGLE_TTS_KEY=your_tts_api_key

# AnkiConnect (defaults to http://localhost:8765)
ANKI_CONNECT_URL=http://localhost:8765
```

The `ANKI_BACKEND`, `ANKI_COLLECTION_PATH`, and `ANKIWEB_USERNAME`/`ANKIWEB_PASSWORD`
variables described in [Configuration & Environment Variables](configuration.md#environment-variables)
apply the same way to the CLI — the in-process backend and AnkiWeb sync
aren't web-UI-only features, and the same values can be set via the `ankinote`
menu instead of env vars.

## Commands

The CLI currently provides four collection entrypoints. Run `ankinote <type> --help` or
`ankinote <type> <command> --help` for the complete, current option list.

### Word, phrase, and sentence cards

`word`, `phrase`, and `sentence` all follow the same `init` / `add` / `batch`
shape — `init` creates or updates the note type and deck, `add` takes one
item, `batch` takes several (as arguments, `--file`, or both). A file holds
one item per line for every kind, so a phrase or sentence with spaces stays
one item; blank lines are skipped:

```bash
ankinote word init
ankinote word add serendipity
ankinote word batch serendipity ephemeral eloquent
ankinote word batch --file words.txt

ankinote phrase add "look after"
ankinote phrase batch --file phrases.txt

# sentence argument is in the target language; its native-language
# translation goes on the card front
ankinote sentence add "I overslept this morning."
ankinote sentence batch --file sentences.txt
```

`add` and `batch` create a missing note type and deck but never change an
existing note type. `init` (for every kind, knowledge included) also updates an
existing type to this version's fields, templates and styling, like the web
app's Note types page; adding a field can make AnkiWeb ask for a full sync.

### The sentence a word or phrase came from

`word` and `phrase` can take the sentence you met the item in. The card then
covers only the part of speech and the sense used there, rather than the
most common senses, and that sentence becomes its first example; a word's
picture shows that sense. `add` takes `--context`; `batch --format jsonl`
reads one JSON object per line from `--file`, with `context` optional:

```bash
ankinote word add bank --context "We sat on the bank of the river."
ankinote phrase add "pick up" --context "I'll pick you up at six."

ankinote word batch --format jsonl --file words.jsonl
# words.jsonl:
# {"text": "bank", "context": "We sat on the bank of the river."}
# {"text": "serendipity"}
```

Without context, nothing changes. `sentence` and `knowledge` don't take it.

### Knowledge cards

```bash
ankinote knowledge init
ankinote knowledge add "What is a derivative?"
ankinote knowledge add "State Newton's second law" --type formula
ankinote knowledge add "How do I invert a matrix?" --type procedure
ankinote knowledge add "Solve the problem in this photo" --type example --image problem.png
ankinote knowledge batch --file topics.txt
ankinote knowledge batch --file problems.txt --type example
```

Knowledge cards were called STEM cards before; `ankinote stem …` still works.
A word or phrase of the language you're learning belongs on a `word` or
`phrase` card instead.

Knowledge cards use four independent note types, which keep their old names:
`AINote STEM Concept`, `AINote STEM Formula`, `AINote STEM Procedure`, and
`AINote STEM Example`, all in the `<root>::Knowledge` deck (a `<root>::STEM`
deck from older versions is renamed with Built-in Anki; with Anki Desktop it
stays in use until you rename it there). Each has its own fields and templates, with `front` first
for duplicate detection and default sorting. Formula variables, solution steps,
and images are stored in dedicated fields; tags use Anki's native tag store.
The top-level deck `<root>` is set in the web app's Settings → Anki
(`AnkiNote` for new installs, `AINote` for installs from before the setting);
the CLI reads the same setting.

`--type auto` (the default) first classifies the request, then generates with the
selected type's schema and prompt. Choosing a type skips that extra AI request.
`knowledge init` initializes all four types; `knowledge init --type concept` initializes
only Concept. The web app supports the same type selection and previews every type
for editing before saving, including variables, steps, tags, and diagram prompts.

The old `AINote STEM` type is no longer managed. Existing test notes are left
untouched; this change does not migrate or delete them. Initialize the new types
using `ankinote knowledge init` or the web app's Note types page.

### Common options

Language-learning commands accept `--native`, `--target`, and `--llm`.
`--native` and `--target` default to the languages saved in settings (the
web app's Languages step); without a settings file they default to
`Chinese(Simplified)` and `English`. Only checked pairs are offered: for now
English, explained in `Chinese(Simplified)`, `Chinese(Traditional)`,
`Japanese`, `Korean`, `Spanish` or `English` itself; `Spanish`, explained
in `English`, `Chinese(Simplified)`, `Chinese(Traditional)`, `Japanese` or
`Korean`; `French`, `German`, `Japanese` or `Korean`, explained in
`English`, `Chinese(Simplified)` or `Chinese(Traditional)`; and
`Chinese(Simplified)`, explained in `English` or `Korean` (`--help` lists the
choices). A pair saved before German and French were taken out is a usage
error until another is chosen (German and French are back as targets).
Batch commands also accept `--file` and `--rpm`. Knowledge commands accept
`--llm`, and can additionally configure diagram generation with
`--image-model` and `--image-size`.

All four collections accept `--profile <name>` to pick a named text provider
profile from `settings.json` (default: the active one); `word` and `knowledge`
additionally accept `--image-profile <name>` for the image provider. An
unknown name exits with an error listing the profiles that are actually
configured:

```bash
ankinote word add serendipity --profile bogus
# Error: Unknown provider profile 'bogus'. Available profiles: OpenAI
```

To see what's actually configured before picking a name, run:

```bash
ankinote profiles list           # human-readable table
ankinote profiles list --json    # machine-readable, for scripts/agents
```

This lists every text and image profile's name, vendor, and model, and marks
which one is active — it's read-only and never prints `api_key`.

`--llm`/`--image-model` still take precedence over a profile's own model when
both are given — the resolution order is `--llm`/`--image-model` override >
profile's `model` > the built-in default below. `--llm` and `--image-model`
take any model id LiteLLM recognizes; the provider is inferred from the id
and, absent a matching profile, its key is read from the environment
variable. Defaults are `gpt-5.6-luna` for text and `gpt-image-1.5` (quality
`low`) for images — neither default matters much in practice since any
provider works, including fal.ai. Examples:

- `--llm`: `gpt-5.6-luna`, `deepseek/deepseek-v4-flash`, `gemini/gemini-2.5-pro`,
  `claude-sonnet-4-20250514`
- `--image-model`: `gpt-image-1.5`, `gemini/gemini-3.1-flash-lite-image`,
  `fal_ai/fal-ai/flux/schnell`

For example:

```bash
ankinote word add serendipity --native Japanese --target English
ankinote word batch --file words.txt --rpm 30
ankinote knowledge add "State Bayes' theorem" --image-model gpt-image-1 --image-size 1024
```

### Scripts and agents: stdin, JSON, exit codes

`--file -` reads the items from stdin, one per line. `--json` on any `add`
or `batch` prints one JSON document to stdout with a result per item;
progress and logs go to stderr, so stdout stays parseable:

```bash
printf 'apple\nice cream\n' | ankinote word batch --file - --json
```

```json
{"kind": "word", "total": 2, "succeeded": 1, "failed": 1,
 "results": [
   {"input": "apple", "ok": true, "note_ids": [1712, 1713]},
   {"input": "ice cream", "ok": false, "error": "…"}]}
```

`note_ids` is always a list, since a word can make one note per part of
speech. An item given with context also carries `"context"`. Exit codes,
with or without `--json`:

- `0`: every item was saved.
- `1`: at least one item failed (the document lists which and why), or
  nothing ran because Anki couldn't be reached; then stdout is empty and the
  error is on stderr.
- `2`: usage error, such as no items, an unknown option, a missing file, or
  a bad `--format jsonl` line.

To retry, rerun only the failed inputs: language cards allow duplicates, so
rerunning a whole batch saves the succeeded items twice.

### Agent skill

`ankinote skill install` copies the `ankinote-cli` skill, which tells an AI
agent when to call which command and how to read the results, into
`~/.claude/skills` (Claude Code) and `~/.agents/skills` (Codex and other
agents that follow the Agent Skills convention). `--dir <path>` installs into
other folders instead; repeat it for several. The skill ships with the
package, so run the command again after upgrading to update it.

## Getting Help

```bash
# General help
ankinote --help

# Command-specific help
ankinote word --help
ankinote phrase --help
ankinote sentence --help
ankinote knowledge --help
ankinote word batch --help
ankinote profiles list --help
ankinote skill install --help
```
