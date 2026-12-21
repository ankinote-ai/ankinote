# Roadmap

What is being worked on, what could come later, and what was decided. Nothing
here is a commitment to a date, framework, or API. Last reorganized
2026-12-03, after 1.4.3; the full measurements of earlier rounds are in git
history (`git show e2a5176:docs/roadmap.md`; the STEM diagram rounds in
`git show 36f5e54:docs/roadmap.md`).

| Section | What's in it |
| --- | --- |
| [Next](#next) | The work in progress, in order |
| [Small follow-ups](#small-follow-ups) | Unscheduled; each ships on its own |
| [Waiting for demand](#waiting-for-demand) | Built only once users ask |
| [Dropped or out of scope](#dropped-or-out-of-scope) | What isn't planned |
| [Shipped](#shipped) | The decisions later work relies on, newest first |

## Product principles

**The goal: make every flashcard worth your time** (2026-12-01). Everything
else here serves it, and it counts both sides of the time: making a card
takes seconds, not formatting and copy-paste, and each card earns the
reviews it will cost (short, sure, one thing to remember). A feature, prompt
change or field that adds review time without helping the learner remember
stays out.

Positioning: a free, open, bring-your-own-key card maker for self-hosters and
heavy Anki users, not a general-purpose toolkit. **The fixed prompts and note
types are the product**: each is tuned and checked on real models, so users
don't define or extend card types (confirmed 2026-12-01).

- **Show the result before the install**: sample cards, GIF, translated READMEs.
- **One key is enough**: a single Gemini or OpenAI key covers text, image,
  and audio; a text-only key still produces cards, without media.
- **Media follows the models that are set up** (2026-12-02): with an image
  or speech model set up, every card that can use a picture or audio gets
  one; there are no per-generation switches. Switching pictures or audio off
  happens once, in Settings → Models. An abstract word without a picture is
  expected and isn't explained on the card.
- **One recommended path per place** (since 2026-11-19):
  - *On the computer the user studies on* (the `uvx` install, the CLI an
    agent runs): AnkiConnect into Anki Desktop. It avoids a second
    collection, the first full download, and full-sync conflicts between two
    collections on one AnkiWeb account. The wizard preselects it.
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
  sentence cards have passed the card text check. A new target language is
  offered to every native language already offered except itself (user,
  2026-12-03: Japanese speakers learn English, so they can learn Spanish
  too); no monolingual cards for it unless asked for.
- **Six text providers are tested** (2026-11-30; Bailian 2026-12-11;
  Volcengine Ark 2026-12-13): Gemini, OpenAI, DeepSeek, Claude (Haiku
  only), Bailian (`qwen3.8-flash`) and Volcengine Ark
  (`deepseek-v4-1-flash-261017`); the last two had one 10 × 1 run per card
  type, English for Chinese speakers and STEM. Real-model checks cover only these; any
  OpenAI-compatible endpoint still works but isn't measured. Adding a text
  provider waits for demand.
- **Never break existing cards**: note type names and fields stay or get a
  migration (field changes force a full AnkiWeb sync). Every release follows
  the [compatibility rules](plans/upgrade-compatibility.md#compatibility-rules).

## Next

### 1. Target languages back, one at a time

Order (user, 2026-12-03, revised the same day): Spanish, then Japanese
(both offered); German and French move back, Korean and Chinese later.
Korean came next after all (user, 2026-12-04, offered); French followed
(2026-12-04, offered); German (2026-12-06, offered); Chinese (2026-12-06,
offered). Each new
target is learned by every native language offered except itself
(English, Chinese, Japanese for Spanish, and Korean, added for Spanish;
Simplified and Traditional share notes, so Simplified is checked), except
where noted below. A pair is offered once its word, phrase and sentence
cards pass the check. Start from the
[card prompt lessons](#card-prompt-lessons).

**Japanese, offered since 2026-12-03** (user): for Chinese and English speakers
only (Simplified checked, Traditional shares its notes); Korean and Spanish
speakers wait for demand; no monolingual cards; From text stays off. Not
Latin-script, so the `add-target-language` skill covers the checking and
offering steps but not the script work. Note type fields stay as they are
(compatibility rules); the old `japanese.md` prompts are rewritten on
`english.md`'s structure. Decided (user, 2026-12-03):

- `pronunciation` holds the hiragana reading only: no pitch accent (models
  get it wrong and learners can't catch it; if asked for, from an open
  accent dictionary, never the model), no IPA.
- Readings come from the model, one per run of kanji (`<朝刊:ちょうかん>`,
  `<大人:おとな>`, `<食:た>べる`): one per kanji, as first decided, made
  models pick the wrong reading of a kanji (朝刊 → あさかん, 学校 →
  がくこう) or break the word (大人 written 大な), while the whole word's
  `pronunciation` was always right. The check reads them against SudachiPy
  (check script only). Readings made by code were tried and dropped:
  SudachiPy and MeCab with UniDic both read 毎日海で as かい, and their
  dictionaries add over 200 MB. What must carry readings is the
  `pronunciation` and the example sentences (user): a definition or
  collocation without one is accepted, a wrong one isn't.
- Chinese speakers' note: false friends are kanji words written with the
  same characters as a Chinese word whose meaning differs, named as that
  Chinese word; `native_text` never just copies the kanji; their hard part
  is the reading and okurigana, not the meaning. A kanji drawn differently
  from Chinese goes into `confusions` only where learners really miswrite
  it. English speakers' note: katakana loanwords from English whose meaning
  changed, named as the English word.
- Sentence cards: `native_sentence` shows whether the Japanese is polite
  (です/ます) or plain: by its tone where the native language can (您, 请),
  else a short bracket ("(polite)").
- Phrase cards also take grammar patterns that work as a unit (〜てしまう),
  `usage_pattern` saying what they attach to; placeholders `〜に`, `〜を`,
  with （人）/（もの） only where it matters.
- Word cards: an inflected form typed (食べた, 行きます) gets the dictionary
  form's card; `morphology` gives the verb group (五段, 一段, する, 来る) or
  い/な adjective, and a 五段 verb's て and た forms. Kana typed (たべる) gets
  the usual written form, not an issue; rōmaji (taberu) the same, reported
  `corrected`. A kana homophone (はし) follows the context, else the most
  common word, the others in `confusions`. Difficulty is JLPT N5–N1;
  parts of speech keep `english.md`'s labels.
- The recognition card's front stays as it is (word, reading, audio):
  moving the reading to the back needs a new field or note type, since a
  sound tag plays even when hidden; the reverse card already asks for it.
- Highlights are matched without their readings when they miss as written
  (`annotated_phrase`; Claude Haiku wrote them without readings, 47 of 55
  cards unmarked).

Steps: 0) Japanese screens in `compare_prompts.py` (done: kanji without a
reading, readings not in kana, SudachiPy disagreements; field language by
kana and annotations, since both languages write kanji); 1) word (done),
2) phrase (done; OpenAI's bare examples accepted, below), 3) sentence
(done), 30 items each for English and Chinese speakers
(`japanese-{english,chinese}-native*.json`); 4) offered (`LANGUAGE_PAIRS`),
the non-Latin lessons added to the `add-target-language` skill.

Word cards (2026-12-03), `word/prompts/japanese.md` on `english.md`'s
structure. Main provider done (30 × 3 for each native; last runs: no
errors, no kanji without a reading in 184 cards' examples, about 1 in 40
cards with a wrong reading, mostly in a definition). All false friends
found (手紙, 汽車, 新聞, 勉強, 娘, 迷惑; マンション, スマート, クレーム…);
no lemma wrong. Fixed on the way:

- Readings per run of kanji (above): wrong readings in about 1 card in 4
  → 1 in 40. A wording against splitting words ("never change a kanji to
  fit a reading") made the model leave whole examples bare (1% → 15% of
  kanji); dropped. A `Readings:` line in the user message stopped whole
  cards without any reading (about 1 in 12).
- Code: a list item starting with `<` that lost one or both quotes is
  read (DeepSeek, 4 of 118 cards); a reading over kana (`<サイン:さいん>`)
  shows the kana alone.
- Notes: only a katakana loanword (English speakers) or a kanji word
  (Chinese speakers) can be a false friend; invented ones (otona, hash,
  quiet) 8 of 59 → 1 of 30. Inflected input is no input problem (食べた
  reported as `corrected`, 2–3 a round → 0). Kana homophones get a kanji
  lemma (はし stayed kana).

Accepted: Chinese speakers' cards often compare a same-meaning word with
Chinese ("意思相同，不是假朋友，但…"; what follows is mostly true and
sometimes useful; telling the note to leave Chinese out took it from 28
to 20 of 30); はし without context gives both 箸 and 橋 in half the runs
(each card right); definitions above the word's level (no JLPT list to
screen them). Other providers (all items once): OpenAI clean (misses 2 of
4 Chinese false friends); Claude Haiku clean once highlights are matched;
Gemini flash-lite is the weak one: 6–10% of example kanji bare, verb
readings cut short (帰る → かる, 走る → はる, an example with a two-mora
reading didn't help), now and then broken text (週末<週末:しゅうまつ>).
`gemini-3.5-flash` is in between (1–10% bare). `gemini-3.8-flash` (user's
suggestion, all items once) is as clean as DeepSeek: 1 of 439 example
kanji bare, no wrong reading, every false friend, better facts (汽車's
hook names 汽, where DeepSeek keeps writing 気); one nested annotation
(`<子<供:ども>:こども>`) in 60 cards.

Phrase cards (2026-12-03), `phrase/prompts/japanese.md` on `english.md`'s
structure, with the word cards' readings rule and `Readings:` line. Main
provider done (30 × 2, then 30 × 3 for each native; the last round's one
error is now read, below): no example kanji without a reading but 5 in 179
cards, every phrase right (rōmaji and 石の上にも十年 reported `corrected`),
the Chinese speakers' traps all named (薬を食べる, 写真を取る, を会う).
Fixed on the way:

- Code, word cards too: a Japanese highlight equal to the headword was
  dropped, so 87 of 237 phrase examples had nothing marked; now kept.
  Brackets around words without a reading (`<やってしまいました>`, 7 of 120
  cards) were taken for an HTML tag and hid the words; the card drops them
  now. A list's last item missing its closing quote is read (DeepSeek,
  after a Chinese ”).
- Chinese speakers' confusions and hooks written in Japanese, about 28% of
  cards → 12%: a `PHRASE_NOTES` line for this pair. Two prompt wordings
  (Japanese only in the phrases named; kanji don't make a sentence
  Japanese) changed nothing. 傘をさす and 写真を撮る still slip.
- An idiom's literal sense as a second sense (耳が痛い earache, 骨が折れる
  骨折): 6 of 8 cards → 5 of 12, accepted.

Tried and dropped: "a grammar pattern gets 〜 also when typed without it"
made てをやく a pattern (〜てをやく, 3 of 3); a `Readings:` line naming each
field and "also where they repeat the phrase" (OpenAI no better). Accepted:
ことにする typed without 〜 keeps no 〜; kana input reported `corrected`
(てをやく, about 2 in 3); readings missing in about half the definitions and
most associations (allowed, above); an association repeating the phrase
(目を通す); DeepSeek writing an English speaker's 目を通す confusions in
Japanese (3 of 5, once as nonsense); filler confusions (シャワーを洗う,
目を読む). Other providers (all items once): `gemini-3.8-flash` clean (no
example kanji bare, Chinese speakers' notes in Chinese). OpenAI leaves whole
examples without readings on about half its cards (its word cards were
clean), usually the whole sentence, and keeps 石の上にも十年. Accepted
(user, 2026-12-03; re-run that day: 11 of 29 English and 19 of 30 Chinese
speakers' cards with a bare example): the readings are missing, not
wrong. Tried and dropped: a `Readings:` line naming each field, and "every
kanji with its reading" in the schema's example sentence (11 → 13, 19 →
16).
Claude Haiku: some bare examples, Chinese speakers' notes in Japanese 8 of
30, once two JSON answers. Gemini flash-lite: broken readings
(初<初:はじ>めまして, `<和:わけ>`) and 4 JSON errors in 60 cards.

Sentence cards (2026-12-03), `sentence/prompts/japanese.md` on
`english.md`'s structure, with the phrase cards' readings rule, a
`Readings:` line, and `SENTENCE_NOTES` for both natives (the Chinese one
keeps notes in Chinese: no slips, where phrase cards had 28%). Main
provider done (30 × 2, two fix rounds, then 30 × 3 for each native: no
errors but one timeout, input issues all right, はい to a negative
question explained the right way round, the Chinese speakers' traps named:
薬を食べる, を会う, 最近い, 小さいのレストラン). Fixed on the way:

- The sentence changed from what was typed on 10 of 120 cards (kana
  written in kanji, あなた → 私, ここ → 此処 or dropped, 「」 dropped). A
  prompt line fixed most; the rest is put back in code
  (`annotated_as_typed`: the input as typed, with the readings the answer
  gave the same kanji). Rōmaji and 电车 stay as typed too, with the
  correction in the reported typo.
- Polite or plain (user's rule): stated in the system prompt, marked on 4
  of 120 cards; a `Politeness:` line in the user message with the native's
  own marks (`JAPANESE_POLITENESS_MARKS`: (polite)/(plain), （敬体）/
  （简体）; asked for "in the native language", DeepSeek wrote （polite）)
  → 90 of 90 English and 70 of 89 Chinese cards, most others using 请.
- Notes: "the verb goes last" (35 notes) and, for English speakers, "don't
  add 私は" (27) in 120 cards → 12 and 9 in 180: a word-order note only
  where this sentence's order is hard, and the subject left out of the
  English speakers' note.
- Readings: `<お待:ま>たせ` (お inside, 5 times) → 0 with "お and ご stay
  outside"; `<:こ>の` and `<:>` showed a colon, now the kana alone (code).

Accepted: about 2.7 notes per card, some filler and a few wrong, as on
English sentence cards; trivial phrases (駅の近く nearly every run, とても
面白い, この本, 〜匹; two wordings did nothing); stray brackets around kana
(the card drops them). Other providers (all items once): `gemini-3.8-flash`
clean. OpenAI writes few notes (0.5–1.4) and leaves some kanji bare (5–6 of
30 cards; its `毎朝<まいあさ>` style renders). Claude Haiku misses the rōmaji
typo (2 of 2) and leaves some kanji bare (3–4 of 30), once a JSON slip.
Gemini flash-lite: broken readings (`<図:と》《書:しょ>`), bare kanji in 6 of
30 Chinese speakers' cards, one false typo.

A quiet note, only for a Japanese target with `gemini-3.5-flash-lite` as
the text model (Settings → Languages and → Models, wizard too): Japanese
cards come out better with `gemini-3.8-flash`, same key. The rule is
`BETTER_TEXT_MODELS` in `consts.py` (target → weak model → suggested), so
another weak pair is one more line; nothing is switched. The Gemini
preset's default text model is `gemini-3.8-flash` since 2026-12-07
(user): flash-lite also swapped a sentence card's phrase for another
dictionary phrase ("talks down on" → "talk down to someone", 5 of 10;
3.8-flash 0 of 10), and wrong cards mislead a learner more than the
price saves. 3.8-flash has no "minimal" thinking, so it runs at "low".

**Korean speakers learning English** (user, 2026-12-03, first): only
the Korean lines in `NATIVE_NOTES` and `SENTENCE_NOTES` (Hangul loanwords;
word order and yes/no answers as for Japanese), the English prompts
untouched; 15 items per card kind (`english-korean-native*.json`).
Offered since 2026-12-03 after one round (2 runs each, main provider
only, user): Hangul false friends found 9 of 12 times (service, meeting,
notebook, fighting, cunning); phrase cards clean. Leftover: "I left my
mobile in the flat." translates flat as 플랫 and never names the American
words, which is `english.md`'s rule; a Korean-note line about loanwords
fixed the word but turned that card's notes English, so it was dropped.

**Korean, offered since 2026-12-04** (user: a light check, not as thorough
as English or Japanese): for English and Chinese speakers only, as for
Japanese (Simplified checked, Traditional shares its notes); Japanese and
Spanish speakers wait for demand; no monolingual cards; From text stays
off. Hangul is read as written, so no reading annotations: Korean strings
are plain Hangul, hanja only in the memory hook (a Sino-Korean word's
characters, explained in the native language). The old `korean.md` prompts
are rewritten on `japanese.md`'s structure without the readings:

- `pronunciation` is the standard pronunciation in Hangul brackets where it
  differs from the spelling (국물 [궁물]), else null; no romanization or IPA.
  TOPIK1–6 levels. An inflected form or a noun with a particle gets the
  dictionary form's card, no input problem; romanization or hanja typed is
  `corrected`. A 하다 noun is one noun record, `morphology` naming the 하다
  verb; verbs and adjectives give their 해요 present and past, and the
  irregular class first (ㅂ 불규칙). Examples in 해요체.
- Notes: English speakers' false friends are Hangul loanwords from English,
  named as the English word; Chinese speakers' are Chinese words written
  with a Sino-Korean word's hanja (공부 工夫, 애인 爱人, 기차 汽车).
  Sentence cards keep the speech level (합쇼체, 해요체, 반말) by the native
  sentence's tone, no bracket mark.

Checked with 15 items per kind and native (`korean-{english,chinese}-native*.json`),
one run each on the main provider, a fix round, then the full Chinese
phrase set and every set's sentinels once on the other three providers. No
errors; every lemma right; false friends found (미팅, 서비스, 컨닝, 핸들,
爱人, 汽车, 约束, 人事); field languages right on word and sentence cards.
Fixed: hanja hooks for Chinese speakers written in Korean (愛(사랑 애)) →
Chinese. Accepted: DeepSeek writes about 6 of 15 Chinese speakers' phrase
confusions in Korean, also with a `PHRASE_NOTES` line (kept; Gemini,
OpenAI and Haiku 0–1); `pronunciation` sometimes repeats the spelling
([컨닝]) or drops a real change (같이); some invented mistakes in sentence
notes and grammar slips in `usage_pattern` (DeepSeek); romanized input
reported `wrong_language` instead of `corrected` for Chinese speakers (the
card is right either way).

**French (France)**, started 2026-12-04 (user: English and Chinese
speakers only, Simplified checked; Japanese, Korean and Spanish speakers
wait for demand; no monolingual cards), on Spanish's structure, one card
kind at a time, 30 items per kind and native
(`french-{english,chinese}-native*.json`):

- Word cards: `word/prompts/french.md` on `english.md`'s structure, with
  Spanish's decisions (every verb form and participle keeps its own card;
  plurals and feminines go to the dictionary form; gender in `morphology`,
  plus h aspiré, the verb group and "auxiliaire être"; /ʁ/, no stress
  mark; a Quebec, Belgian, Swiss or African word typed keeps its card,
  France's word in `confusions`; 1990 spellings are valid). Main provider
  done (2026-12-04, 30 × 3 for each native, no errors): every lemma right,
  every false friend found (actuellement, librairie, attendre,
  éventuellement) and never the translation. Fixed: a form of two verbs
  (suis) made two verb records, suivre first, and a `several` input
  problem: now être's sense first (4/4), and code keeps one record per
  lemma and part of speech, since media names derive from those two (the
  second's audio replaced the first's); an adjective whose meaning changes
  with its place (propre, cher) gets a `confusions` item saying how (0/4
  → 6/6); a vulgar sense is marked "(vulgaire)" and the polite one of
  baiser uses set phrases (baiser la main) instead of "il baise sa femme
  sur la joue"; English speakers' confusions in French (DeepSeek 5 of 90,
  OpenAI 9 of 30 → 1 of 60, 4 of 30) with a line in their note. Accepted:
  invented false friends on English speakers' cards (fait/feat,
  plage/plague, cher/cheer), as for Spanish; "baiser son fils sur le
  front" (literary, not vulgar). Other providers (all items once): Gemini
  and Haiku write syllable dots in the IPA and each once put eventually in
  éventuellement's translation; Gemini once sent `[]` before its answer
  (JSON error); Haiku keeps some plurals (heureuses, journaux, jeux) as
  the lemma, as for Spanish, and split suis into suivre and être cards.
- Phrase cards: `phrase/prompts/french.md` on Spanish's (quelqu'un,
  quelque chose, + infinitif; definitions start with an infinitive); the
  English speakers' field-language line from the word cards carried over
  into `PHRASE_NOTES` up front. Main provider done after one round
  (2026-12-04, 30 × 2 for each native, no errors, nothing to fix): every
  phrase right (tout a fait reported `corrected`; faire du pouce kept,
  France's faire du stop in `confusions`, no input problem), the Chinese
  speakers' traps named (manger un médicament, demander une question,
  être froid, donner une main) and the English calques (faire une
  décision, prendre un examen). Accepted: some filler confusions (donner
  un coup de pied) and small wrong facts in usage notes. Other providers
  (all items once): Haiku clean; OpenAI writes 2–3 of 30 cards'
  confusions in French; Gemini one JSON slip in 60 cards.
- Sentence cards: `sentence/prompts/french.md` on Spanish's
  (`native_sentence` keeps the passé composé or imparfait and tu or vous;
  notes cover agreement, articles, être or avoir, mood, pronoun placement;
  a Quebec, Belgian, Swiss or African word stays, France's in a note), and
  `SENTENCE_NOTES` for both natives (the English one keeps notes in
  English, as on word cards). Main provider done (2026-12-04, 30 × 2, one
  fix round, then 30 × 3 for each native: no errors, every input problem
  right, Quebec words never reported). Fixed a little: Japanese's
  "a word order this sentence makes hard" wording (word-order notes 0.70
  → 0.61 per Chinese speaker's card) and no time, frequency or place
  phrases (0.20 → 0.14 and 0.28 → 0.22 per card). Accepted, as for
  Spanish: 2.5–2.8 notes per card, some filler and a few wrong (a past
  participle "agreeing" with a following object); Quebec words still in
  `phrases` on about 1 in 15 Chinese speakers' cards. Other providers (all
  items once): no field-language slips; OpenAI and Gemini write few notes
  (0.3–1.3); "Merci pour ton aide. À quelle heure ouvre le musée ?" kept
  as one sentence on 5 of 6 cards; Haiku once reports the Quebec sentence
  as `wrong_language`.
- **Offered since 2026-12-04**: French for English and Chinese speakers
  (`LANGUAGE_PAIRS`). From text stays off until a French sort prompt is
  checked (`READING_TARGETS`).

**German (Germany)**, started 2026-12-06 (user: English and Chinese
speakers only, Simplified checked; no monolingual cards), on French's
structure, one card kind at a time, 30 items per kind and native
(`german-{english,chinese}-native*.json`). Decided with the user: nouns
with their article and plural in `morphology` and capitalized (a noun typed
in lower case is no problem, ss for ß is `corrected`); a separable verb typed
apart (fängt an) gets the infinitive's card; the case a verb, adjective or
preposition takes, and its preposition, goes in `morphology` (words) or
`usage_pattern` (phrases); an Austrian or Swiss word typed keeps its card,
Germany's word in `confusions` and no input problem; sentence notes put word
order first (verb second, verb last in a subordinate clause, the participle
or separable prefix at the end).

- Word cards: `word/prompts/german.md`. Main provider done (2026-12-06,
  30 × 2, one fix round, then 30 × 3 for each native, no errors): every
  lemma right, every false friend found (bekommen, Gift, also, eventuell),
  every inflected form on its own card (ging, geblieben, nimmt, arbeitete),
  fängt an on anfangen. Fixed: invented false friends on English speakers'
  cards (about 15 of 60 → 0–1 per round: "most look-alikes share meaning and
  origin"), comparatives back to the base (wärmer → warm), inflected forms
  and split verbs no longer `corrected` or `several`, regular verbs no
  longer "unregelmäßig", two plurals for two senses (Bank). Accepted: Jänner
  still reported (`corrected` or `wrong_language`, 6 of 6 even after two
  wordings), schon with a second record for schön (9 of 11), definitions
  and translations of different length on a few cards (anfangen, Mädchen,
  trotzdem: a second wording of one sense after "; "; a rule against it cut
  them from 10 to 7 of 18 Chinese speakers' cards), an obsolete sense of geil,
  nimmt's confusions in German once. Other providers (all items once):
  Gemini reports inflected forms as `corrected` and wrote 2 JSON slips in 60
  cards; OpenAI writes hardly any memory hooks and leaves fängt an as the
  lemma; Haiku turns ging and nimmt into their infinitives, reports
  participles as `several` and misses highlights most.
- Phrase cards: `phrase/prompts/german.md` (placeholders jemand, jemanden,
  jemandem, etwas; a separable verb joined; `PHRASE_NOTES` for both
  natives). Main provider done (2026-12-06, 30 × 2, one fix round, 30 × 3, no
  errors): every phrase right, Jause kept as typed, the English speakers'
  and Chinese speakers' traps named (eine Entscheidung machen, mir ist kalt,
  Hunger haben). Fixed: phrase typed with ss for ß now `corrected` and written
  with capitals (6 of 6), Chinese speakers' `usage_pattern` in Chinese
  (7 of 60 → 0 of 90). Accepted: invented confusions and a few wrong facts
  (nicht auf den Mund gefallen sein, Korb geben's origin); about a third of
  cards without a memory hook. Other providers: Gemini 3 JSON slips in 60
  and lower-case phrases; OpenAI's Chinese speakers' confusions in German
  (6 of 30); Haiku's English speakers' `usage_pattern` in English (7 of 30)
  and many highlights missing.
- Sentence cards: `sentence/prompts/german.md`, `SENTENCE_NOTES` for both
  natives. Main provider done (2026-12-06, 30 × 2, one fix round, 30 × 3, no
  errors): every input problem right, Austrian words kept. Fixed: a wrong
  Perfekt auxiliary is a `typo` (0 of 4 → 6 of 6), Austrian words get their
  own note (Chinese speakers 0 of 2 → 3 of 3, English speakers 1 of 3 → 5 of 5
  after the same line), fewer chunks that are a single word or an article
  with a noun (not gone: sehr interessant, ein Geschenk, einkaufen). Accepted:
  2.5–2.7 notes per card, some filler and a few wrong ("von dem Bahnhof"
  corrected). Other providers: OpenAI and Gemini write 0.8–1.1 notes; Haiku
  reports Austrian words as `typo` and misses the two-sentence input; OpenAI
  misses it too; Gemini one JSON slip in 60 and one false `typo`.
- **Offered since 2026-12-06**: German for English and Chinese speakers
  (`LANGUAGE_PAIRS`). From text stays off until a German sort prompt is
  checked (`READING_TARGETS`).

**Chinese (Simplified), offered since 2026-12-06** (user): for English and
Korean speakers; Spanish, Japanese and monolingual cards wait for demand;
From text stays off. Not Latin-script, so as for Japanese the
`add-target-language` skill covers checking and offering but not the script
work. The old `chinese.md` prompts are rewritten on `english.md`'s
structure, Korean's non-Latin choices kept (plain characters, no `<…>`).
Decided (user, 2026-12-06):

- Pinyin only on what is being learned: a word's `pronunciation` holds its
  pinyin with tone marks (`yínháng`, citation tones: 一 yī, 不 bù, no
  sandhi; neutral tone unmarked). A phrase has no `pronunciation` field (a
  new one would force a full sync), so its pinyin opens `usage_pattern`
  (`duì …… gǎn xìngqù · …`). Definitions, examples, notes and sentence
  cards are plain characters; Chinese is no longer in
  `RUBY_ANNOTATION_LANGUAGES`. Unlike Japanese kanji, a Chinese character
  mostly has one reading, so readings in the examples would mostly repeat
  what the learner already sees.
- Simplified only (mainland Putonghua words and readings); Traditional
  waits for demand (the old prompts wrote Taiwan words for it). Input in
  pinyin or Traditional characters is `corrected` (words, phrases) or a
  `typo` (sentences).
- A character read two ways is two words: one card, for the reading the
  context means or learners meet first, the other reading in `confusions`.
  DeepSeek made a second record for the other reading whatever the prompt
  said (行 háng, 地道 dìdào: 6 of 6 after two wordings), so code keeps only
  records read as the first one (`one_reading`, as for French suis).
- Notes: English speakers' mistakes come from one English word for several
  Chinese ones and from measure words (few false friends); Korean speakers'
  false friends are Sino-Korean words with the same hanja (애인 爱人, 기차
  汽车, 신문 新闻, 소심 小心, 고소 告诉). Sentence notes put word order first;
  a negative question is answered by agreeing with it (对 = it didn't
  happen).

Checked with 30 items per kind for English speakers and 15 for Korean
speakers (`chinese-{english,korean}-native*.json`), on the main provider
(first round 2 runs, one or two fix rounds, last round 3 runs), then every
item once on the other three. No errors in the last rounds; every lemma and
reading right (pypinyin disagrees only on neutral tones and polyphones,
where the model was right).

- Word cards. Fixed: the second-reading record (above); 两 now a number.
  Accepted: 吃了 reported `corrected` (2 of 3, English speakers only, after
  two wordings; the card is right); single-character words defined with a
  compound holding them (打电话 for 打, about 1 in 10); invented character
  parts in a hook (犹豫: "both characters contain 犭", 3 of 3); highlights
  not contiguous in their sentence (about 1 in 9); Korean speakers' filler
  false friends (행 行, 학습 学习, about 1 in 5). A line saying a rarer or
  narrower Sino-Korean word is no false friend cut the real ones (10 of 10 →
  8 of 15) and was dropped; reruns of both prompts miss about 3 of 15
  (新闻, 放心, 小心). Other providers: Gemini broke the key after
  `"morphology": null` the same way 3 times (a narrow repair in
  `loads_model_json`) and wrote 4 of 30 English speakers' hooks in Chinese;
  OpenAI wrote 6 of 30 English speakers' confusions in Chinese and almost no
  Korean false friends; Haiku once wrote a definition in Korean and kept 看看.
- Phrase cards: placeholders "……", 某人, 某事; grammar patterns
  (一……就……) and 成语 as cards; `PHRASE_NOTES` for both natives. Fixed: a
  Korean speaker's `usage_pattern` in Korean (1 of 24 → 0 of 45); invented
  origins (加油, 吃醋) now images for English speakers. Accepted: lists of
  grammar roles in `usage_pattern` (谓语、定语; about a quarter of cards
  after two wordings), pinyin word spacing not always the same (yīlù
  píng'ān, yī lù píng ān), Korean speakers' 吃醋 story garbled, few English
  calques named. Other providers: Haiku writes the usage note after the
  pinyin in the native language (8 of 30, 4 of 15); Gemini and OpenAI clean
  but for a slip or two.
- Sentence cards: `SENTENCE_NOTES` for both natives, no pinyin. Fixed: a
  sentence in Traditional characters reported as a `typo` (0 of 2 → 3 of 3,
  chunks in Simplified). Accepted, as for French and German: 2.3–2.5 notes
  per card, some filler and a few wrong ("带伞 needs 一把伞"); trivial
  chunks (很累, 吃饭, 半个小时) after one wording. Other providers: OpenAI
  and Gemini write few notes (0.1–1.3); Haiku once reports the pinyin
  sentence as `wrong_language` and once misses the Traditional one; Gemini
  one JSON slip in 45.

**Spanish (Latin America)**, rebuilt from the English prompts, one card
kind at a time (word → phrase → sentence), each kind checked for English,
Chinese, Japanese and Korean speakers (item sets 30, 30, 15, 15):

- Native-language notes are per target language now (`NATIVE_NOTES` and
  `SENTENCE_NOTES` map target → native → note): the English ones compare
  with English and were moved unchanged.
- Word cards: `word/prompts/spanish.md` rewritten on `english.md`'s
  structure; the 2026-11-30 Spanish decisions kept (every verb form keeps
  its own card, nouns give their gender, phonemic /s/ IPA); the English
  speaker's false-friend example left the shared prompt. Main provider
  done (2026-12-03, 30/30/15 items × 3, no errors). Fixed: highlights as
  written in the sentence (about 45% → 1–6%: models wrote the dictionary
  form, so nothing was highlighted); a spelling that is also a form of an
  everyday verb gets the verb form's card first (dije, 0/6 → 3/3; cocina
  still the noun); ser/estar in its own sentence (listo 0/2 → 3/3); the
  Japanese note names the katakana word, never the English one (false
  friends missed 7/8 → 2/12). Tried and dropped: "most Spanish words have
  none" in the English speaker's note (filler moved, real false friends
  unchanged). Accepted: filler false friends (bajo/bass, pan "no
  confusion", invented katakana); about 1 in 8 English speakers' cards
  explains two Spanish words in Spanish (as with the old prompt); [β ð ɣ]
  in some IPA. Other providers (all items once): Gemini and OpenAI as
  the main one (OpenAI often leaves a Japanese false friend out). Claude
  Haiku followed a good record with a nearly empty one (2 of 30), now
  dropped in code; it keeps a plural as the lemma (about half its plurals;
  the card is otherwise right): a stricter rule didn't help, accepted.
- Korean speakers added (user, 2026-12-03; Korean isn't a native language
  for English yet): note on Hangul loanwords, list mark ', ', 15 items.
  Word cards accepted after one round (2 runs): Hangul false friends
  found about half the time and otherwise left out; librería compared with
  English library instead (라이브러리 isn't everyday Korean); the ropa item
  is weak (no learner mixes it up with 로프).
- Word cards done for all four (pairs still closed until phrase and
  sentence cards pass).
- Phrase cards: `phrase/prompts/spanish.md` on `english.md`'s structure
  (dictionary form with "se", "a alguien", "+ infinitivo"; definitions
  start with an infinitive); the phrase generator now names each field's
  language in the user message, as word cards do (English phrase
  sentinels unchanged). Main provider done (2026-12-03, 30/30/15/15 × 3,
  no errors); Chinese, Japanese and Korean speakers' cards clean. Fixed:
  usage notes no longer call a verb pronominal when it isn't (13 → 0–1).
  Tried and dropped: a stricter field-language rule and a stricter
  regional rule (no change), allowing regional differences "you are
  sure of" (filler: "also used in Spain, no difference"). Accepted, main
  provider only (Gemini, OpenAI, Haiku: 0–1 of 30): on English speakers'
  cards a third of confusions comparing two Spanish phrases are written
  in Spanish, and a quarter add a Spain/Latin America note. Gemini put a
  confusion in an object and wrote one\'s: both now read in code.
- Sentence cards: `sentence/prompts/spanish.md` on `english.md`'s
  structure (native_sentence keeps the preterite or imperfect and tú or
  usted; notes cover agreement, ser/estar, mood and pronoun placement;
  Spain's words kept, the Latin American ones in a note); the sentence
  generator names each field's language too (English sentence sentinels
  unchanged); `SENTENCE_NOTES` for the four natives. Main provider done
  (2026-12-03, 30/30/15/15 × 3, no errors but one timeout; input issues
  all right). Fixed: Japanese and Korean notes say はい/네 means it didn't
  happen, where Spanish says no (a Japanese card had the answers the wrong
  way round); an object pronoun isn't part of a phrase's verb (prestarse
  for "me prestaste", 4/6 → 0). Accepted, as on English sentence cards:
  2.3–2.9 notes per card, some filler; a few time phrases and Spain's
  words (vosotros item) in `phrases`. Other providers (all items once):
  no field-language slips; Haiku misses the gustar typo and reports
  vosotros as a mistake (3 of 4 each), OpenAI and Haiku sometimes keep
  two sentences as one, OpenAI writes few notes (0.1–0.5).
- **Offered since 2026-12-03**: Spanish for English, Chinese, Japanese and
  Korean speakers (`LANGUAGE_PAIRS`).
- **From text since 2026-12-04** (`READING_TARGETS`): one sort prompt per
  target (`reading/prompts/english.md`, unchanged, and `spanish.md` with
  Spanish examples and alguien/algo/hacer algo slots). Item set
  `reading-sort-spanish-english.json` (22 sentences, 45 marks), 3 runs per
  provider. On the English prompt every provider freed a tapped "me" in
  "no me acuerdo" to a bare "me" without a gloss, and DeepSeek, Gemini and
  Haiku left about 10 items per run on a bare preposition (acordarse de,
  tener que) and split llover a cántaros. Fixed: `settle` ignores accents
  ("olvidársele" holds "olvidar") and lets a pronominal verb hold a tapped
  reflexive pronoun (`REFLEXIVE_PRONOUNS`). Now DeepSeek 143/144 (Chinese
  gloss 144/144), Gemini 143, OpenAI 144, Haiku 144 items but 5 empty
  glosses (llamar put in volver a hacer algo, then freed); accepted. The
  English set gives the same items under the old and new `settle`.
- The steps are written down for the next Latin-script target in the
  `add-target-language` skill.

### 2. Photos of text for sentence cards and From text

Decided 2026-12-09 (user), in progress: [Photos of Text](plans/photo-text.md).
Camera and picture icons beside Generate (a screenshot comes from the
picture one; no photo library permission either way), the photo stays in
view, reading starts at once; sentence mode for every target (pick
sentences from the page), From text for English and Spanish.

### 3. Photos of STEM questions

Decided 2026-12-09 (user), after 2: [Photos of STEM Questions](plans/photo-stem.md).
The same camera and picture icons, not automatic (a photo often needs a
line of text), and the model may refuse a photo it can't use. Built and
checked 2026-12-09 (icons, refusal with Back to the photo, and real-model
photo checks across all four vision providers).

### 4. One-key presets for mainland China: Bailian and Volcengine

Decided 2026-12-10 (user); Bailian shipped in 1.4.10 (2026-12-11); Volcengine Ark plus Doubao Speech shipped in 1.4.12 (2026-12-13). Gemini, OpenAI and Claude can't be
reached from mainland China, so add two presets in `model_presets.py`, each
filling every route it can from one key (the frontend lists presets from
the backend):

- **Bailian** (Alibaba Cloud Model Studio, Beijing region,
  `dashscope.aliyuncs.com`): text through the OpenAI-compatible
  `compatible-mode/v1`, images through LiteLLM's `dashscope/` image
  provider (its default base is the Singapore region, so pass the Beijing
  one), speech through DashScope's native API. LiteLLM has no speech
  transformation for it, so it needs a speech service like
  `GeminiSpeechService`.
- **Volcengine** (decided 2026-12-13, user): two presets, since an Ark key
  doesn't work for speech. 火山方舟 (`volcengine`, Ark pay-as-you-go,
  `ark.cn-beijing.volces.com/api/v3`) makes text through LiteLLM's
  `volcengine/` provider (which drops `reasoning_effort`, so it goes in the
  body) and pictures through Ark's `images/generations` (`b64_json`,
  `1024x1024`, the smallest Seedream draws, no watermark). 豆包语音
  (`doubao_speech`, speech only, its own key from the speech console)
  speaks through `openspeech.bytedance.com/api/v3/tts/unidirectional`
  (`X-Api-Key`, `X-Api-Resource-Id: seed-tts-2.0`), a native voice per
  target language; the English voices (Dacey, Tim) sound American only with
  the instruction "Speak in a General American accent." (checked by
  ear). Doubao TTS 3.0 (`voice.cn-beijing.volces.com`, `language_code`,
  100+ languages) answered "resource not granted" even with the service
  turned on; left for later. Ark's Agent Plan
  (`…/api/plan/v3`, speech at `…/api/v3/plan/tts/unidirectional`) limits
  its text models to AI coding tools, but its picture and speech models
  may be called through the API: since 2026-12-19 it is a provider of its
  own (`volcengine_plan`) for pictures and speech only. Its key can't list
  models, so the picture check sends an empty prompt (Ark refuses the
  prompt only after accepting the key and model; nothing is drawn).
- **Recommended**: with the UI in Simplified Chinese, Bailian is listed
  first and recommended (one key covers all three routes), then Volcengine.
  Every other UI language keeps Gemini. `Preset.recommended` is one flag
  today, so it needs to depend on the language.
- **Text checks**: the two text models join the tested providers once each
  card type has had one 10 × 1 run (`card-text-check`; 10 items, not the
  usual 30, decided 2026-12-11), plus an image and speech smoke test.
  Bailian done 2026-12-11 (`qwen3.8-flash`, DeepSeek on the same 10 items
  for comparison): no errors on word, phrase and sentence cards. Chinese
  STEM cards broke the JSON in 14 of 83 (ASCII quotes used as Chinese ones,
  unescaped, `把"记住"了`); `loads_model_json` now turns those into “ ”, and
  the 15 broken answers of both rounds all parse. Accepted weaker than
  DeepSeek: sentence notes (one contradicts itself about dropping `that`;
  "must go at the end" overstated), a phrase card's examples drifting to
  another sense (`turn down` the music, `make up` an excuse), a muddled
  confusion (`actually`), fewer memory hooks, an English STEM question
  answered in Chinese (1 of 15), `$…$` math on a few STEM cards.
  Volcengine Ark done 2026-12-13 (`deepseek-v4-1-flash-261017` through the
  Agent Plan endpoint, DeepSeek's own API on the same word, phrase and
  sentence items): no errors in 30 language cards or 83 Knowledge cards,
  and close to DeepSeek, as the same model should be. Seen once each:
  `present` says *present* is more formal than *gift* (DeepSeek has it the
  right way round), a muddled `turn up` confusion, an overstated "say
  Could you, not Can you", a `cases` line break written `\[4pt]` (MathJax
  reads `\[` as display math), and 3 of 83 Chinese Knowledge cards with an
  English picture description.
- Bailian models, decided 2026-12-11 after a smoke test with a
  pay-as-you-go key (Beijing prices): text `qwen3.8-flash` (0.8 / 2.7 元
  per 1M tokens in / out; DeepSeek on Bailian costs the same as DeepSeek's
  own, which is 2–3× the output price); images `qwen-image-3.0` (0.18 元,
  showed "hesitate" more clearly than `z-image-turbo` at 0.1 元); speech
  `qwen-audio-3.1-tts-flash` (about 12 output tokens per second, about
  0.0005 元 per 3-second sentence; `qwen3-tts-flash` costs about 8× more).
  English speaks in the American voices (the British ones are 4 of 15),
  Spanish in the Mexican one. The public host `dashscope.aliyuncs.com`
  serves all three routes with a key from any workspace. Token Plan and
  Coding Plan keys (`sk-sp-…`) don't work: their terms forbid calls from an
  app.
- Volcengine models, decided 2026-12-13 (user): text
  `deepseek-v4-1-flash-261017` (the DeepSeek model, which reads pictures;
  `deepseek-v4-flash` describes a picture it can't see), images
  `doubao-seedream-5-0-flash-260915` (about 11 s; 5.0-pro takes 55 s, 5.5
  writes signposts into the picture), speech `seed-tts-2.0`. On the Agent
  Plan a picture cost about 100+ AFP and text almost nothing; Ark's
  pay-as-you-go prices weren't checked.
- Compatibility: save the profiles so older installs still read them (as
  DeepSeek is saved: `CUSTOM_VENDOR` plus the base URL, or a new vendor that
  an older release ignores without breaking); see the compatibility rules.
  Add both presets to the README configuration.

### 5. Choose the senses before a word or phrase card is made

Decided 2026-12-11 (user). A word typed on its own gets up to two parts of
speech with up to three senses each, all saved together; the recall card's
front then asks for "梦; 梦想" at once, and the examples and picture follow
only the first sense. On the Generate page, a word or phrase typed without
a context sentence now goes in two steps:

1. **List the senses** (one short call): parts of speech and senses, a
   short gloss each, the ones a card would cover without asking checked.
   One sense: the card is made at once, as before.
2. **Choose, then make**: the row waits as "Choose senses" (others keep
   generating); Generate makes one note per checked part of speech with
   exactly the checked senses (examples, picture, collocations follow
   them). A made card can go back to the list (Change senses) and be made
   again. No box for a sense the list missed: the list is the model's,
   until missing senses turn out to matter (the API already takes a gloss
   without a part of speech).

Why before and not after: narrowing a made card throws away its picture
and audio, the most expensive part; listing costs a few hundred tokens.
Kept as they were: words and phrases picked from a text or photo (the
sentence already fixes the sense), and the CLI (one call, the model's
senses; a `--sense` option may follow). No new note field, template or
note identity (lemma + part of speech): two senses of one part of speech
stay one note. A row still choosing isn't a draft, so a reload loses it.
If most words end up generated with the defaults unchanged, revisit when
the list should stop the row.

Released in 1.4.11 (2026-12-12). Spot-checked on DeepSeek (`api.commandcode.ai`):
14 lists (Chinese, Japanese and English speakers; a typo read as the word
meant, two words given no list) and 5 cards from chosen senses, which kept
to them (examples, picture, collocations). Still to do: a `card-text-check`
round with chosen senses, and on the other providers. Seen in passing, on
the usual prompt too: DeepSeek's example highlights often take in the
words around the queried one ("runs five kilometers", "every morning").

### 6. STEM becomes Knowledge (知识)

Decided 2026-12-12 (user); built the same day, not released. The ask was a
"quick note" card (the user's question on the front, the model's answer on
the back) for questions that aren't really STEM but read like a STEM
concept: an English grammar point, "why…", an idea outside science. STEM
Concept already is that card; what kept those questions out was the name
"STEM" and the prompts' STEM-only scope. So no fifth "quick note" type (it
would overlap Concept, blur Auto's choice and add a prompt to check);
instead:

- **What the learner sees is renamed** (user): "Knowledge" / "知识" in every
  UI language, the card's eyebrow (a `[[t:knowledge]]` label, reaching
  existing cards with the next Note types update), READMEs, docs and the CLI
  skill (`references/knowledge.md`). The deck is `<root>::Knowledge`: while
  only `<root>::STEM` exists, Built-in Anki renames it (cards, scheduling
  and options stay, no full sync); AnkiConnect can't rename a deck, so with
  Anki Desktop cards keep going into `::STEM` until the learner renames it
  in Anki (`knowledge_deck` in `stem/collection.py`). An older CLI's
  `AINote::STEM` strays are gathered into `::Knowledge`. The CLI command is
  `knowledge`, `stem` a hidden alias; the guide's section keeps its `#stem`
  anchor. Unseen names stay: `--json` and jsonl `"stem"`, code identifiers.
- **Note type names stay** `AINote STEM *` (user): notes are found by note
  type name, so after a rename an older install on the same collection
  would create a second set, which only a manual Change Note Type (full
  sync) merges.
- **Prompts widened**: `_system.md` keeps a question's own language for the
  words and examples it is about (Chinese prose, English examples), and its
  tag examples leave STEM; the request no longer says "STEM". The four
  types stay: they are card shapes, not subjects. The front stays a recall
  question, one point per card.
- **A word or phrase to learn points to its card**: with Auto, the
  classifier (`_classify.md`, plus `_language_item.md` with the target
  language) also returns `language_item`; the knowledge card is still made,
  and the row offers "Make a word card for …" (input issue `word_card` /
  `phrase_card`, web only; the CLI skill tells agents to use `word`/`phrase`
  for these). A grammar question stays a knowledge card, a light stand-in
  for the deferred [grammar cards](plans/deferred-card-types.md#grammar-cards).
- **Gemini echo repaired**: Gemini sometimes opened a card with the
  schema's `"additionalProperties": false` (3 in 36 cards); the key is now
  dropped like other empty stray keys.

Checked with `stem-general.json` (30 Auto items: grammar, law, economics,
history, medicine, everyday know-how, words and phrases to learn). DeepSeek
first round on the old prompts: no errors, types right, grammar already
Chinese with English examples, but every word or phrase became a concept
card. New prompts, DeepSeek 30 × 3: no errors, the word/phrase card offered
15/15 and never wrongly (also 0 on the 21 `stem-auto` items), type 59/60;
STEM sentinels and `stem-auto` unchanged. Gemini, OpenAI, Haiku 30 × 1 and
Bailian 10 × 1: offers right on all; errors were the Gemini echo (fixed) and
one Bailian JSON quote slip (known).

Open, for the user to decide:

- **Facts the model gets wrong with confidence**: the 个税汇算 card muddles
  the exemption rule (12万 *or* 400 元 read as *and*), and the meat-resting
  card states the "juices redistribute" myth as fact. A "say when you're not
  sure" line wouldn't catch either (the model was sure). The card type guide
  now says to check rules that change by year or country against the
  source.
- **Medicine and law**: kept in; the medicine card gave no doses.
- Two-question fronts ("X 是什么？它有哪些……", about 1 in 6 cards) and a
  single tag now and then: as before on STEM cards.
- README images still show "STEM": `device-stem.png` and `device-*-zh.png`
  are the user's AnkiMobile shots; `stem-follow-up*.png` may need a
  recapture (`readme-media`).

## Small follow-ups

Unscheduled; each can ship on its own.

### Keep what's typed across a reload (2026-12-09)

A made card survives a reload (the server keeps unsaved drafts), what's
typed doesn't (`Drafts` lives in the page). Since a word, phrase or
sentence is one Enter each, little is at risk there; a long STEM question
or a pasted text for From text is lost whole. Likely way: keep the input
in browser storage per kind, cleared when it's sent.

### Part of speech on the recall card's front (2026-12-04)

The word card's recall card (`reverse_front.html`) shows only the native
meaning and the target language, so 借 or 安静 doesn't say whether the
learner should produce a verb, a noun or an adjective. Asked for (user,
2026-12-04), with transitivity (vt/vi) as a possible second step.

1. **Part of speech on the front**: the `part_of_speech` field is there on
   every note, so this is a template change (no new field, no full sync;
   existing cards show it once the templates are updated). Show it in the
   native language, like the card labels: the stored value is the
   prompt's English word (noun, verb, phrasal verb; Japanese particle), so
   it needs a label per value and native language, raw value as fallback.
   The back's pill (`reverse_back.html`) shows the raw English today; same
   change.
2. **Transitivity, later and per target** (not decided): it belongs to a
   sense, not a word (open, run are both), so the model has to judge it
   for the meaning on the front, which needs a prompt change and a card
   text check per target. It matters most for Japanese (自動詞/他動詞 pairs
   such as 開く/開ける) and Spanish (pronominal verbs), less for English,
   where the example sentence already shows it. Never inside
   `part_of_speech`: lemma + part of speech find the note to update and
   name its media, so "verb (vt)" would duplicate every regenerated verb.
   A new field is allowed (add-only) but forces a full AnkiWeb sync.

### Card type guide (2026-12-03)

The guide is written (2026-12-03, English and Simplified Chinese; other
READMEs link the English one): `docs/card-types.md`,
`docs/card-types.zh-CN.md`, one section per card type with a fixed anchor
(`#word`, `#phrase`, `#sentence`, `#from-text`, `#stem`) shared by both. A
change to a card type's input or fields updates both.

Still to do, the link in the app (user): the Generate page's preview pane
links to the section of the card type on view, quietly, without drawing the
eye from the card. Tried and taken out the same day: a link to the guide on
GitHub at the end of the preview's title line (13px mono, `--muted`, accent
only on hover; it looked right). Against it: it needs GitHub to be
reachable (slow or blocked for some users), and `main` can describe a newer
version than the one installed. A file link can't work either, since the
app is served over HTTP. Likely way: ship the guide in the wheel and show
it inside the app (a `/guide#word` page or a panel), so it works offline
and matches the installed version; that needs Markdown rendered in the
frontend or by the server.

### STEM follow-up keeps the question (2026-12-05)

The READMEs and `docs/card-types.md` promise that *"How would I come up
with this myself?"* with **Rewrite** gives a companion card on deriving the
method. With `gemini-4-hydrogen` (README capture, same type, Trapping Rain
Water) the rewritten card kept the original question in 3 of 4 runs and
only reworded the overview. Likely cause: the rewrite request ends with
"Keep whatever the instruction doesn't ask to change"
(`stem/generator.py`, `_rewrite_request`), and a question doesn't ask to
change the front. Not measured on the four tested providers yet. A fix is a
prompt change, so it needs a STEM rewrite item set and a card text check;
or the READMEs promise less.

### Token usage statistics

Kept for later (user, 2026-12-01); approach not decided: what to count (per
card, per batch, per provider), where to show it (web app, CLI `--json`,
logs), whether to estimate cost (LiteLLM's model table has prices, cached
reads included). Every text call already logs `Text usage: model=… prompt=…
cached=… completion=…` at DEBUG (`services/ai.py`).

Prompt caching, measured 2026-11-30: cards are one request per item with the
fixed system prompt first, so a batch shares a prefix, and the repeated
system prompt is most of the tokens (1.3–2.2k prompt against 240–600
completion). DeepSeek and OpenAI cache it without being asked; Claude Haiku
only with `cache_control`, which the app sends (d5bf632); Gemini flash-lite
caches nothing at this size.

### Structured output (research first)

Last in line (user, 2026-12-01): research, then decide whether to do it at
all. STEM answers pass through four repairs that guess at a model's slips (a
lone backslash kept, an empty key the type lacks dropped, a formula's own
delimiters removed, doubled backslashes halved); each guess can someday
rewrite a right answer (user: "this smells"). The likely root is that models
escape JSON by hand (`_system.md`: "Escape all LaTeX backslashes twice"),
which Gemini and Haiku over-apply. To find out: which tested providers honour
a JSON schema through LiteLLM and with what limits (OpenAI strict mode wants
every field required; Gemini and Anthropic take part of JSON Schema), with
thinking on, on custom endpoints (LiteLLM lists none for the DeepSeek test
model); and whether rewording the escape line alone does as well. Any change
re-runs the STEM checks on the four providers.

## Waiting for demand

Designed or discussed; built only once users ask.

- **Grammar cards** (2026-11-25): sentence cards already explain grammar in
  context, and models are least reliable on these fields while learners
  can't catch the errors. [Design](plans/deferred-card-types.md#grammar-cards).
- **Scene cards with image occlusion** (2026-11-25): little better than making
  the note in Anki. [Findings](plans/deferred-card-types.md#scene-cards-with-image-occlusion).
- **CLI cards into the web app's review queue** ("review later"): the agent
  collects, the user approves, instead of straight to Anki.
- **A built-in password** for the web app. Until then, a reverse proxy that
  asks for a login.
- **British English and Spain's Spanish** (2026-11-30): "English" is American
  and "Spanish" Latin American, in text and audio (`VARIETIES` in
  `consts.py`, [plan](plans/language-varieties.md)). If asked for, each
  becomes a target language of its own (like Chinese Simplified and
  Traditional), not a prompt parameter; saved values keep their meaning.
  Spain's Spanish needs its own prompt (vosotros, /θ/, regional words).
- **Keep template edits made in Anki** (2026-11-25): today every run rewrites
  the card templates. Possible approach: a version marker in each default
  template plus hashes of past defaults, so only unedited templates update.
- **Redraw a word card's picture** (2026-12-01): today only Regenerate remakes
  it, with the text and audio. Possible shape: the edit form shows the
  picture description (kept on the draft, not the note), a changed one
  redraws only the picture, plus "another one". Check the compatibility
  rules if the edit route starts sending `image_prompt`.
- **STEM photo gaps** (2026-12-02, from the photo smoke test): a figure
  problem's card says "如图" with no figure on it (idea: save the photo on
  the card, shrunk, only when the problem needs its figure); a wrong answer
  in the photo is ignored (idea: where the learner went wrong as a line of
  text on the card).
- **Per-field rewrite on STEM cards**: only if users keep wanting to change
  one field rather than the whole card.
- **Better STEM diagram geometry** (2026-12-03): the image model still draws
  some figures wrong (a tilted bisector, the normal force pointing the wrong
  way, a circuit wire with a gap, nested bell curves), and a thin description
  draws wrong (Gemini text left out a right angle). Not tried: a stronger
  image model for geometry; plots drawn by code instead of an image model.

## Dropped or out of scope

- **Custom card types** and **extra instructions per card type** (dropped
  2026-12-01, user): fixed card types are part of the product; a type or an
  instruction nobody checked on real models can't be held to the same
  quality. Kept for the record: [custom card types](plans/custom-card-types.md).
- **Editing the built-in card types in the app** (templates, CSS, prompts;
  dropped 2026-11-25): an editor, preview and "newer default" tracking add a
  lot of product. Scoping notes: commit 918cbe6.
- **Measuring with real models** as its own task (2026-12-01): the card text
  checks already watch the output and `input_issues` on each prompt change.
- **Rendering polish** (2026-12-01): `<details>` for derivations, shared
  MathJax macros, a `common_mistakes` callout. Nobody asked; STEM cards are
  kept short instead.
- **Fix with AI inside the live editor** (2026-11-26): the preview's Fix and
  Rewrite with AI already cover a model's mistakes.
- **Comparison card type** (2026-11-25).
- **A downloadable sample deck** (2026-11-25): the README shows the cards.
- **Photo input for language cards** (2026-11-25): an agent reading the photo
  and calling the CLI covers it.
- **Cloze cards from a context sentence** (2026-11-25): needs a new field (a
  full AnkiWeb sync), and the recall card already targets the one sense.
- **Stronger grammar notes on sentence cards** (2026-11-25): which grammar is
  worth explaining depends on the learner's level, which AnkiNote doesn't know.
- **`gemini-nano-banana-2.1` for images** (2026-11-25): it thinks at `medium`
  by default, billed per token, and LiteLLM's `aimage_generation` sends no
  thinking setting.
- **Gemini Batch API** (2026-11-25): jobs take up to 24 hours, which doesn't
  suit generating while you review.
- **"Explain" (tutoring)**, **HyperTTS-level provider coverage**, an **Anki
  add-on rewrite**, a **multi-user service** (2026-11-29), and **open-ended
  editors** (theme layouts, in-app CSS or templates).

## Shipped

Newest first. Each entry keeps the decisions later work relies on.

### Unsaved cards kept; discard one (1.4.2–1.4.3, 2026-12-02)

Generated cards no longer live only in the server's memory: each draft is
also written to `<config dir>/drafts/<id>/` (`draft.json` plus its media by
hash, shared with its undo history), so a reload, a reopened app or a
restarted container brings the unsaved rows back (`GET /api/cards/drafts`,
grouped by request). A row that is dropped (removed, made again, line
corrected or split) or discarded (Discard, Delete key) removes its drafts
(`DELETE /api/cards/drafts/{id}`). A saved draft isn't listed until changed
again; a failed save leaves it listed.

Saved rows stay on the list, marked ✓ and dimmed (2026-12-21; from
2026-12-04 they left it): "This session" is everything made, so a card saved
on its own (picked from a text with auto-save) still has somewhere to be seen,
and the reader and preview needn't carry the news. Saving moves the selection
to the next row waiting; the drafts stay (for the card's pictures and audio)
until "Remove from list". The saved rows fold into one line under the rest
("✓ Saved: N", newest first when opened, deck under each word) with Clear
beside it, so the list keeps to what still waits and nobody removes cards
one by one; it opens by itself only when a card saved by hand is the one
still shown, never for picks that save themselves. A saved word, phrase or sentence can be edited and
saved again but not made again, which would add its notes twice; a STEM row
keeps its follow-up (Rewrite, then Save again). Discard sits beside Save in the preview, where the card is
judged; the list has no per-row remove. Since 2026-12-05 a row not made yet
can be cancelled from the preview, and "Discard all" under the list clears
the rest of a batch (asking again before unsaved cards go), see the
[Design Language](design/design-language.md#interaction-conventions).

### Pictures and audio follow the models set up (1.4.1–1.4.3, 2026-12-02)

The [product principle](#product-principles) in code: Generate has no
Pictures, Audio or Diagrams switches; Settings → Models turns each route on
or off and recommends both once, in a note under the plan. A route that is
off is a choice, so cards carry no "not set up" gap.

- A switched-off route keeps its provider and model (shown faded, "Off")
  and its saved key, until switched back on. Test connection reports it
  "Off", not "Not set up".
- `settings.json`: `disabled_image_provider` / `disabled_speech_provider`
  hold the switched-off profile, read only while the active name is `""`, so
  older releases just see the route off. `defaults.generate_image: false` is
  read as the image route off and saved as `true`; the key stays for older
  releases. Routes in the web API take and return `enabled`.

### STEM diagrams (1.4.1, 2026-12-02)

A STEM card asks for a picture only when a figure carries the idea, and the
picture shows the card's own values. Checked with `stem-diagram.json` (22
items) on the four providers, pictures by `gemini-3.1-flash-lite-image`:
diagram items asked 33/33 on DeepSeek, others 1/24; about 9 of 12 pictures
usable (before: 5 of 16, with made-up numbers and cluttered titles).

- The illustrator sees only `image_description`, so `_system.md` asks it for
  every label and number with its place, taken from the card, at most five
  labels, no title, legend or formula, exact geometry. The diagram is on the
  back, so it may show the result.
- `formula.md`: a diagram only when the symbols are parts of a figure.
  `image.md`: draw only what is named, invent nothing, flat lines on white,
  no grid.
- `image_description` follows the card's language like every other field
  (user): Chinese labels and LaTeX drew cleanly in 6 of 6.

Leftovers: [Better STEM diagram geometry](#waiting-for-demand).

### After 1.4.0 checks (2026-12-02)

A STEM photo smoke test (4 drawn pictures, `auto` and `example`, DeepSeek)
read and solved all 8; its two gaps are under
[Waiting for demand](#waiting-for-demand). Real phone photos and a full photo
round: not doing (user). The README phone row now shows AnkiMobile
screenshots (`device-word-night.png`, `device-stem.png`); the demo GIF stays
as is.

### 1.4.0 (2026-12-01)

Card text checks on every language card and STEM, From text, the top-level
deck name, English → English (beta); only checked language pairs are offered.
Released as a minor version although refusing pairs breaks the rules' major
bar (user). Release notes, "Before you upgrade": only English can be learned
now (explained in Chinese, Japanese, Spanish or English; a saved pair that
isn't offered is refused: CLI exit 2, web 409 `language_pair`, the Languages
page asks again); new installs file cards under `AnkiNote`, older ones keep
`AINote`.

Found in the compatibility check and accepted: a STEM front with Markdown
characters (`<`, `&`, `a*b*c`, a leading `#`) renders differently now, so
making it again adds a second note instead of updating the old one.

#### Card text checks, every card type and tested provider

Real-model runs of the
[`card-text-check`](../.agents/skills/card-text-check/SKILL.md) skill (its
procedure: main provider first, then the other three; item sets in the
skill's assets). Checked: English word, phrase and sentence cards for
Chinese, Japanese and Spanish speakers; English → English; Spanish word cards
for English speakers; STEM concept, formula, procedure, example (text) and
auto classification. Accepted leftovers and every round's numbers are in git
history.

Decisions:

- One prompt per target language and card kind (`word/prompts/english.md`,
  `phrase/prompts/english.md`, `sentence/prompts/english.md`,
  `word/prompts/spanish.md`); every offered target has its own file.
- What depends on the native language goes in a user-message line, never in
  a shared prompt: `NATIVE_NOTES` (word cards: where false friends come from,
  the list mark), `SENTENCE_NOTES` (where word order and grammar differ),
  `PHRASE_NOTES` (phrase cards: the list mark, a pair note only where one
  is needed). Notes carry no examples (models copy them into cards).
  Sentinel items (`--sentinels`) catch a fix for one native language that
  breaks another.
- English is American English (spelling, words, IPA; `VARIETIES`). A British
  spelling typed makes the American word card, the difference in
  `confusions`; a British phrase or sentence stays as typed, the American
  form in its notes.
- An irregular inflected form typed ("went") gets a card for that form ("the
  past tense of go"); a regular one ("walked") the dictionary form's card.
  Spanish: Latin American (`es-US` audio, /s/), every verb form other than
  the infinitive keeps its own card, nouns give their gender.
- Word cards put a false friend first in `confusions` when there is one;
  phrase cards have no false-friend rule (models invented them).
- Memory hooks: a real, accepted origin or an image framed as one
  ("Picture …"), else null.
- Sentence cards stay a production card (front: the translation; back: the
  sentence, notes on where that native speaker goes wrong, word order first).
  `user_notes` stays on every language note type.
- STEM prose fields are Markdown, turned into HTML on preview and save
  (markdown-it-py); formulas stay `\(…\)` / `\[…\]` (no `$`), no Markdown
  images or raw HTML, a one-paragraph field without `<p>`. Cards are short (a
  concept's detail about 120 words or 250 Chinese characters), no bold
  fronts, "only what you are sure of". Procedure cards stay (a "how do I"
  forced into a concept card became a "what" question): at most 6 one-line
  steps, a step after every step whose result it uses. Example cards: the
  front as given, steps ending at the answer, an explanation of 2–3 lines
  (the cue and the key choice). Shared STEM rules live in
  `stem/prompts/_system.md`, each type's caps in its own file.
- Code reads common slips: a list wrapped in `{"records": …}`, a list longer
  than the card allows, a missing closing quote (DeepSeek), list items as
  objects (Gemini); an unreadable answer shows `bad_output`. DeepSeek on a
  custom endpoint gets both `thinking` and `reasoning_effort: "off"`
  (routers honour one or the other).

#### Card prompt lessons

Carry these into a new card kind or target language before its first round:

- Name each field's language in the user message; models otherwise write the
  definition in the native language or the confusions in the target one.
- Tuning a shared prompt for one native language moves the others' cards:
  run the sentinels on every change.
- A rule that starts with "null" makes models drop the field; put null last.
  Naming many fields in one rule broke the JSON; say "all the text".
- A stricter wording against filler also cuts the real items (false friends);
  accept a little filler.
- "Each one short line" made STEM reasoning steps loose; cap the number of
  steps, not the words in a step.
- Read the facts: recompute every STEM answer.

#### Pick words from a text (web)

The fifth Generate chip, **Text** ("From text" in the READMEs): the pasted
text opens as a reader, the learner taps the words they don't know, and one
call (`/api/reading/sort`, `reading/prompts/<target>.md`) turns the marks into
word and phrase items in dictionary form with a short native-language gloss
("figure" → figure out, "talk" + "into" → talk someone into something).

- The model answers once per mark (`id`, the word as written, its `base`,
  the `item`, a `gloss`); the server joins a sentence's marks with the same
  item, sets word or phrase, and makes every mark land in exactly one item.
  An item always holds the word tapped; a frame around it ("feel like doing
  something" for "going") becomes the word itself. Bases are ignored when
  the model only copied the words (Gemini).
- The learner checks the list before generating (uncheck, edit, word ↔
  phrase); each sentence with marks offers a sentence card, unchecked by
  default (none for a monolingual pair or a sentence over 300 characters).
  Picked cards go to Anki as soon as they're made, unless the model flagged
  them (a switch under the list; on by default).
- Each item is made with only its sentence as context, so the card prompts
  are unchanged. Sentences and words come from `Intl.Segmenter`.
- Web only: the CLI already takes one context per item (`batch --format
  jsonl`). Checked with `check_sort.py` on the four providers.

#### Choose the top-level deck name

Cards go into `<root>::Words`, `::Phrases`, `::Sentences`, `::STEM`; the
root is set in Settings → Anki.

- `deck_root` in `settings.json`: missing in a file means it was written
  before the key existed, so `AINote`; a new install gets `AnkiNote`. One
  level only (no `::`), trimmed, not empty.
- Duplicates are found by note type and unique fields, not by deck, so a
  renamed root or cards moved by the learner still update.
- Built-in Anki renames the old root (subdecks, ids, scheduling and options
  kept, no full sync) before the setting is saved; a taken name is refused.
  It also moves our note types' cards from `AINote::<subdeck>` (written by
  an older CLI) into the current root. Anki Desktop: AnkiConnect has no
  rename, so Settings asks the learner to rename the deck in Anki first, and
  to upgrade the CLI (an older one still writes into `AINote::…`).

#### English → English cards (beta)

Word and phrase cards explained in English itself
([#4](https://github.com/ankinote-ai/ankinote/issues/4), asked for in
[Discussion #3](https://github.com/ankinote-ai/ankinote/discussions/3));
decisions in the [monolingual cards plan](plans/monolingual-cards.md).
Definitions stay at B1 or below, screened with the CEFR-J and Octanove lists
(a rough limit, not a target of zero); verb definitions start with "to"; no
sentence cards. The learner's native language is unknown, so no native note.

### Settings keeps a saved provider across tile switches (1.4.0, 2026-11-30)

Picking another provider's tile and then the saved one brings back what was
saved (routes, a custom endpoint's address, the key hint). Unsaved edits on a
tile are still dropped when switching away.

### Frontend review follow-ups (1.3.3, 2026-11-29)

The preview's media cache drops its least recently used files past 64 MB;
the colours before JS runs come from `palettes.json` at build time (a test
checks their contrast); shared helpers replaced copies, and a `zh-Hans-HK`
browser gets Simplified Chinese for both the UI and the native-language
guess.

### Problem input flagged on language cards (1.3.1, 2026-11-26)

"One line, one card" stays; the card is made from the line as typed. The
model also returns `input_issues` (never stored on the note): `several`,
`typo` (sentences keep the mistake), `corrected` (words and phrases: a clear
misspelling makes the correction's card; never for variants or real words),
`wrong_language`, `fragment`, `context_mismatch` (CLI only).

- Web: a flagged row offers "Use …" or "Split into N lines", or "Keep as
  is"; "Save all" leaves flagged rows; a corrected row offers "Use … as
  typed".
- CLI: `--json` results carry `issues`; the exit code doesn't change;
  `--as-typed` (or `"as_typed": true` in jsonl) keeps a corrected spelling.
  The agent skill asks the user before making corrected or split items.

### Thinking control (2026-11-25, STEM default 1.3.1)

Language cards (`word`, `phrase`, `sentence`) generate with thinking off,
mapped per provider: OpenAI `reasoning_effort="none"`; Gemini 3 its lowest
level (it can't switch off); Claude Haiku `thinking={"type": "disabled"}`
(other Claude models keep LiteLLM's mapping); DeepSeek `thinking` disabled
through LiteLLM's `deepseek/` provider; a custom endpoint gets nothing. This
needs LiteLLM to know the model; `tests/services/test_ai_thinking_wire.py`
checks each preset's request.

STEM thinks at `medium` unless the user picks a level (Generate page, or
`--thinking` on any CLI command); a custom endpoint keeps its default, and
DeepSeek thinks at any level. `stem_reasoning_effort` decides it; a rewrite
uses the card's level. Language cards ask for `temperature=0.3`, except
Gemini 3 and later (default 1.0, as Google advises).

### Upgrades: notice a new version, upgrade easily (1.3.0, 2026-11-25)

AnkiNote notices a newer release and shows how to upgrade; it never upgrades
itself ([plan](plans/upgrade-compatibility.md), whose compatibility rules
bind every release).

- READMEs use `uvx --from ankinote-ai@latest ankinote-web`, which checks
  PyPI on each launch and still starts offline.
- The web backend checks PyPI at startup and once a day; a failure is
  silent; the browser never contacts PyPI; `ANKINOTE_UPDATE_CHECK=0` turns
  it off. No check in the CLI (agents read its output).
- The top bar marks a new version; About shows its release notes and the
  command for the install path (Docker, `uv tool`, `uvx`, pip).

### The CLI as an agent's tool (2026-11-25)

A user photographs a page with words underlined and asks an AI agent to make
cards; the agent calls `ankinote word batch …`. Built by the
[plan](plans/cli-agent-tool.md): a context sentence per item (`--context`,
`batch --format jsonl`; on the Generate page, From text, which replaced
marking the word with brackets on 2026-12-02), `--json` results with
a non-zero exit on any failure, `--file -`, and the `ankinote-cli` agent
skill (`ankinote skill install`).

### Cards in the native language (2026-11-25)

Template names and card labels follow the native language in settings
(`card_labels.json`, `[[t:key]]` in templates). A template is matched under
its name in any language and renamed in place, keeping its cards and history
without a full sync.

### Google key setup (2026-11-25)

Default audio stays on Gemini's speech model (free tier). Google Cloud TTS
needs a second key and billing, so it stays an option; the connection test
tells `BILLING_DISABLED` and `API_KEY_SERVICE_BLOCKED` apart from a bad key.

### Interface languages (2026-11-18)

One catalog per language in `frontend/src/lib/locales/`, the same keys and
placeholders as `en.json` (`tests/test_locale_catalogs.py`); a missing key
falls back to English.

### STEM in the web app (2026-11-13)

Generate → MathJax preview → live edit → rewrite with an instruction → save.

### 1.0: shorter path to the first card (2026-11)

The NiceGUI UI became a Svelte single-page app bundled into the wheel
([plans/v1.md](plans/v1.md)); the CLI and TUI share `settings.json` with it.
Shipped: one-line install, a shared design language, one-key presets, more
TTS providers, graceful degradation without media, curated card themes,
README GIF and screenshots in six languages, Docker deploy templates.

### STEM architecture

Four note types, each with its own model, prompt and fields:
`AINote STEM Concept`, `Formula`, `Procedure`, `Example`. `front` is the
first field; a note is found by note type and front. Auto mode classifies
first, an explicit type skips it. The legacy `AINote STEM` is left alone, no
migration.
