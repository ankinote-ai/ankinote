# Language Varieties in Code

Built 2026-11-30 (the Speech item below says what Gemini and OpenAI
allow). Before, "English" meant American English and "Spanish" Latin
American Spanish, but only prose said so: a paragraph in
`word/prompts/english.md`, rules in `word/prompts/spanish.md`, a comment
beside `es-US` in `services/tts.py`. The phrase and sentence prompts
(`latin_alphabet.md`) and the English → English prompts said nothing, and
Gemini and OpenAI speech got no language at all. Make the variety a fact
in code that prompts and speech both read.

## Design

- `consts.py`: a frozen `Variety` per target language, the one source:
  `region` for prompts (`English (US)`, `Spanish (Latin America)`,
  `French (France)`, `German (Germany)`) and `tag`, a standard BCP 47 tag
  (`en-US`, `es-419`, `fr-FR`, `de-DE`, `ja-JP`, `zh-CN`, `zh-TW`,
  `ko-KR`). Decided 2026-11-30: a region, not a name such as "American
  English" that repeats the language; Chinese (Simplified or Traditional
  is the whole choice), Japanese and Korean have none, so their prompt
  line names no variety. No
  separate enum for tags: the table is the closed set.
- The saved `English`, `Spanish`, … values don't change, so settings,
  notes and older installs are untouched (compatibility rules).
- Speech: `TTS_LANG_CODES` goes. Google Cloud TTS maps the tag to its own
  voice locale where they differ (`es-419` → `es-US`, `zh-CN` → `cmn-CN`,
  `zh-TW` → `cmn-TW`). OpenAI speech: `gpt-4o-mini-tts` gets
  `instructions` ("Speak English (US) with its standard pronunciation."); `tts-1` models ignore the field and OpenAI-compatible
  servers may reject it, so neither gets it. Gemini speech: no language or
  accent field (it detects the language from the text) and its docs advise
  against accent instructions, so nothing is sent; README says the audio
  variety holds for Google Cloud TTS and OpenAI.
- Prompts: word, phrase and sentence cards send `Target language: English
  (US)`. `english.md` (and `monolingual/english.md`) follow
  the variety on that line instead of naming American English: spelling,
  words, IPA; a spelling of another variety typed as the word gets this
  variety's card, the difference only in `confusions`. `latin_alphabet.md`
  (phrase, sentence) and the monolingual phrase prompt get the same rule.
  `spanish.md` keeps its Latin American rules (vosotros, /θ/, regional
  words), which a parameter can't express.
- Tests: every target language has a variety; speech and the user message
  take it from the table.
- Later, British English: a new target language with `Variety("British
  English", "en-GB")` on the same `english.md`. Spain's Spanish: its own
  target language and prompt.

## Checks

Prompt input changes, so English → English and Chinese → English word cards
get their last round again, each in a session of its own (done in 1.4.0).
Phrase and sentence prompts get the rule here but are checked later, with
phrase cards.
