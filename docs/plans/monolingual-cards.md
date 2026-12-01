# Monolingual Cards: English → English (beta)

Implementation contract for [#4](https://github.com/ankinote-ai/ankinote/issues/4).
Shipped in 1.4.0, see the [roadmap](../roadmap.md#140-2026-12-01);
this file records the product decisions and pins the names and behaviour the
acceptance tests check, so the code can be written without reading them.

## Product decisions (2026-11-30)

Monolingual cards explain a language in that language itself, with no
translation. The first version is English → English word and phrase cards
(beta).

- Not a separate card type: a separate prompt and data model generate the
  card, then fill the existing Word/Phrase note fields. Note types,
  templates and decks are unchanged.
- Open to other languages later: the code isn't English-specific, the
  monolingual targets are one server-side list, "simple" is set in each
  language's prompt, and definitions render as target-language text (ruby
  included). A language is added only when someone asks and a reader has
  reviewed its sample cards.
- Simple English is always on for English → English; no separate switch.
  Sentence cards stay bilingual.
- The UI calls the setting the card language (what cards explain in);
  the `native_language` key in `settings.json` stays.

**Tests are written first and stay hidden while coding.** Don't open
anything under `tests/` or any `frontend/**/*.test.ts` while implementing.
Build against this file; the tests are run afterwards. The acceptance
tests are:

- `tests/test_consts.py` (pair rules, updated)
- `tests/collections/test_monolingual_cards.py`
- `tests/cli/test_monolingual_cli.py`
- `tests/web/test_monolingual_api.py`
- `tests/web/test_settings_api.py` (one test updated: English → English
  is no longer the example of a refused pair)
- `frontend/src/lib/languages.test.ts` (`isMonolingual`, `pairAllowed`)

The rest of the suite must stay green.

## Scope

- A pair is *monolingual* when the card language (`native_language`) is the
  target language and that target is in `MONOLINGUAL_TARGETS`. Only English
  is in it.
- Word and phrase cards: a separate prompt and data model make the card,
  then it fills the existing Word/Phrase note fields. No new note type,
  field, template, deck, or CSS change. The bilingual prompts and models are
  not touched.
- Sentence cards stay bilingual: a monolingual pair refuses them (CLI, web
  API, Generate page).
- Nothing in the code paths may test for English: everything keys off
  `MONOLINGUAL_TARGETS` / `is_monolingual`. English-specific wording lives in
  the English prompt files only.

## Languages (`ankinote/consts.py`)

- `MONOLINGUAL_TARGETS: frozenset[Language]`, `{Language.ENGLISH}`; a
  subset of `TARGET_LANGUAGES`.
- `is_monolingual(native: Language, target: Language) -> bool`: `native ==
  target` and `target in MONOLINGUAL_TARGETS`.
- `language_pair_error(native, target)` returns `None` for a monolingual
  pair. Every other rule stays: Japanese → Japanese, Chinese(Simplified) →
  Chinese(Simplified) and Simplified ↔ Traditional are still
  `"same_language"`; `"not_native"` / `"not_target"` unchanged.
- Adding a language must be one list entry, and the tests check that by
  patching `ankinote.consts.MONOLINGUAL_TARGETS`. Every reader
  (`is_monolingual`, `language_pair_error`, the collections, the settings
  API) goes through `is_monolingual()` or reads `consts.MONOLINGUAL_TARGETS`
  when called, never a copy taken at import (`from ankinote.consts import
  MONOLINGUAL_TARGETS` at module level would freeze it).

## Data models

`collections/word/models.py`:

```python
class MonolingualSense(BaseModel):
    definition: str  # simple target-language definition(s), "; "-separated
    image_prompt: str | None = None
    is_visualizable: bool = False


class MonolingualExample(BaseModel):
    sentence: str
    highlights: list[str] = Field(default_factory=list)


class MonolingualWordModel(BaseModel):
    lemma: str
    part_of_speech: str
    pronunciation: str | None = None
    difficulty: str
    morphology: str | None = None
    core_meaning: MonolingualSense
    examples: list[MonolingualExample]  # 1 to 2, like WordModel
    collocations: list[str]  # at most 4, default []
    confusions: list[str]  # at most 2, default []
    etymology_or_memory: str | None = None
    input_issues: InputIssues  # same kinds as WordModel


MONOLINGUAL_EDIT_FORM: Form = (
    Text("pronunciation"),
    Text("difficulty"),
    Text("core_meaning.definition", multiline=True),
    Text("morphology"),
    Rows("examples", ("sentence",)),
    Lines("collocations"),
    Lines("confusions"),
    Text("etymology_or_memory", multiline=True),
)
```

`collections/phrase/models.py`:

```python
class MonolingualSense(BaseModel):
    definition: str


class MonolingualExample(BaseModel):
    sentence: str
    highlights: list[str] = Field(default_factory=list)


class MonolingualPhraseModel(BaseModel):
    phrase: str
    difficulty: str
    core_meaning: MonolingualSense
    supporting_meanings: list[MonolingualSense]  # at most 2, default []
    examples: list[MonolingualExample]  # 1 to 3, like PhraseModel
    usage_pattern: str | None = None
    production_hint: str | None = None
    confusions: list[str]  # at most 2, default []
    etymology_or_memory: str | None = None
    associations: list[str]  # at most 5, default []
    input_issues: InputIssues  # same kinds as PhraseModel
    # rejects a supporting meaning equal to core_meaning, as PhraseModel does


MONOLINGUAL_EDIT_FORM: Form = (
    Text("difficulty"),
    Text("core_meaning.definition", multiline=True),
    Text("usage_pattern", multiline=True),
    Rows("examples", ("sentence",)),
    Rows("supporting_meanings", ("definition",)),
    Lines("confusions"),
    Text("etymology_or_memory", multiline=True),
    Lines("associations"),
    Text("production_hint", multiline=True),
)
```

The model's JSON (the prompt's output contract) is exactly these field
names: a word answer is a JSON array of `MonolingualWordModel` records (a
bare record is accepted, as for bilingual words), a phrase answer one
`MonolingualPhraseModel` object. Fenced JSON is accepted as today.

## Generation

- `WordCollection` and `PhraseCollection` decide by
  `is_monolingual(native_language, target_language)` at construction. A
  monolingual collection's `generate_cards` returns cards whose `.model` is a
  `MonolingualWordModel` / `MonolingualPhraseModel`; the rest of the
  collection API (`note_fields`, `media_files`, `media_names`,
  `revise_card`, `save_card`, `generate_and_add_note`, `card_templates`,
  `ensure_in_anki`) takes those cards too.
- Prompts: one monolingual prompt per card kind and target, e.g.
  `collections/word/prompts/monolingual/english.md` and
  `collections/phrase/prompts/monolingual/english.md`, looked up through a
  map like `_LANGUAGE_TO_FILENAME`. Every member of `MONOLINGUAL_TARGETS` must
  have one for word and phrase. The prompt is looked up when generating,
  not when the collection is built: a collection for a pair without a
  prompt file can still render and save cards.
- The English prompts define "simple" as CEFR **B1** or below (the prompt
  names `B1`), ask for definitions that never use the word itself or a word
  from its family, examples in English, memory hooks and notes in English.
  The system prompt a monolingual card sends never asks for the bilingual
  keys: it must not contain `"native_text"` or `"translation"` (quoted JSON
  keys), also when a context sentence or the input-issue rules are added
  (monolingual variants of `context.md` may be needed; `input_issues.md`
  already works).
- Context sentences, `as_typed`, input issues and thinking work as for
  bilingual cards. With a context, the context sentence is the first example.
- Media is the same as bilingual: audio of the headword/phrase and each
  example sentence, a word picture from `core_meaning.image_prompt` when
  `is_visualizable`; media names derive from lemma + POS / phrase as today.
- `revise_card` re-speaks only changed example sentences, as today.

## Note fields

The fields are exactly today's `WordNoteType` / `PhraseNoteType` fields.
Rendering a monolingual card:

- `core_meaning`: each `"; "`-separated definition is its own row; the
  definition text sits in a `class='meaning-native'` element (the element
  the Recall and Spelling fronts show; `.meaning-target` is hidden there by
  the unchanged CSS), so there is no `meaning-target` element. The
  definition is rendered as target-language text: HTML-escaped, or converted
  to ruby for a `RUBY_ANNOTATION_LANGUAGES` target.
- `examples`: example blocks with the sentence, highlights and audio as
  today, and no `example-translation` element.
- Phrase `translations` is empty; phrase `sense_notes` lists the supporting
  definitions.
- Everything else as for a bilingual card (`target_language`, tags, deck,
  `user_notes` empty).

## CLI

- `word` and `phrase` (`add`, `batch`, `init`) accept `--native English
  --target English`, and the same pair saved in settings.
- `sentence add` / `sentence batch` with a monolingual pair (flags or
  settings) exit with a usage error (`click.UsageError`, exit code 2)
  before any Anki or model call; the message starts with `Sentence cards`
  and names `--native`, e.g. "Sentence cards translate, so they need a
  --native other than English."
- Japanese → Japanese etc. keep today's `same_language` usage error ("…
  choose another --target.") for all three commands.
- Update the `ankinote-cli` skill (`src/ankinote/skills/ankinote-cli/`):
  monolingual word/phrase cards, and that sentence cards refuse the pair.

## Web API

- `GET /api/languages`: each target also has `"monolingual": bool`
  (`true` only for members of `MONOLINGUAL_TARGETS`).
- `PATCH /api/settings` saves a monolingual pair; other same-language pairs
  stay 422 `same_language`.
- `POST /api/cards/word` and `/phrase` with a monolingual pair in settings
  make monolingual drafts; the draft's `form` is `describe(model,
  MONOLINGUAL_EDIT_FORM)`, so its keys are the ones above.
  `PUT /api/cards/drafts/{id}/fields` and `save` work on them.
- `POST /api/cards/sentence` with a monolingual pair: 409
  `{"code": "monolingual_sentence"}`, without calling the text model.

## Frontend

- `api.ts`: `Languages.targets[]` gains `monolingual: boolean`.
- `lib/languages.ts`, plain functions (unit-tested):
  - `isMonolingual(native, target, monolingual: readonly string[]):
    boolean`: `native === target` and `target` is in `monolingual`.
  - `pairAllowed(native, target, monolingual: readonly string[]): boolean`:
    not `sameLanguage(native, target)`, or `isMonolingual(...)`.
    `sameLanguage` keeps its meaning.
- Languages step / Settings → Languages: with English as the card
  language, English stays selectable as the target (beta badge; one line
  saying cards explain English in simple English). Other same-language
  choices stay disabled. `LanguageSetup.ready` and the reset in
  `pickNative`/`load` use `pairAllowed` with the targets marked
  `monolingual`.
- Generate: with a monolingual pair the Sentence tab is disabled with a
  short explanation; a stored `sentence` kind falls back to `word`.
- New strings go into every locale in `frontend/src/lib/locales/`; the UI
  says "card language", not "native".

## Not checked by unit tests

- The quality check against the test set from #4 (ubiquitous, reluctant,
  ambiguous, borrow, achieve; come across, run out of, get along with) with
  a real model: no word-family leaks in definitions or the phrase
  `production_hint`, definitions at B1 or below. Run with the
  [`card-text-check` skill](../../.agents/skills/card-text-check/SKILL.md)
  (item set `assets/english-monolingual.json`) after each prompt change;
  results are in the [roadmap](../roadmap.md#english--english-cards-beta).
- README / roadmap updates once shipped (done, 1.4.0).
