# Roadmap

What is being worked on, what could come later, and what was decided. Nothing
here is a commitment to a date, framework, or API. Last reorganized
2026-11-30.

| Section | What's in it |
| --- | --- |
| [Next](#next) | The work in progress, in order |
| [Small follow-ups](#small-follow-ups) | Unscheduled; each ships on its own |
| [Waiting for demand](#waiting-for-demand) | Built only once users ask |
| [2.0 candidate](#20-candidate-custom-card-types) | Custom card types, not scheduled |
| [Dropped or out of scope](#dropped-or-out-of-scope) | What isn't planned |
| [Shipped](#shipped) | History and the decisions behind it, newest first |

## Product principles

**The goal: make every flashcard worth your time** (2026-12-01). Everything
else here serves it, and it counts both sides of the time: making a card
takes seconds, not formatting and copy-paste, and each card earns the
reviews it will cost (short, sure, one thing to remember). A feature, prompt
change or field that adds review time without helping the learner remember
stays out.

Positioning: a free, open, bring-your-own-key card maker for self-hosters and
heavy Anki users, not a general-purpose toolkit. The fixed prompts and note
types are the product.

- **Show the result before the install**: sample cards, GIF, translated READMEs.
- **One key is enough**: a single Gemini or OpenAI key covers text, image,
  and audio; a text-only key still produces cards, without media.
- **One recommended path per place** (since 2026-11-19; before, the built-in
  `collection` backend was the single recommendation):
  - *On the computer the user studies on* (the `uvx` install, the CLI an
    agent runs): AnkiConnect into Anki Desktop. Most Anki users have
    Desktop; writing into it avoids a second collection, the first full
    download (slow for large collections), and the full-sync conflicts two
    collections on one AnkiWeb account can cause. The wizard preselects it.
  - *On an always-on home server or NAS* ("add a word from the phone
    browser while the computer is off"): built-in `collection` with
    AnkiWeb sync, via the headless Docker stack.
  - *Not the public internet.* AnkiNote is single-user without a login; the
    local-access guard stops other web pages from driving it, nothing more.
    Use a home network, Tailscale, or a reverse proxy that asks for a login
    (`ankinote-web` warns at startup when it listens beyond loopback).
- **The web app leads; the CLI supports** (2026-11-25): READMEs, docs and
  launch copy present the web app first and keep the CLI and its agent
  skill short and near the end.
- **Curated over configurable**: a few good themes and language pairs
  rather than open-ended editors.
- **Only checked language pairs are offered** (2026-12-01): a pair is
  listed (`LANGUAGE_PAIRS` in `consts.py`) once its word, phrase and
  sentence cards have passed the card text check, one pair at a time.
  Learning a language other than English takes Chinese or English as the
  native language. The web app shows the targets after the native language
  is chosen. Before, every native could learn every target, most of it never
  checked; with few users it was still cheap to take back.
- **Four text providers are tested** (2026-11-30): Gemini, OpenAI, DeepSeek
  and Claude (Haiku only). Real-model checks and token usage statistics cover
  only these; any OpenAI-compatible endpoint still works but is neither
  measured nor counted. Image and speech providers stay as they are and are
  not counted. Adding a text provider waits for demand.
- **Never break existing cards**: note type names and fields stay or get a
  migration (field changes force a full AnkiWeb sync). Every release follows
  the [compatibility rules](plans/upgrade-compatibility.md#compatibility-rules).

## Next

### Before releasing 1.4.0

Decided 2026-12-01 (user): these steps first, in this order, **one per
session**. 1.4.0 ships what Next 1–4 built (card text checks, From text,
the top-level deck name, English → English beta).

1. [x] **Compatibility check** against the
   [compatibility rules](plans/upgrade-compatibility.md#compatibility-rules),
   on everything changed since v1.3.3 (done 2026-12-01; v1.3.3 from PyPI
   and this version on one config). `settings.json`: v1.3.3's file reads
   as `deck_root` `AINote`; v1.3.3 reads, saves and keeps a `deck_root`
   the newer one wrote. A pair saved by v1.3.3 that is no longer offered
   (Chinese → Japanese, German → English): the CLI exits 2 with the usage
   error, web generation answers 409 `language_pair`, `/api/languages`
   still returns the saved pair so the Languages page asks again, and
   v1.3.3 still reads the file afterwards. Note types: fields and
   templates unchanged except added CSS; the `anki` pin and `--json` /
   jsonl keys unchanged (monolingual output is a new pair, not a changed
   one). Found: (a) more is refused than German, French and Korean: every
   target but English (English → Spanish, Chinese → Japanese and the rest);
   (b) a STEM front with `<`, `&`, `a*b*c`, `__init__` or a leading `#` /
   `1.` renders differently as Markdown, so an older note with such a front
   isn't matched when the same front is made again (a second note, not an
   update; accepted); (c) v1.3.3 finds notes by deck, the new one by note
   type, so a cached older CLI after a deck rename neither finds the moved
   cards nor writes into the renamed deck (fixed, see Choose the top-level deck name).
   Refusing pairs is a breaking
   change in a minor release: decide in step 4.
2. [x] **`ankinote-cli` skill** (`src/ankinote/skills/ankinote-cli/`)
   matches the CLI since v1.3.3 (done 2026-12-01, each claim run against
   the CLI). Languages, English → English and `sentence` refusing it were
   already in. Added: where cards go (`<top-level>::Words` …, the name
   from Settings, no CLI option); exit 2 for a pair that isn't offered
   (given or saved); in troubleshooting, cards landing in `AINote::…` after
   a rename mean an older `ankinote` (the skill is copied once, so it can
   be newer than a `uv tool` install): upgrade it and reinstall the skill.
   Nothing else in the CLI changed since v1.3.3.
3. [x] **`docs/highlights.md`** (an untracked draft of highlights and tips;
   done 2026-12-01, memo deleted). Already in all six READMEs (a552cd3 …
   8444e0c): cheapest models checked + prompt caching, written for your
   native language, one thing per card (irregular forms), From text, the
   FSRS deck setup with its numbers decided (one preset, Ascending
   position, 0.90, steps under a day, 20 new cards), the top-level deck
   name, home server for adding words from a phone, STEM photo, agent CLI.
   Waits: the real-device screenshots (After the release below). Goes: a
   per-card cost figure (token stats are no longer measured) and the
   thinking-off detail.
4. [x] **Release notes, "Before you upgrade"**: draft it, then go through
   it with the user before releasing (done 2026-12-01, confirmed by the
   user; applied with `gh release edit` after step 5). Two items only (user, 2026-12-01):
   only English can be learned now, explained in Chinese (Simplified,
   Traditional), Japanese, Spanish or English; every other pair is refused
   (choose again), including German, French and Korean as native
   languages; it ships as 1.4.0, a minor release, although the rules say
   major (user, 2026-12-01). And the top-level deck name: new installs file cards
   under `AnkiNote`, older ones keep `AINote`; with Anki Desktop, rename
   the old deck in Anki before changing the name. Left out (few users
   affected): Spanish audio now Latin American, OpenAI speech accents, a
   CLI an agent uses needing an upgrade before a rename, STEM fronts with
   Markdown characters making a second note.
5. [x] `make release part=minor` (v1.4.0 released 2026-12-01).

After the release: the STEM photo smoke test (3–4 pictures through example
cards, whose prompt changed in ce57d47; decided 2026-12-01, user), the
real-device screenshots, and a new README demo GIF (`docs/img/demo-hero.gif`
still shows the old UI with the theme name on screen; 2026-12-01, user).

Real-device screenshots (agreed 2026-12-01): the user makes cards with the
released version and sends PNGs from AnkiDroid or AnkiMobile, status bar
cropped, no personal deck names; compression is done here.
`docs/img/device-word-night.png` is a word card's back in night mode for
`kaleidoscope` (the web shots' word). `docs/img/device-stem.png` is a STEM
Problem card's back with formulas, for "A ball is launched at 20 m/s at an
angle of 30° above the horizontal. Ignoring air resistance (g = 10 m/s²),
find the time of flight and the horizontal range." (2 s, about 34.6 m;
regenerate if the picture's numbers disagree, e.g. g = 9.8). In all six
READMEs they replace, not add: the phone row becomes `device-word-night.png`
· `phone-text.png` · `device-stem.png`, captioned "In AnkiDroid" / "In
AnkiMobile" against "AnkiNote on a phone"; `phone-word.png` and
`phone-stem.png` leave the READMEs. No tablet shot. If formulas, pictures or
audio buttons render wrong on the device, fix that before adding the images.

### 1. Card text checks, every card type and tested provider

Real-model runs of the
[`card-text-check`](../.agents/skills/card-text-check/SKILL.md) skill judge
the card prompts. They no longer record tokens or cache hits (dropped
2026-12-01, user: not needed any more); the numbers below were measured
before that.

- Card types: the bilingual word, phrase and sentence prompts, with one
  30-item set per language pair, and STEM. Sentence and STEM cards need
  their own checks in the script.
- Providers (since 2026-11-30; the procedure is in the skill): the 30 items
  run only on the main test provider (a DeepSeek profile) until they are
  nearly done; then a fixed 10 of them (`cross`) run on Gemini
  (`gemini-3.5-flash-lite`), OpenAI (`gpt-6-luna`) and Claude Haiku
  (`claude-haiku-5-5`); 3 runs each.
- Decided 2026-11-30: one word prompt per target language
  (`word/prompts/english.md`, `spanish.md`), so tuning one never changes
  another's cards; French and German share the generic `latin_alphabet.md`
  until their turn. Phrase and sentence prompts are still shared by
  family; split them the same way when their check comes, if their
  problems differ by language (sentence prompts may not need it).
- Measured 2026-11-30 on the English → English set: OpenAI and DeepSeek
  cache the system prompt with no marker (80–93% of prompt tokens).
  Claude caches only marked prompts (0 of 45 calls before), so the app now
  marks the system prompt with `cache_control` for Claude models: 91% read
  from cache over 45 calls. Haiku's `thinking: disabled` holds (0 reasoning
  tokens, ~420 completion tokens per card). Gemini flash-lite cached
  nothing.
- Problems found are fixed one prompt at a time.

Progress:

- [x] Bilingual word cards, `latin_alphabet` with a Chinese speaker learning
  English (2026-11-30). Item set `english-chinese-native.json`; DeepSeek on
  all of it (3 runs), the other three providers on 5 of its words (lie,
  awkward, colour, went, happier). Fixed: the English definition written in
  Chinese, repeating the translation (36 of 70 cards on DeepSeek); confusions
  in English; definition and translation sense counts that didn't match;
  definitions using the word itself (also the same word as another part of
  speech); mixed British/American IPA; verbs without "to"; two records with
  the same part of speech; morphology wrong for one sense ("lie": lied).
  Memory hooks now follow the English → English rule (real origin or a
  framed image, else null) instead of restating the meaning.
- Decided: an inflected form typed as the word. An irregular one ("went")
  gets a card for that form ("the past tense of go", go – went – gone), since
  the learner typed it to remember that form; the reverse and spelling cards
  then ask for it. A regular one ("walked", "happier") gets the dictionary
  form's card. No separate card type.
- Code: DeepSeek's two records wrapped in `{"records": …}` failed 4 of 63
  calls; a list longer than the card allows (Claude Haiku: five
  collocations) failed the card. Both are read now. An answer that still
  can't be read shows `bad_output`, which tells the user to regenerate.
- DeepSeek word cards send `thinking: disabled` and get no
  `reasoning_content` back (checked on the wire, 2026-11-30). Routers in
  front of DeepSeek differ: opencode.ai honours only `thinking`, commandcode
  only `reasoning_effort: "off"`, each ignoring the other's field, so a
  DeepSeek model on a custom endpoint now gets both; a router that rejects
  `reasoning_effort` is asked again without it.
- Left, accepted for now: Claude Haiku still makes "went" a "go" card (other
  irregular forms work) and writes about half its confusions in English;
  Gemini leaves "lied" out of "lie"; OpenAI leaves about half its memory
  hooks null; Gemini flash-lite sometimes invents an origin. The prompt grew
  from about 1.3k to 2.2k tokens; completion is unchanged (350–460 tokens,
  Haiku about 560).
- [x] The same prompt with a Japanese speaker learning English (2026-11-30).
  Item set `english-japanese-native.json` adds katakana false friends
  (`false_friend`, screened by the script) and words that split in Japanese
  (wear, rice, brother); a kana screen catches Japanese fields written in
  Chinese (none were). Fixed: false friends were never explained (0 of 21
  cards; mansion never mentioned マンション) and claim was translated
  クレーム; now the confusions put a false friend first and keep it out of
  `native_text`. DeepSeek (opencode.ai profile, whole set, 3 runs per
  wording) caught 10–12 of 15; on mansion, claim, smart Gemini 8/8 (from
  5/9), Claude Haiku 7/9 (from 0/9). Chinese-speaker cards unchanged.
- Left, accepted for now: OpenAI still leaves false friends out (1/9; its
  confusions are often empty); no model knows the held-out コンセント
  (consent) or カンニング (cunning); DeepSeek sometimes writes a filler
  loanword confusion ("ヘジテート is hardly used"); claim keeps
  「請求、クレーム」 in its insurance sense, with the confusion beside it;
  one Gemini answer of 15 came back empty (`bad_output`). Stricter wordings
  cut the filler but also the real false friends (7–8 of 15).
- [x] Spanish word cards for an English speaker (2026-11-30), its own
  prompt `spanish.md`. Decided: Latin American Spanish (more speakers; the
  Google voice is now `es-US`, which also serves Mexico; release notes must
  say Spanish audio changed from Spain's accent), IPA phonemic with /s/;
  every verb form other than the infinitive keeps its own card ("forma de
  hablar (ellos, imperfecto)"), plurals and feminines go back to the
  dictionary form; nouns give their gender. Fixed (DeepSeek, 3 runs): the
  Spanish definition written in English (53 of 111 cards), confusions and
  memory hooks written in Spanish (80 of 111, now 13, all confusions),
  English cards written in Chinese (3 of 40), Spain's /θ/, missing gender,
  vosotros, rare second records ("quedar" as a noun), regular verbs called
  irregular. The user message now names each field's language for every
  bilingual word card (Chinese and Japanese natives checked: no change).
  Code: `input_issues` as an array item of its own failed 1 card in ~120.
- Left, accepted for now: some confusions still in Spanish (DeepSeek about
  1 card in 8, OpenAI more); the IPA sometimes [β ð ɣ] instead of /b d ɡ/;
  wrong regional claims the model believes ("constipado" means constipated
  in Spain); Gemini flash-lite gives "embarazada" an "embarrassed" sense
  (2 of 3); Claude Haiku writes more than 3 senses for "por" and "ya" and
  their translations don't match; a rare invalid JSON (1 in 144).
- [x] English → English re-check (2026-11-30), word and phrase cards, its
  item set grown from 15 to 30 (A1–A2 words, function words, inflected and
  British-spelled input, non-verb phrases, a word and a phrase in context).
  Run in the skill's new rounds (first round 45 cards, judged only; fix rounds
  on the failing items; full run at the end), DeepSeek only. Fixed: an
  irregular form ("went") got a card for itself one time and for "go" the
  next; the monolingual prompt now has the bilingual inflected-form rule
  ("the past tense of go: …", go – went – gone; "happier" makes a "happy"
  card). Full run, 60 cards: no errors, holdout as before. Code: DeepSeek
  sometimes leaves out a string's closing quote before the comma
  (`"pronunciation": "/wɛnt/,`, 3 cards in 90); the answer is now read with
  the quote put back, for every card type.
- Left, accepted for now: definitions of A1 words that use the word itself
  in another part of speech ("colour": to put colour on something; "run": a
  run of good luck), since learners at that level use bilingual cards;
  occasional near-duplicate senses; a few words above B1 outside the
  definitions; one of two "take off" cards gives the plane sense without
  "to"; "taught" is called only "the past tense of teach" (its morphology
  shows teach – taught – taught); "a piece of cake" is "not used for food".
- Other providers, the 10 `cross` items × 3 runs: no errors. OpenAI
  (`gpt-6-luna`) gives the shortest, cleanest definitions; "went" 3/3.
  Gemini flash-lite: "went" 2/3 (the third is still a "went" card, its
  definition without "the past tense of go"); "although" is "in spite of the
  fact that" every time. Left, accepted: Claude Haiku makes "went" a "go"
  card (0/3, as on bilingual cards), writes longer definitions with more
  words above B1 ("aircraft", "energy", "substance"), once five senses for
  "ambiguous", and twice a "take off" sense without "to". Completion per card:
  OpenAI 250 tokens, Gemini 300, DeepSeek 300, Haiku 460. English → English
  is done.
- [x] Chinese → English re-check (2026-11-30), word cards, item set grown
  from 26 to 30 (borrow, since, ubiquitous; furniture in holdout). Rounds
  changed: DeepSeek 30 × 2 first (60 cards), 30 × 3 last (90), the other
  three providers 30 × 1 each; no `cross` subset. Decided: English cards are
  American English (spelling, words, IPA); a British spelling typed gets the
  American spelling's card ("colour" → color, 3/3), the difference only in
  `confusions`. Fixed in `english.md` (shared by every native language
  learning English; only the Chinese set was run): "present" lost its gift
  sense (1 of 2 cards; now 3/3) since the second record could push out the
  most common part of speech; confusions that made no sense or were filler
  (stop is not shop, happy is not "hapy", hesitate is not refuse); an
  invented origin (though "from that"); hooks that only repeated the forms.
  Last run, 106 cards: no errors, no definition using the word itself (was
  1), senses that don't match their translations 4 (was 7 in 71), holdout as
  before. Hooks are null more often (36 of 106, was 9 of 71): some real
  origins are gone (stop, bank, quite), accepted.
- Left, accepted for now: actually "is not currently" in every card, with
  "currently looks like actually" in 2 of 3; "present" once has three
  records (adjective first) and once puts the gift noun's stress on the
  second syllable; light "means light, not bright" (2 of 3, wrong); color
  "comes from the same root as cover" (1 of 3, made up), though "from that"
  once more; a few filler confusions (hesitation is a noun; a lie is not a
  lay); color's second sense is skin color (2 of 3).
- Other providers, 30 × 1 each: color 3/3 on all. Gemini flash-lite: 2
  errors, list items as objects (`{"phrase": …}` collocations, `{"item": …,
  "note": …}` confusions), now read as text on word cards; "children" →
  child; "present" three records. OpenAI (`gpt-6-luna`): shortest cards,
  most hooks null (22 of 27), a "mouse" verb record, the British spelling
  note in the hook instead of `confusions`. Claude Haiku: "went" → go, mice
  → mouse, children → child (as before); up to 5 senses (get, quite); made-up
  hooks (quite "has one more t than quiet"). Completion per card: OpenAI 320
  tokens, Gemini 400, DeepSeek 410, Haiku 590.
- Next, a new session each, English word cards only (by the skill's current
  rules; the last round is 30 × 3 on the main test provider, then 30 × 1 on
  each of the other three):
  1. [x] Language varieties in code ([plan](plans/language-varieties.md)),
     done 2026-11-30: `VARIETIES` in `consts.py`; every word, phrase and
     sentence card sends `Target language: English (US)` (Spanish (Latin
     America), French (France), German (Germany)), and the English prompts
     follow that variety instead of naming it. Chinese, Japanese and Korean
     name none (user: Simplified or Traditional is enough), so their line is
     unchanged; speech tags stay `zh-CN`, `zh-TW`, `ja-JP`, `ko-KR`.
     Google Cloud TTS and OpenAI speech (`instructions`) take the variety;
     Gemini speech can't be told one (README says so). Release notes: OpenAI
     speech now asks for the variety's accent.
  2. [x] English → English: the last round again, after step 1 (2026-11-30),
     word and phrase cards. DeepSeek 30 × 3: no errors; colour → color 3/3
     (was a "colour" card), the British spelling only in `confusions`; went
     and happier as before; 83% of prompt tokens cached, 304 completion
     tokens per card. Fixed in `word/prompts/monolingual/english.md`: the
     variety rule made up British/American differences ("sensible" 3/3:
     "in British English it can also mean aware of something", "sensible
     shoes"); it now asks only for everyday differences the model is sure
     of. `morphology` gave "reliabler – reliablest (rare)" (4 of 6, none
     before); it now asks for forms in common use. Both only went down
     (6 runs with the new wording: sensible 3, reliabler 2), accepted. Other providers, 30
     × 1 each, no errors, color 3/3; Claude Haiku now makes a "went" card
     (was "go" 0/3) but calls it `other`; Gemini drops the British-spelling
     note; hooks null on OpenAI 20 of 32, Gemini 15, Haiku 7. Completion
     per card: OpenAI 240, Gemini 275, DeepSeek 305, Haiku 435.
  3. [x] Chinese → English: the last round again, after step 1
     (2026-11-30), prompts unchanged. DeepSeek 30 × 3, 109 cards: no
     errors; colour → color 3/3, present keeps its gift sense 3/3, went,
     mice, children, cheaper, stopped, happier as before; 88% of prompt
     tokens cached, 414 completion tokens per card. Against the last round
     before step 1: color's definition uses "color" in 2 of 6 cards (was 0;
     the self-reference rule is already in the prompt); light "is not
     bright" 1 of 3 (was 2); hooks null 37 of 109 (was 36 of 106); a
     "mouse" verb record once; "present" three records once, as before.
     Other providers, 30 × 1 each, no errors, color 1/1 on all. Gemini
     flash-lite: went → go (corrected to the dictionary form), mice → mouse,
     children → child; made-up hooks (kettle's "-tle" suffix, ladder from
     lead, actually from action); privacy with British IPA; awkward
     "awkwarder". OpenAI: "stopped" an adjective card; Chinese fields that
     explain instead of translate ("躺在某个表面上"); hooks null 26 of 35, or
     a grammar note. Claude Haiku: went now a "went" card (was go), children
     kept (was child), mice → mouse; "got fined" in context made a noun
     card; since and present three records; ladder's British "ladder in
     stockings" sense. Completion per card: OpenAI 315, Gemini 370,
     DeepSeek 415, Haiku 635. Accepted: nothing here was new on the main
     provider beyond noise.
  4. [x] Japanese → English and 5. [x] Spanish speaker → English
     (2026-12-01), run in parallel with half the input (user): 15 items
     each (a subset of `english-japanese-native.json`; the new
     `english-spanish-native.json`), DeepSeek 15 × 2 first, then only the
     words with problems, 3 runs each. No errors anywhere. Fixed in
     `english.md` (shared by every native language learning English):
     katakana false friends had slipped since the Chinese → English round
     put near-synonyms first (マンション, スマート, テンション, クレーム 3 of
     8 cards); the confusions rule now opens with the false friend, kept
     before any other item: 3/3 each, and the held-out コンセント (never
     caught before) 2–3 of 3; Spanish carpeta (held out) 0/2 → 3/3,
     embarazada and librería 3/3. `morphology` was written in the native
     language (Japanese 5 of 44 cards, Spanish "went" 2/2): the user
     message now names it with the target-language fields, as every word
     prompt already asked (all target languages), and `english.md` lists
     it as English. Variety differences only in everyday use and when sure
     ("quite" was stronger in British English, 2/2, wrong); `morphology`
     only standard forms ("went" as a colloquial American participle);
     look-alikes only when learners really write one for the other
     (color vs collar 2/2 → 0/3, "make is not marca" gone). The Chinese →
     English set was not re-run on the new wording.
- Left, accepted for now: "ヘジテートは日常ではほぼ使われない" (3/3, a filler
  loanword item the stronger false-friend rule brought back; a line
  forbidding it also cut the real false friends to 2/3, so it was
  dropped); one 「ライ」 filler for lie; went vs want (3/3); quite's
  American/British note still wrong about 1 in 3; rare second records
  (smart as a verb 2/3); made-up hooks (library "shares a root with
  libre", brother "born of the same mother"). The last round (15 × 3) and
  the other providers were not run (user: only the words with problems).
  That finishes word cards for learning English. Other native languages
  are not checked; problems are handled when someone reports them.
- [x] Only checked pairs offered (decided and built 2026-12-01, user: prompt
  tuning was harder than expected; few users, so still cheap to take back).
  `LANGUAGE_PAIRS` in `consts.py` lists them; the API (`pairs` in
  `GET /api/languages`), the web app's Languages step, CLI `--native` and
  `--target`, and settings all read it. Offered now: English, explained in
  Chinese (Simplified, Traditional), Japanese, Spanish, or English itself.
  English stays listed while its phrase and sentence checks are done; every
  pair added later needs all three card types checked first (user).
  German, French and Korean are no longer a native or target language;
  their prompts, card labels and interface languages stay. A pair saved
  before is refused, not kept (user): web generation answers 409
  `language_pair` (STEM still works), the CLI a usage error, and the
  Languages page asks to choose again. Release notes must say so, under
  "Before you upgrade".
- Order after that (user, 2026-12-01): native-language notes (below), then
  the last round again for each native language learning English (Chinese,
  Japanese, Spanish; English → English has no note), then phrase and
  sentence cards, then the STEM check (reordered 2026-12-01, user: before
  any target language comes back, and after Next 2 and 4), then target
  languages added back one at a time,
  Japanese, Korean, Spanish and Chinese first, each for Chinese and English
  speakers only (Chinese for English speakers). German and French later.
- [x] Native-language notes and cross-language sentinels (decided and
  built 2026-12-01), before phrase cards. Built: `NATIVE_NOTES` in
  `consts.py` (Chinese Simplified and Traditional share one, Japanese,
  Spanish; English as a native language and the untested ones have none),
  sent as a `Native-language note (…):` line on bilingual word cards only;
  phrase and sentence cards take it at their own checks. Each says where
  the language's false friends come from and its list mark; '、' for
  Chinese and Japanese left the shared word prompts (`english.md`, and the
  list-mark line of `spanish.md` and `latin_alphabet.md`), and so did the
  フロント example. Measured while writing them: notes carry no examples
  (beside the queried word, Claude Haiku wrote the note's example into
  nearly every card's confusions: "フロントチルドレン", asistir under went);
  the Japanese note says most English words have none (without it every
  model named a katakana loanword for almost every word, DeepSeek 9/9 on
  light, brother, fine), the Spanish one doesn't (it cost carpeta 3/3 →
  0/3, and Spanish had little filler). Sentinels: 5 items marked
  `sentinel` per set, run with `--sentinels`; the rule is in the skill
  (the old `cross` marks are gone).
  Why: one target-language prompt serves
  every native language (6 bilingual word prompts × about 7 native
  languages), so tuning it for one native language moves the others'
  cards, and a check runs only one. Seen already: the Chinese → English
  round cut filler confusions and with them the Japanese false friends
  (10–12 of 15 → 3 of 8), unnoticed until this check; the stronger
  false-friend rule for Japanese then brought back loanword filler,
  since Chinese has few English loanwords and Japanese many. Native
  details also sit in shared prompts (the フロント example, '、' for Chinese
  and Japanese).
  - Notes: a short note per native language, kept in code like
    `VARIETIES` and added to the user message by native language: where its
    speakers' mistakes come from (Japanese: katakana loanwords whose meaning
    shifted; Spanish: look-alike cognates; Chinese: one Chinese word for two
    English ones), its list mark. Shared prompts keep only general rules
    ("a false friend first when there is one, else none"). Tuning one
    native language then changes only its own note. The user message is
    no stored field or template, so the compatibility rules aren't touched.
  - Sentinels: whenever a shared prompt or the generator changes, about 5
    typical words per checked native language, once each (a few dozen
    cards), to catch a fix for one language that breaks another; goes into
    the `card-text-check` skill.
  - Not for monolingual cards: English → English has its own prompt and no
    native language (the learner's is unknown), so nothing is shared to
    decouple; a learner's native language there waits for demand.
  - Not split per language pair: dozens of prompts that drift apart, and a
    general fix made in each.
- [x] Last round again for each native language learning English, on the
  notes (2026-12-01): DeepSeek Chinese 30 × 3, Japanese and Spanish 15 × 3,
  then every item once on Gemini, OpenAI and Claude Haiku. DeepSeek: no
  errors; all 12 Japanese test false friends (コンセント, held out, 1 of
  3) and all 15 Spanish ones, carpeta 3/3; Chinese lemmas as before
  (present keeps the gift sense, colour → color, went, mice, children);
  stray list marks gone on every provider (Chinese "，" 4 → 0, Spanish
  "、" 1 → 0, Gemini's ", " in Chinese). Katakana remarks on Japanese words
  with no false friend: DeepSeek 13 of 30 (light, colour, fine, kettle;
  before the notes about 5 of 12 on light, wear, brother, fine), OpenAI
  none. Left, accepted for now: Gemini and Claude Haiku write such a
  remark on 8–9 of 10 of those words, some wrong (lie "ライ (ライターな
  ど)", ワイシャツ under wear; every note wording tried left Haiku at 6–9
  of 10); Spanish filler 2 of 27 (borrow "borrar"); "awkwarder,
  awkwardest" 3/3 (since `morphology` is written in English; Merriam-Webster
  lists it); hooks null 45 of 108 Chinese cards (36 of 106 before); quite's
  American/British note still wrong about 1 in 3. Three answers failed to
  read, none from the notes: Claude Haiku added an empty second record
  ("get"), Gemini gave `core_meaning` as a list ("present") and twice put a
  stray `$` in the JSON of "fine" in context (Chinese and Japanese, the
  same place), a repeat worth a narrow repair if it recurs.
- [x] English phrase cards for Chinese, Japanese and Spanish speakers
  (2026-12-01). New item sets `english-{chinese,japanese,spanish}-native-phrase.json`
  (30, 15, 15: phrasal verbs, idioms, fixed expressions, a British phrase,
  a misspelling, context items, native traps). English got its own phrase
  prompt (`phrase/prompts/english.md`, rewritten from `latin_alphabet.md`
  with the word prompt's rules), and phrase cards send the native
  language's list mark (`list_mark_line`), not the word notes. Fixed,
  first round → last (DeepSeek 30 × 3 and 15 × 3 × 2, no errors): supporting
  senses repeating the core (most idioms 2/2 → about 1 in 30), a wrong
  "let alone" sense in every language → 0, definitions as capitalized
  sentences (59/60 → 0), translations written as explanations, hints
  giving the phrase away ("开头是 as", 6 → 0), hooks restating the meaning
  (about half → none). A British phrase keeps its card ("go on holiday",
  9/9), the American one first in `confusions`, nothing reported (user,
  2026-12-01, changed the same day from go on vacation + `corrected`; word
  cards still get the American spelling).
- Decided (user, 2026-12-01): **no false-friend rule on phrase cards**; word
  cards keep theirs. Few phrases have one (brush up on, at home, take out,
  in a pinch); asked for one, every wording made models invent them
  (プットオン "a golf term", calofriarse for call off, turno for turn
  down), and the real ones cost three fix rounds. Confusions now name
  English near-misses (call off / put off, in the end / at the end).
- Other providers, every item once: no errors. Claude Haiku keeps "go on
  holiday" (3/3, twice as `wrong_language`); Gemini writes "look forward to
  something".
- Left, accepted for now: hooks mostly null on DeepSeek (Chinese 61 of 90,
  Spanish 44 of 45; real origins such as vacare went with the restating
  ones), fewer null on Gemini and Haiku; call off keeps a rare "call off a
  dog" sense (DeepSeek 9/9, Gemini, Haiku); turn on's "excite" sense comes
  with "really turns me on" (DeepSeek 3/3, OpenAI, Haiku); make up's
  "making up every morning"; Japanese "used to" as "to did …" (2/3); joined
  phrasal verbs sometimes highlighted per part ("ran", "out of").
- [x] English sentence cards for Chinese, Japanese and Spanish speakers
  (2026-12-01). They stay a production card (front: the native-language
  translation; back: the sentence as typed, audio, key phrases, notes):
  saying the whole sentence from its translation helps speaking (user, from
  their own practice). Built like the word cards (user): English got its
  own sentence prompt (`sentence/prompts/english.md`), and each native
  language a user-message line (`consts.SENTENCE_NOTES`: where its word
  order and grammar differ from English, no examples). New item sets
  `english-{chinese,japanese,spanish}-native-sentence.json` (30, 15, 15;
  7 shared) and a sentence `check` in the script. First round → last
  (DeepSeek 30 × 3 and 15 × 3 × 2, no errors):
  - `notes`: from textbook restating ("lose 的过去式是 lost", "last Friday は
    先週の金曜日") to the mistakes that native speaker makes saying it back,
    word order first: because-first and because + so, there are, indirect
    question order, by vs until, the negative-question answer (Japanese was
    explained backwards once, now right on all providers), tener años,
    desde hace + present perfect (2/2 missed → caught), people say.
    Made-up American/British notes gone.
  - `phrases`: dictionary forms and frames (be … years old, have known
    someone since …) instead of single words, "two books", "my uncle".
  - A British sentence stays as typed; one note gives the American words,
    no `input_issues` (user). Still reported about 1 in 4 (DeepSeek and
    Haiku): accepted, the card itself is unchanged.
  - Other providers, every item once: no errors; Haiku writes the most
    notes, OpenAI the fewest (no notes on 12 of 30 Chinese cards, missing
    I don't think, although, actually); Haiku did not copy the Japanese
    line's はい.
  - Left, accepted (user): DeepSeek fills all 3 notes, the third often
    weak or a made-up slip ("she was a sick", "the my mobile"); time and
    place phrases ("near the station", "last night"); the Spanish
    translation of the British sentence in Spain's words ("Dejé mi móvil
    en el piso"; piso is "floor" in much of Latin America); Japanese
    "フラット" for flat.
- Decided (user, 2026-12-01): `user_notes` ("My notes") stays on all three
  language note types. Generation never fills it and the user never used
  it, but it is hidden while empty, and removing a field needs a migration
  and a full AnkiWeb sync.
- [x] STEM cards, text (done 2026-12-01; the photo round below is open), one card type at a time: concept,
  then formula, procedure, example. Decided (user): 10 items per type
  (subjects: statistics, math, finance, physics, chemistry, and computer
  science: algorithms, networks, operating systems, machine learning),
  about 6 Chinese and 4 English inputs, some Chinese mixed with English
  terms, one item per type that doesn't fit the type. The rounds stay
  ×2 first, ×3 last; the other providers run 5 items once. Rules shared by every
  type go in `stem/prompts/_system.md`, not a new file; each type's own
  rules and caps go in its file. Read the facts: recompute every answer.
  - [x] Formula cards (`formula.md`, new `stem-formula.json`), done
    2026-12-01. DeepSeek (commandcode), first round 10 × 2 → last 10 × 3,
    with the concept caps carried over before round 1: every formula,
    condition and derivation checked right in the last round (Black–Scholes,
    master theorem with its regularity condition, softmax p − y …). Fixed:
    a symbol or formula in its own `\(…\)` (3 of 20, red source on the card)
    is unwrapped in code; Chinese with English terms got an English card
    (1 of 2 → 0 of 3, a `_system.md` line); a wrong side claim on
    Black–Scholes ("both N(d) are exercise probabilities") gone 0 of 6;
    `latex` holding only a theorem's setup (master theorem, all three
    providers) gone 3 of 3 with "the result the front asks for". Other
    providers, 5 items once: no wrong facts; Gemini doubled backslashes
    (`\\sigma`, 2 of 5) and Claude Haiku one whole field, now halved in
    code (see [Structured output](#structured-output-research-first)); Gemini
    also writes formulas with no delimiters (left); OpenAI shortest, one
    English card with Chinese variable notes. Left, accepted: loose side
    claims (Peano "needs f⁽ⁿ⁾ continuous", HH "at 25 °C", a circular CAPM
    derivation, "n constant" on pV = nRT, 1 in 5–10 cards), `$` math 2 in
    about 70, one leaked self-check in the JSON and one `\tfrac` read as a
    tab (one-offs), diagrams asked on most cards.
  - [x] Procedure cards (`procedure.md`, new `stem-procedure.json`), done
    2026-12-01. Kept (user asked whether the type is needed): a "how do I"
    input forced into a concept card was turned into a "what" question 3
    times in 5 (Gaussian elimination became "which three row operations"),
    and deleting the type saves one prompt file, since the note type and
    `--type procedure` stay. DeepSeek (commandcode), first round 10 × 2
    against the old prompt → last 10 × 3: steps 6.4–7 a card, up to 9 and
    316 characters each → at most 6, about 150 characters at most;
    conditions 320 → 140 characters; a line break or nested list inside a
    step (it splits into several steps when the card is edited, since steps
    are edited one per line) 3 of 20 → 0 of 30; bold step labels 16 of 20
    → 0. Fixed: summary repeating the steps (now the idea that makes the
    method work); a "how does it work" front (page fault) got invented
    conditions, wrong both times ("not for a page already in memory"),
    now empty 3 of 3 while real methods keep theirs; DCF put the terminal
    value before the WACC it uses (2 of 6), gone 3 of 3 with "a step comes
    after every step whose result it uses". The misfit item ("What is a
    subnet mask?") became the nearest real method, ANDing with the mask.
    Other providers, 5 items once: no errors, no wrong facts, page fault
    conditions empty on all; Gemini and OpenAI shortest (4–5 steps),
    Claude Haiku once `2^n` without delimiters. Left, accepted: DCF once
    added cash back on top of net debt and once left the terminal value out
    of its EV formula; "H0 and H1 exhaustive" (1 of 3); the voltmeter-ammeter
    card sometimes leaves the internal/external choice to conditions; an
    empty last step (1 of 20, first round only); diagrams asked on 23 of
    30 (others 1–2 of 5).
  - [x] Auto classification (user, 2026-12-01, after the procedure check):
    `stem-auto.json`, 21 inputs written as users type them (what / why /
    how-to questions, bare names, "the process of …", concrete problems
    that name a method). DeepSeek ×2, the other three providers ×1: 105
    classifications, none wrong; how-to input is procedure on every model.
    Bare names went either allowed way ("Dijkstra 算法": procedure, Haiku
    concept; "久期": concept). No change needed; rerun the set when the
    classifier prompt in `stem/generator.py` changes.
  - [x] Example cards, text (`example.md`, new `stem-example.json`), done
    2026-12-01. DeepSeek (commandcode), first round 10 × 2 against the old
    prompt → last 10 × 3; every answer recomputed. First round: all right,
    but too much text. Fixed: steps that only check or repeat the answer 6
    of 20 → 1 of 30; an explanation redoing the steps' numbers (about half,
    250–280 characters, max 465) → none, 160–170 (it now gives the cue and
    the key choice, 2–3 lines, capped); bold fronts 3 of 20 → 0, a front
    hinting at the method (binary search) → 0, `$1,000` kept as written;
    answers with reasons or bold 4 of 20 → 0 (about 10 characters). The
    misfit "什么是复利？" became one compound-interest problem every time
    (first round: three questions on one card). "each one short line" made
    the binary search steps loose 3 of 3 ("after k comparisons at most 2^k
    remain"); without "short", 1 of 3. Other providers, 5 items once: every
    answer right, no errors; OpenAI shortest and the most rigorous binary
    search (2^k − 1); Haiku made its own smaller compound-interest problem
    (1,000 元, 2 years: right). Left, accepted: one wrong answer in 30
    (∫₀^π x sin x = "π + 0 = 2"; 0 of 5 when rerun, 1 of 12 overall);
    loose binary search reasoning with a right answer (Gemini too); one
    explanation written on one line; diagrams asked on 9 of 30.
  - [ ] Example cards from a photo. A smoke test of 3–4 pictures comes
    first, after 1.4.0 (see Before releasing 1.4.0). Whether to run the
    full round is decided later (user, 2026-12-01): the script would send pictures (printed,
    with a figure, a handwritten wrong answer, blurry). Decided for it:
    where the learner went wrong becomes a line of text on the card, to
    try (the effect is unknown); the photo is saved on the card, shrunk,
    only when the problem needs its figure, never only to show a wrong
    answer.
  - Decided (user, 2026-12-01): prose fields are Markdown, turned into HTML
    when a card is previewed or saved (markdown-it-py), so models can use
    tables, lists, code blocks and line breaks. Formulas stay `\(…\)` and
    `\[…\]` (no `$`: finance has amounts) and are kept out of the Markdown
    parse; no Markdown images (the diagram is its own field, sized by the
    card CSS) and no raw HTML. A field that is one paragraph is written
    without `<p>`, so an old front still finds its note.
  - Decided (user, 2026-12-01, after the first concept round): cards stay
    short (a concept's detail about 120 words or 250 Chinese characters);
    no bold in front; a front may ask a follow-up question (not limited
    unless the short back can't answer both); diagrams wait for
    [STEM diagrams](#5-stem-diagrams).
  - Concept cards, DeepSeek (commandcode, model-default thinking), first
    round 10 × 2 → last 10 × 3: Markdown used (tables 0 → 13 of 20, then 7
    of 29 once cards were short); detail about halved (English 1,200–1,500 →
    370–660 characters, Chinese 400–650 → 160–320); wrong side claims (a
    DP cause and effect, Le Chatelier's temperature reason) gone with the
    "only what you are sure of" rule; bold fronts 9 → 0. `high` thinking
    made no difference on the four items that had errors (3 runs each).
    Code: a key the type lacks with an empty value (`"latex": ""`, an
    invented `…_placeholder: null`, 2 cards in about 70) is dropped.
  - Left, accepted for now: loose wording (modified duration "has no
    unit", duration as "the tangent"); every card asks for a diagram (17–20
    of 20, see STEM diagrams); some fronts ask a follow-up question.
  - Other providers, 5 items once (user: 5 are enough; 2026-12-01): no
    errors, no wrong facts, right language, no bold fronts. OpenAI
    (`gpt-6-luna`) writes the shortest cards (Chinese detail 70–110
    characters, no tables) and asks for no diagram (0 of 5); Gemini
    flash-lite short too, 2 of 5 diagrams; Claude Haiku closest to
    DeepSeek in length, a table on Le Chatelier, 3 of 5 diagrams. So
    DeepSeek asks for diagrams far more often than the others. Concept
    cards are done.

### 2. Pick words from a text (web)

Decided 2026-12-01 (user's idea), after the sentence card check and, by
the user's reorder the same day, before the monolingual release; replaces
"a card-making flow of its own for word cards with a context sentence".
Built 2026-12-01, not yet released; README workflow copy waits for the
release.

- A fifth input chip on the Generate page, **Text** (no new note type, so
  no compatibility work; the `[bracket]` syntax stays for typed lines).
  The pasted text opens in the big pane as a **reader**: set for reading,
  each word tappable. The input pane keeps only the start of the text
  (Edit text, New text), so the queue keeps its room.
- **Tap the words you don't know; the main model sorts them** (user,
  2026-12-01, after trying a first version where the learner built each
  phrase and joined split ones with a "join" button: nobody worked out what
  join was for, and "buying" alone made a "buy" card where "buy it" was
  meant). One call per batch (`/api/reading/sort`,
  `src/ankinote/reading/prompts/sort.md`) turns the marks into items: the
  word, or the expression it is part of there, with its unmarked words
  ("figure" → figure out, "buying" → buy it, "talk" + "into" → talk
  someone into something; "costs" in "cut costs" stays cost), in
  dictionary form, with a short gloss in the native language. The server
  makes every mark land in exactly one item.
- **The learner checks the list** before anything is generated, grouped by
  sentence: uncheck, edit the text, switch word / phrase. Each sentence
  holding marks also offers a **sentence card**, checked by default (user,
  2026-12-01); none for a monolingual pair, none for a sentence over 300
  characters. Marks changed after sorting: "sort again" (edits on an item
  sorted the same way are kept).
- Each item is made with only its sentence as context, like a bracketed
  line, so the card prompts are unchanged. Words already made keep a dotted
  underline; the text and marks survive switching workspaces. The big pane
  switches between the text and a card's preview (tabs once cards exist).
- Layout: on a wide pane the list sits beside the text; on a tablet and a
  phone it follows the text. Keys on the words: ← → move, Space marks,
  Ctrl+Enter sorts, then generates.
- Sorting checked on DeepSeek (2 runs × 25 marks in 10 sentences, all
  right, `hand in` rather than `hand in one's notice` accepted).
- Sorting on every tested provider (2026-12-01; a new set of 15 sentences,
  30 marks with their accepted items, a Chinese speaker): DeepSeek 56 of
  60 (2 runs); OpenAI 80, Gemini flash-lite 74, Claude Haiku 73 of 90 (3
  runs each). No unreadable answer, word or phrase always right, glosses in
  Chinese. All four give "last" for "at the last minute" (fine: its usual
  meaning) and sometimes "rain" beside "rain cats and dogs".
- An item holding the word tapped then failed on three providers, each for
  its own reason: Gemini wrote every `base` as the word as written, so its
  bases were ignored and frames passed ("going" → feel like doing
  something, every run); Claude Haiku wrote a `base` per word of the
  expression, so its items went unchecked, and on the `holdout` sentences
  it gave items the next mark's id ("kept" → give up, "rid" → trip); OpenAI's
  freed words had no gloss.
- **Fixed the same day** (user: fix it before the release): the model
  answers once per mark (`id`, the `word` as written, its `base`, the
  `item`, a `gloss`); the server joins a sentence's marks with the same
  item and sets word or phrase itself; an answer whose word isn't written
  at its id moves to the nearest free mark written that way; an item that
  holds the word as written keeps it ("broken" with base "break"). The
  prompt says a word in an expression's `doing` slot gets its own item.
  Checked with the
  [`check_sort.py`](../.agents/skills/card-text-check/SKILL.md#sorting-marks-from-text)
  set (15 `test` and 6 `holdout` sentences, 46 marks), 3 runs each:
  DeepSeek, Gemini and OpenAI 138 of 138 (before: 135, 115, 128); Claude
  Haiku 132 (before: 102). Left, accepted: Claude Haiku still puts some
  `doing` words in a frame, so the server makes them the bare word with no
  gloss (12 of 138; the gloss only shows in the list), and "going" in
  "feel like going out" becomes go, not go out (also once on Gemini and
  DeepSeek in earlier rounds).
- **An item always holds the word tapped** (user, 2026-12-01: "going" in
  "I didn't feel like going out" came back as go out or as feel like doing
  something). The model writes each mark's dictionary form (`base`); an
  item whose text lacks it is a frame around the word, and the server turns
  that mark into the word itself ("seeing" in "looking forward to seeing"
  → see). So "going" → go out, "feel" → feel like doing something. The hint
  asks for the whole phrase when possible; one of its words still works.
  Checked on DeepSeek, 3 runs × 12 slot-filler marks, the 10 earlier
  sentences unchanged.
- Words and sentences: the browser's `Intl.Segmenter`, which also covers
  Chinese and Japanese when those targets come back. It breaks sentences
  after abbreviations ("Dr. Smith"); a break is undone before a lower-case
  word or after a short capitalised word or a single letter, which can join
  two real sentences (only a longer context).
- Web only: the CLI already takes one context per item (`batch --format
  jsonl`), so an agent that reads the text picks the words itself.
- Later, to discuss: a photo turned into the text (photo input was dropped
  for language cards because an agent covers it; in this flow it fits
  better).

### 3. Choose the top-level deck name

Decided 2026-12-01 (user): the top-level deck is a setting, and its default
matches the project name, `AnkiNote` instead of `AINote`. Cards go into
`<root>::Words`, `::Phrases`, `::Sentences` and `::STEM`. Built 2026-12-01
(merged into main, ad16e05), not released; Settings → Anki shows the field once
the note types are listed (Anki takes writes), not in the wizard.

- **Duplicates are found by note type, not by deck** (first step). A word,
  phrase or sentence note is looked up by deck and its unique fields, so a
  new root (or cards the learner moved into a deck of their own) would add
  the same word again instead of updating it. The lookup becomes note type +
  unique fields; the note types are only ours.
- **One level only**: the name is trimmed, can't be empty, and `::` is
  refused (no nesting under the learner's own decks; to discuss if someone
  asks).
- **Existing installs keep `AINote`**: `deck_root` in `settings.json`
  (a new top-level key; older versions ignore it and keep it on save). A
  `settings.json` without the key was written before it existed, so it reads
  as `AINote`; no file (a new install) or a file this version saved gives
  `AnkiNote`. Decided by the file rather than by asking Anki for an `AINote`
  deck, so a draft can say where it will go without reaching Anki (a closed
  Anki Desktop would stall generating). Known gap: an install that never had
  a `settings.json` (env-only CLI from before 1.0) starts a new `AnkiNote`
  deck; duplicates are still found by note type.
- **Changing the name moves the whole namespace**: Built-in Anki renames
  the old top-level deck, which takes every subdeck along (the learner's
  own too), keeping deck ids, scheduling and deck options; AnkiWeb sees a
  normal change, not a full sync. Checked on the pinned `anki`. The rename
  happens before the setting is saved, so a failure leaves both as they
  were. A name already taken by another deck is refused: Anki would quietly
  rename to `Taken+` instead. A case-only change (`AINote` → `ainote`) is
  allowed.
- **Anki Desktop (AnkiConnect) only saves the setting**: AnkiConnect has no
  deck rename (only moving cards one by one, which loses deck options), so
  Settings asks the learner to rename the old deck in Anki, where subdecks
  follow, before adding cards: a card saved first creates `<new>::Words`,
  and Anki then renames the old deck to `<new>+`. The setting saves even
  while Anki Desktop is closed; the hint is shown then too.
- Unchanged: note type names (`AINote Word V2` and the rest). Renaming one
  in Anki is a new type to us; the learner rarely sees them.
- An older CLI (before 1.4) still writes into `AINote::…`, recreates that
  deck and, finding notes by deck, adds duplicates (found in the 1.4.0
  compatibility check). Decided 2026-12-01 (user): Settings shows, while a
  new name is typed, to upgrade the CLI first (`uv tool upgrade
  ankinote-ai`); Built-in Anki moves our note types' cards from
  `AINote::<subdeck>` into the current root on every save session and on a
  rename, and removes the `AINote` decks left empty. Not with Anki Desktop:
  before the learner renames it there, `AINote` holds all their cards.
  Duplicates already made stay (merging could lose scheduling). Known gap:
  an install that never had a `settings.json` and also has an `AINote`
  deck sees that deck's cards moved into `AnkiNote` (scheduling kept, deck
  options not).

### 4. Monolingual cards: release

English → English word and phrase cards (beta,
[#4](https://github.com/ankinote-ai/ankinote/issues/4), asked for in
[Discussion #3](https://github.com/ankinote-ai/ankinote/discussions/3)).
Built 2026-11-30 (24bba5d), prompts finished the same day, not released. Decisions and the build contract:
[Monolingual cards plan](plans/monolingual-cards.md).

The prompts were tuned with the
[`card-text-check` skill](../.agents/skills/card-text-check/SKILL.md) on #4's
test set plus held-out items (3 runs per prompt version,
`gemini-3.5-flash-lite`). Fixed: word-family leaks, inconsistent definition
style and IPA, near-duplicate senses, phrase recall hints that repeated the
definition. Follow-ups done 2026-11-30:

- [x] The above-B1 screen uses the CEFR-J and Octanove lists instead of a
  hand-made one. By them "impression" (B1) and "personality" (A2) in
  `come across` are fine; the hand list had them wrong. CEFR-J rates some
  words lower than other lists ("appropriate" A2), so it is a lenient screen.
- [x] Verb definitions (words and verb phrases) always start with "to".
- [x] The above-B1 re-read covers examples, confusions and memory hooks, not
  only definitions. Last run: no above-B1 words in definitions or hints, 3 in
  the other fields over 45 cards (13 before; "temporarily", "originally").
  Naming those fields one by one in the rule broke the JSON (a stray `}` or
  `[`, 4 of 24 runs of one phrase); the rule says "all the English text".
- [x] Memory hooks no longer invent etymologies ("borrow" from "row"): an
  origin only when it is the standard, accepted one, otherwise an image
  framed as one ("Picture …"). Checked on Gemini, Claude Haiku, OpenAI and
  DeepSeek: every origin given was the real one (ubique, ambi- + agere,
  post + ponere). OpenAI leaves most hooks null (11 of 15), the others few.
  A rule that started with "null" made models drop nearly every hook
  (OpenAI 15 of 15) and Gemini write the text "null"; null now comes last.
- The above-B1 screen stays a rough limit, not a target of zero: some
  meanings can't be said well at B1, and the definitions and hints already
  pass.
- Known and accepted: most memory hooks start with "Picture …", since the
  rule gives that one framing.

READMEs (all six) mention English → English (beta) since 2026-11-30. Left:
the release. It waits for the card text checks in Next 1, at least on the
language cards (word, phrase, sentence); decided 2026-11-30. Those checks
are done (2026-12-01), so it goes out with the next release.

### 5. STEM diagrams

After the STEM text checks (user, 2026-12-01); until then card checks make no
pictures. To tune: when a card asks for a diagram (the text model decides,
`image_description`), the image prompt (`stem/prompts/image.md`), size and
style. `image_description` is English for every input language, since
diagram labels in other languages often come out garbled; revisit it here or
when someone opens an issue.

## Small follow-ups

Unscheduled; each can ship on its own.

### Measure with real models

The wire and unit tests prove the requests are right, not how models behave.

- What thinking "off" saves on the four tested text presets (latency, tokens
  per card); same for STEM's medium against high.
- Output contract slips with thinking off (`word` occasionally returns a bare
  record instead of a JSON array; now tolerated in `generate_word_data`).
  Watch the other language generators; tighten prompts or parsing as needed.
- How often `input_issues` over- or under-reports: false alarms on valid
  variants or colloquial sentences. Tighten the per-kind
  `prompts/input_issues.md` as needed.

### Token usage statistics

Approach to be decided (added 2026-11-30): what to count (per card, per
batch, per provider), where to show it (web app, CLI `--json`, logs), and
whether to estimate cost. Text calls to the four tested providers only;
LiteLLM's model table has their prices, cached reads included. What exists: every text call logs `Text usage:
model=… prompt=… cached=… completion=…` at DEBUG (`services/ai.py`), and
LiteLLM maps each provider's cached-token count into it.

Prompt caching, measured 2026-11-30: cards are made one request per item,
the fixed system prompt first and the item last, so batches share a prefix.
On `gemini-3.5-flash-lite` nothing is cached at our prompt size (about 1.5k
tokens; 0 of 45 calls), while a 4.6k-token prompt had 2,031 tokens cached
from the second call. A card's output is small next to its prompt (English
→ English and bilingual word or phrase: 1.3–1.7k prompt, 240–380 completion
tokens), so the repeated system prompt is most of the tokens. Options, none
chosen: several items per request (per-item results, retries and
`input_issues` get harder, and quality must be re-checked), Gemini's
explicit context caching (has its own minimum size and storage price), or
shorter prompts. DeepSeek caches at our size without being asked (second
call: 1,408 of 1,619 prompt tokens), and so does OpenAI (80–93% of prompt
tokens, measured later the same day). Claude Haiku 5.5 caches from 512
tokens only with `cache_control`, which the app sends since d5bf632 (91% of
prompt tokens over 45 calls).

### Rendering polish

- Let detailed explanations/derivations expand on demand. Verify `<details>`
  on Anki desktop and AnkiDroid before shipping; keep a visible fallback where
  unsupported.
- Shared MathJax macro configuration for common notation.
- Optional `common_mistakes` callout where appropriate, added to the relevant
  type's schema and template rather than a new card type.

### Structured output (research first)

Last in line (user, 2026-12-01): research, then decide whether to do it at
all. Why it came up, under "STEM output repairs" below. To find out: which
of the four tested providers honour a JSON schema through LiteLLM, and with
what schema limits (OpenAI strict mode wants every field required, our
models have defaults; Gemini and Anthropic accept only part of JSON
Schema); how it behaves with thinking on; what custom endpoints do (LiteLLM
lists no JSON-schema support for `deepseek-v4.1-flash`, the main test
model); whether rewording the "escape twice" line alone does as well, for
every provider. Any change needs the concept and formula checks re-run on
the four providers.

#### STEM output repairs: a smell

Noted 2026-12-01 (user: "this smells"). STEM answers now pass through four
repairs that guess at a model's random slips: a lone backslash kept,
an empty key the type lacks dropped, a formula's or symbol's own
delimiters removed, and doubled backslashes in formulas halved (Gemini
wrote `\\sigma` on 2 of 5 formula cards, Claude Haiku doubled one whole
field). Each guess can someday rewrite a right answer. The likely root is
that models escape JSON by hand: `_system.md` says "Escape all LaTeX
backslashes twice in JSON", which Gemini and Haiku over-apply and DeepSeek
sometimes misses. Better: each provider's structured output (JSON schema
mode), so the API escapes, then drop that line and most repairs. Needs its
own card check on the four tested providers; custom endpoints may lack it.
Gemini also writes formulas with no delimiters in prose, which no repair
can find.

## Waiting for demand

Designed or discussed; built only once users ask.

- **Grammar cards** (deferred 2026-11-25): no user has asked, sentence cards
  already explain grammar in context, and models are least reliable on
  exactly these fields while learners can't catch the errors. Cost M–L.
  Design if built: [deferred card types](plans/deferred-card-types.md#grammar-cards).
- **Scene cards with image occlusion** (deferred 2026-11-25): saves the user
  little over making the same note in Anki. Findings:
  [deferred card types](plans/deferred-card-types.md#scene-cards-with-image-occlusion).
- **CLI cards into the web app's review queue** ("review later"): the agent
  collects, the user approves, instead of straight to Anki.
- **A built-in password** for the web app. Until then, a reverse proxy that
  asks for a login (see the principles).
- **Fix with AI inside the live editor** (deferred 2026-11-26): the button
  under the preview's formula errors, also in the STEM live editor, writing
  the fixed formulas back into the unapplied form. Nobody knows how often
  generated formulas break, the editor's errors are mostly the user's own
  half-typed ones, and the preview's Fix and Rewrite with AI already cover a
  model's mistakes. The fix-latex route would need to accept form contents,
  not only a draft id.
- **British English and Spain's Spanish** (2026-11-30): today "English" means
  American English and "Spanish" Latin American Spanish, in text and audio
  (README says so; since 2026-11-30 the `VARIETIES` table in `consts.py`,
  per [Language varieties](plans/language-varieties.md)). If asked for, add
  each as a target language of its own,
  like Chinese (Simplified) and (Traditional), not as a prompt parameter:
  prompt, voice (en-GB, es-ES), IPA and spelling are all keyed on the target
  language already, while a parameter would have to pass through settings,
  CLI, web and jsonl. The saved `English` and `Spanish` keep their meaning,
  so nothing migrates; older installs must still read a settings file with
  the new value (compatibility rules). British English can share
  `english.md`, its variety coming from the table; Spain's
  Spanish needs its own prompt (vosotros, /θ/, regional words).
- **Per-field rewrite / simplify buttons** on STEM cards: only if users keep
  wanting to change one field rather than the whole card.
- **Extra instructions per card type** (2026-11-25): one text box per type
  (Word, Phrase, Sentence, STEM), appended to the built-in prompt as the
  user's preferences ("examples from business settings"). The built-in
  prompt and its output contract stay code-owned; reset is clearing the box.
  An advanced option on the Note types page only; the CLI uses it too. A
  "try it" button may compare a sample card before and after.
- **Keep template edits made in Anki** (2026-11-25): today every run rewrites
  the card templates. Possible approach: a version marker comment in each
  default template plus the hashes of all past defaults, so templates still
  equal to a past default update as now and edited ones are left alone (with
  "a newer default exists" and a reset on the Note types page). The preview
  would then have to read the templates from Anki.
- **Redraw a word card's picture** (2026-12-01, undecided): today an
  unwanted picture can only go with Regenerate (R), which remakes the
  whole card, text and audio included. Edit (E) has no picture field and
  keeps the picture. The text model's English `image_prompt` reaches the
  image model with the fixed style line in `word/prompts/image.md`; it is
  kept on the draft only, not on the note, so this works only before the
  draft is gone. Possible shape: the edit form shows the picture
  description, and a changed one redraws only the picture in
  `revise_card` (as changed examples get new audio), plus "another one"
  with the same description, since image models vary run to run. STEM's
  rewrite route already redraws when the diagram description changes. If
  the edit route starts sending `image_prompt`, check the
  [compatibility rules](plans/upgrade-compatibility.md#compatibility-rules).
  Related, also open: simpler descriptions (nouns: one object, no setting;
  verbs and adjectives keep a person or animal) and a more specific style
  line, as the image models read "flat vector" differently.

## 2.0 candidate: custom card types

Idea raised 2026-11-14; not scheduled. Users define their own card types
(fields, templates, style, generation instructions), and AI helps write and
tune them by iterating on sample cards. It widens the audience to any domain,
but reverses "the fixed prompts and note types are the product", so it means
repositioning 2.0 as a card generation platform, decided deliberately.

Spec format, authoring loop, sharing and risks:
[custom card types](plans/custom-card-types.md). Until then, new collection
code keeps content and presentation apart where it costs little.

## Dropped or out of scope

- **Editing the built-in card types in the app** (templates, CSS and whole
  prompts, with reset to default): scoped 2026-11-21, dropped 2026-11-25. No
  user had asked, and an editor, preview, "newer default" tracking and prompt
  splitting add a lot of product. What remains is in
  [Waiting for demand](#waiting-for-demand) (extra instructions, keeping
  template edits made in Anki). Scoping notes: commit 918cbe6.
- **Comparison card type** (`AINote STEM Comparison`, contrast pairs such as
  L1 vs L2 regularization): dropped 2026-11-25.
- **A downloadable sample deck** (`.apkg`, 2026-11-25): the README's
  screenshots and GIF show the cards.
- **Photo input for language cards** (2026-11-25): an agent reading the
  photo and calling the CLI covers it.
- **Cloze cards from a context sentence** (2026-11-25): needs a new field (a
  migration and a full AnkiWeb sync), and the word note's recall card
  already targets the one sense. Cloze fits grammar cards better.
- **Stronger grammar notes on sentence cards** (2026-11-25): which grammar
  is worth explaining depends on the learner's level, which AnkiNote doesn't
  know.
- **`gemini-nano-banana-2.1` for images** (2026-11-25): same $0.0336 per 1K
  image as `gemini-3.1-flash-lite-image` and better quality, but it thinks at
  `medium` by default, billed at $7.50 per 1M tokens, and LiteLLM's
  `aimage_generation` sends no thinking setting. Neither model has a 512px
  tier, so we take 1K and resize.
- **Gemini Batch API** (2026-11-25): half price, but jobs are asynchronous
  (up to 24 hours), which does not suit generating while you review. Worth
  revisiting only for large file imports.
- **"Explain" (tutoring)**: makes the app a learning companion rather than a
  card maker.
- **HyperTTS-level provider coverage**, an **Anki add-on rewrite**, and a
  **multi-user service**, whether run by the project or self-deployed (the
  latter dropped 2026-11-29).
- **Open-ended editors**: no layout variants for themes, no in-app CSS or
  template editor.

## Shipped

Newest first. Each entry keeps the decisions later work relies on.

### Settings keeps a saved provider across tile switches (2026-11-30)

Settings → model: picking another provider's tile and then the saved one
again brings back what was saved (every route's provider and model, a custom
endpoint's address; the key stays on the server and its hint shows again).
Before, `select()` in `modelSetup.svelte.ts` reset every route on any tile
change. Unsaved edits on a tile are still dropped when switching away.

### Frontend review follow-ups (1.3.3, 2026-11-29)

After the backend and frontend reviews of 2026-11-29, whose bugs were fixed
in 1.3.2:

- The preview's media cache (`frameAssets.ts`) drops its least recently used
  files past 64 MB; before, every revision's media URL (`?v=`) stayed for the
  life of the page.
- The colours before JS runs come from the default palette in
  `palettes.json` (dark or light as the system is), put in `index.html` at
  build time; a saved palette is painted before the app loads too. The design
  doc no longer copies the values; a test checks their contrast.
- Shared helpers instead of copies: `failureOf` in `api.ts`, `tCode`/`known`
  in i18n, `gapText`/`syncText`/`setupErrorText` in `messages.ts`,
  `swatchStyle` in `theme.svelte.ts`. The UI language and the native-language
  guess share `chineseScript`, so a `zh-Hans-HK` browser gets Simplified for
  both (a script subtag decides; TW/HK/MO only without one).

### Problem input flagged on language cards (1.3.1, 2026-11-26)

"One line, one card" stays; the card is still made from the line as typed.
The model also returns the problems it sees (`input_issues` in its JSON,
never stored on the note, so the note types don't change):

- `several` (separate items or sentences on one line, with the parts),
  `typo` (sentences: the card keeps the mistake, the issue carries the
  corrected line), `corrected` (words and phrases: a clear misspelling is
  not worth a card, so the card is made for the correction and says so;
  only for non-words, never for variants or confusable real words),
  `wrong_language` (with the target-language equivalent if it can give
  one), `fragment` (sentences only), `context_mismatch` (the context doesn't
  contain the item; CLI only, since the web app's brackets rule it out). A
  short exchange ("How are you? — Fine.") is one item on purpose; the
  prompts say so.
- Web app: a flagged row says "check the line"; the preview offers "Use
  …" (the correction) or "Split into N lines", which replace the row, or
  "Keep as is". "Save all" leaves flagged rows; saving one keeps it. A
  corrected row says "corrected", offers "Use … as typed" (generates again
  with `as_typed`), and isn't held back from "Save all".
- CLI: `--json` results carry `issues` (an added key); the summary prints
  them; the exit code doesn't change. `word|phrase add --as-typed` (or
  `"as_typed": true` on a jsonl line) keeps a spelling the model corrected.
  The agent skill says to tell the user and ask before making the corrected
  or split items.

### Thinking control (2026-11-25, STEM default 1.3.1)

`TextGenerationService.generate_text` takes `reasoning_effort`. The language
generators (`word`, `phrase`, `sentence`) pass `DISABLE_REASONING` (`"none"`).
For a known vendor the service forwards it as `reasoning_effort` and LiteLLM
maps it per model (fixed 2026-11-25; before, only DeepSeek was turned off and
LiteLLM 1.81 silently dropped every level for `gpt-6-luna`):

- OpenAI: `reasoning_effort="none"`.
- Gemini 3: the lowest `thinkingLevel` the model takes (`minimal` for
  `gemini-3.5-flash-lite`, `low` for `gemini-3.8-flash`); Gemini 3 cannot
  switch thinking off.
- Claude Haiku: `thinking={"type": "disabled"}` (2026-11-30; before, no
  `thinking` block, which Haiku 5.5 takes as thinking at medium effort).
  Other Claude models keep LiteLLM's mapping: Opus 5.5 and Sonnet 5.5
  reject "disabled", and only Haiku is tested.
- DeepSeek: `extra_body={"thinking": {"type": "disabled"}}`, through
  LiteLLM's own `deepseek/` provider since 2026-11-30 (before, the OpenAI
  route). Profiles are still saved as OpenAI-compatible at DeepSeek's base
  URL, so older installs read them unchanged.
- A custom OpenAI-compatible endpoint: nothing, as a local server may reject
  the value.

This depends on LiteLLM's model table knowing the model, so a new preset
model needs a LiteLLM that lists it. `tests/services/test_ai_thinking_wire.py`
checks the request body each preset produces. `stem` keeps thinking on and
sends no `temperature`, which thinking models ignore or reject.

STEM thinks at `medium` unless the user picks a level (2026-11-26; the CLI
used `high` before, the web app the provider default, which differed widely:
Gemini 3 thinks hard by default, Anthropic and recent OpenAI models not at
all). A custom endpoint keeps its own default. DeepSeek has no levels: any
level turns thinking on, so STEM thinks there (since 2026-11-30).
`services.provider_factory.stem_reasoning_effort` decides this for the CLI
and the web app. The Generate page offers Auto (medium), Off, Low, Medium,
High and Model default for STEM, remembered in the browser; a rewrite or
formula fix uses the level the card was made with.

Language cards ask for `temperature=0.3` (steady, dictionary-like output),
except on Gemini 3 and later, which keep their default 1.0 as Google advises
(lower values can make them loop or degrade).

All CLI commands take `--thinking [off|low|medium|high|default]` to override
the per-collection default for a single run. `services.ai.resolve_thinking`
(with `THINKING_CHOICES`) maps the choice to a `reasoning_effort` value; it is
shared by the CLI (`cli/factory` re-exports it).

### Upgrades: notice a new version, upgrade easily (1.3.0, 2026-11-25)

AnkiNote notices a newer release and shows how to upgrade; it never upgrades
itself. The forward-compatibility review and its fixes shipped in the same
release ([plan](plans/upgrade-compatibility.md)), since whatever a release
ships keeps running in every install that never upgrades.

- **`uvx` stays current by itself.** uvx reuses the environment cached on
  the first run, so the READMEs use `uvx --from ankinote-ai@latest
  ankinote-web`, which checks PyPI on each launch and still starts offline
  from the cache (checked with uv 0.13.9).
- **The web app's backend checks PyPI**
  (`https://pypi.org/pypi/ankinote-ai/json`, `info.version`) at startup and
  once a day while it runs, since a home-server container can run for
  months. It is the source for every install path (the Docker images are
  built from PyPI releases) and has no rate limit, unlike GitHub's API.
  A failed check stays silent. The browser never contacts PyPI.
- **On by default, with an off switch**: `ANKINOTE_UPDATE_CHECK=0`. The
  check shows pypi.org the server's IP; the README says so.
- **Shown in the top bar and on the About page**: a small "new version"
  marker links to About, which shows the new version, its release notes link
  (an optional link from PyPI's `project_urls`; "Before you upgrade" notes
  live there) and the command. The marker can be dismissed for that version.
  A major release says "read first".
- **The command matches the install path**, with all of them listed when
  it can't be told:
  - Docker (`ENV ANKINOTE_INSTALL=docker` in the Dockerfile):
    `docker compose pull && docker compose up -d`, with where to run it.
  - `uv tool install` (`uv-receipt.toml` in `sys.prefix`):
    `uv tool upgrade ankinote-ai`.
  - `uvx` (`sys.prefix` inside the uv cache): the `@latest` command.
  - Otherwise: `pip install -U ankinote-ai`.
- **Not run by the app**: a running process can't replace itself, a
  container would need the Docker socket, and Windows locks running
  executables.
- **No check in the CLI**: agents read its output, `--json` above all.

### The CLI as an agent's tool (2026-11-25)

The workflow: a user photographs a page with new words underlined and asks an
AI agent (Claude Code, Codex, …) to make cards; the agent reads the picture
and calls `ankinote word batch …`. Batch generation for people who want to
review each card is the web app's job (one item per line on the Generate
page). Built by the [plan](plans/cli-agent-tool.md):

1. **Context with each item**: the sentence the word was met in, so the card
   explains that sense and can use the sentence as an example. CLI: `add
   --context`, `batch --format jsonl`; the Generate page takes the sentence
   with the item in brackets.
2. **Machine-readable results**: `--json` on `add`/`batch`, one result per
   item (saved note id, or the error), and a non-zero exit when any item
   failed.
3. **Input from stdin** (`--file -`) and one-item-per-line files, so phrases
   and sentences batch as cleanly as words.
4. **A ready-made agent skill**: when to call which command, the language
   flags, and to ask before making more than a few dozen cards. Ships in the
   wheel; `ankinote skill install` copies it into `~/.claude/skills` and
   `~/.agents/skills`.

"Review later" is [waiting for demand](#waiting-for-demand).

### Cards in the native language (2026-11-25)

Card template names (Recognition, Recall, …, Card 1) and the labels printed
on the cards (section titles, STEM type badges) follow the native language
in settings, never a per-run CLI option, since the note types are shared.

- Texts live in `src/ankinote/card_labels.json`; templates mark labels as
  `[[t:key]]`. English keeps the names cards had before.
- A template is matched under its name in any language and renamed in
  place, which keeps its cards and review history and needs no full AnkiWeb
  sync (a test checks `scm`).
- Saving a new native language in the web app renames and relabels the
  types Anki has at once; otherwise (TUI, Anki unreachable) the Note types
  page shows the rename as pending, and the next update or CLI run does it.

### Google key setup (2026-11-25)

Default audio stays on Gemini's speech model; Google Cloud Text-to-Speech
stays an option under "Set up each kind of content separately". Checked
against Google's docs on 2026-11-25:

- Since 2026-05-28 new AI Studio keys are restricted to the Gemini API, and
  Google advises against widening a key to other APIs, so Cloud TTS needs a
  second key from the Cloud console.
- Cloud TTS needs billing on its project even within the free monthly
  allowance. Both break "one key is enough".
- Gemini's speech models are on the free tier; their daily limits aren't
  published and show per project in AI Studio.

The wizard's Gemini steps note those free-tier limits (a word card makes
several clips). The Cloud TTS route lists its three steps (billing, enable
the API, a key restricted to it). The connection test tells a project
without billing (`BILLING_DISABLED`) and a key whose restrictions leave the
API out (`API_KEY_SERVICE_BLOCKED`, e.g. an AI Studio key) apart from a bad
key.

### Interface languages (2026-11-18)

The language menu in the top bar offers every language the cards support:
English, Simplified and Traditional Chinese, Japanese, Korean, French,
Spanish and German.

- Catalogs live in `frontend/src/lib/locales/`, one JSON per language; the
  first visit picks the closest to the browser language.
- Each catalog has the same keys and `{placeholders}` as `en.json`
  (`tests/test_locale_catalogs.py` checks it). A missing key still falls back
  to English rather than showing the key.
- Adding a language: a new catalog, one line in `i18n.svelte.ts`, and its
  card-language entries in `languages.ts`.

### STEM in the web app (2026-11-13)

Generate → MathJax preview → live edit → rewrite with an instruction → save;
see the design language's Generate page notes. "Fix with AI" under the
preview's formula errors shipped the same day.

### 1.0: shorter path to the first card (2026-11)

Direction agreed 2026-11-12 (work breakdown in [plans/v1.md](plans/v1.md)).
The rewrite replaced the NiceGUI UI with a Svelte single-page app bundled
into the wheel, so the `uvx` install needs no Node; the CLI/TUI stay and
share `settings.json` with the web app.

- README fixes and a one-line install (v0.6.5).
- Design language: one token set shared by the web UI and the cards; see
  [Design Language](design/design-language.md).
- API layer and the new frontend (wizard and Generate pages), one-key
  presets, additional TTS providers, graceful degradation without media.
- Languages: Chinese and Korean (beta) as targets, so English, Spanish,
  French, German, Japanese, Chinese, and Korean work in any native/target
  pairing.
- Card themes: a few curated palettes, light and dark chosen independently,
  applied to the UI and the cards together.
- Showcase: GIF, screenshots, READMEs in six languages, Docker deploy
  templates (`deploy/headless`, `deploy/standard`).

### STEM architecture

The unified STEM schema was replaced by four independent generation models,
prompts, field sets, and Anki note types:

- `AINote STEM Concept`: front, brief answer, detailed explanation, image.
- `AINote STEM Formula`: front, formula, meaning, variables, conditions, derivation, image.
- `AINote STEM Procedure`: front, summary, steps, conditions, image.
- `AINote STEM Example`: front, answer, solution steps, explanation, image.

All use `front` as the first field (Anki's default sort field), native Anki
tags, and the shared `AINote::STEM` deck and paper-card visual theme.
Structured variable/step lists render into their own storage fields.
There is no stored `card_type` field and no V2 suffix.

The common STEM entrypoint accepts automatic classification or an explicit
type. Automatic mode classifies first and then loads the selected type's
prompt/schema; explicit selection skips classification. Upserts are scoped by
note type as well as front and deck.

The legacy `AINote STEM` is no longer created or updated. Existing legacy
notes are left alone; there is no automatic migration or deletion.

### Settled earlier

The CLI stays and shares `settings.json` with the web app (2026-09-22); the
Anki backend, collection path, and storage secret no longer need env vars
(2026-09-22).
