# Photos of Text: Sentence Cards and From Text

Decided 2026-12-09 (user). The learner photographs a page and makes
sentence cards, or picks words, from what the main model reads in it. STEM
photos are a separate plan: [Photos of STEM Questions](photo-stem.md).

## Product decisions

- **Camera, and a picture already on the device.** Two icon buttons, no
  text on them, start the bar whose end is Generate (Mark words in From
  text); every input mode keeps its main button at the right end, a hint
  (if any) on the left (user, 2026-12-09, after trying it on a phone). The camera opens the back camera
  straight away (`<input type="file" accept="image/*"
  capture="environment">`): no photo library, no library permission, the
  photo isn't saved to the camera roll. The picture button is the plain
  file input, for screenshots: the system's picker hands over the one
  picture chosen, still without a library permission. Both work over plain
  HTTP (a home server on the LAN), unlike `getUserMedia`, which needs HTTPS
  and a site camera permission. A computer (`pointer: fine`) has no camera
  to open and shows only the picture button; a screenshot can also be
  pasted or dropped into the text box.
- Sentence and From text have no hint beside the main button: their
  placeholders say it, and the reader explains marking.
- **The photo stays in view.** The phone's camera already asks "Use photo /
  Retake"; back on the page, a thumbnail stays beside the input while the
  text is read and after (tap to see it large), with Remove, so the
  learner can always check what the model read. Another photo from the
  buttons beside Generate replaces it. In Sentence, once every card made
  from the photo is saved, the photo goes (user, 2026-12-11: removing it
  by hand after each page was a chore); until then more can be ticked.
  Discarded cards leave it in place.
- **Reading starts at once** after the photo is taken; another photo or
  Remove drops a reading still running (its answer is ignored).
- **The main text model reads it.** Not a local OCR: heavy, poor on phone
  photos, and against "one key is enough". A model the catalog lists
  without vision (`vision_support` "no") greys the button, with the
  Settings → Models link, as STEM does.
- **A photo or typing, never both** (user, 2026-12-09: no step to check
  and edit the text read; the model reads well enough, and an extra step
  makes every photo slower). While a photo is in use it takes the text
  box's place; Remove photo goes back to typing, with what was typed kept.
- **Where it shows:**
  - *Sentence* (every target with sentence cards, so not English →
    English): the text read is split into sentences (the reader's
    `Intl.Segmenter`, `picks.ts`) and listed; tap a sentence to tick it,
    and Generate (its count, "Generate 2 cards") makes the ticked ones
    straight away, with the usual input checks. Nothing is ticked, except
    the only usable sentence when there is just one (then Generate is all
    that's left, and the "tick" hint is hidden). A sentence that can't be
    a card says why under it and can't be ticked: one with words the model
    couldn't read (`…`; a card of half a sentence isn't worth its reviews,
    and retaking gets it) and one over the sentence-card limit (300
    characters). Sentences made are marked so, and the photo stays, to come
    back for more. Enter generates from the list too, as in the text box it replaces.
  - *Text* (English and Spanish targets, `READING_TARGETS`): the text read
    goes straight to the reader, as pasted text does; "Edit text" fixes a
    misread word. The reader's summary keeps the thumbnail; New text brings
    back the buttons for another photo.
- **When the photo isn't usable**, nothing goes on: the thumbnail stays
  with the reason; the buttons beside Generate take another.

## The transcription

`POST /api/reading/transcribe`, body `{"picture": {"data", "mime"}}`
(the STEM `PictureIn`: PNG, JPEG or WebP, base64, shrunk in the browser by
`picture.ts`). Answer `{"status", "text"}`:

| status | when | the page |
| --- | --- | --- |
| `ok` | target-language text read | sentence list / reader |
| `partial` | some of it couldn't be read (blur, glare, cut off); `…` stands where words are missing, nothing is guessed | as `ok`, with a note to retake or fix the text |
| `no_text` | no text in the photo | the reason |
| `wrong_language` | text, but none in the target language | the reason |

Errors: 409 `no_text_model`, 409 `no_vision` (catalog says no), 409
`language_pair`, 422 `bad_image`, 504 `timeout`, 502 `bad_output` or the
model's own error code (a plain rejection of the picture becomes
`no_vision`, as for STEM).

The prompt (`reading/prompts/transcribe.md`, one for every target; the user
message names the target with its variety):

- Only the target language's running text: drop glosses and notes in other
  languages, headers, footers, page and exercise numbers.
- Word for word: no translating, rewording or correcting (a typo is the
  sentence card's own check).
- Join a word hyphenated across a line break; keep paragraphs, one blank
  line between them; lines inside a paragraph are joined.
- Japanese: leave out furigana (ruby over kanji); vertical text in reading
  order. Chinese: characters as printed (Simplified or Traditional).
  Japanese and Chinese share characters: a Chinese page for a Japanese
  learner is `wrong_language`.
- An answer of `ok`/`partial` with empty text is `no_text`.

Reasoning off, temperature 0, 90 s timeout.

## Checks

- Python: the transcriber's answers parsed and normalised
  (`tests/reading/test_transcriber.py`), the endpoint and its errors
  (`tests/web/test_reading_api.py`).
- Vitest: splitting the text read into sentences and the list's limits.
- Real models: a fixed set of made-up pages (rendered, not photographed
  books: the set is free to keep): a page per target, one with
  native-language glosses, blurred, cut off, rotated, a page in the
  native language, a picture without text. Run on the vision models set up
  (Gemini, OpenAI, Claude Haiku, DeepSeek); look for normal pages refused,
  bad ones read anyway, lines lost, translations.
- UI screenshots at 393, 768 and 1280 px, and dark.

### Results (2026-12-09)

15 rendered pages (English book, workbook with Chinese glosses, a blurred
band, cut off at the edge, Spanish, a Portuguese page for Spanish, a French
sign, German, Japanese with furigana, Japanese vertical, a Chinese page for
Japanese and for English, Chinese, Korean, a picture without text).

- DeepSeek v4.1-flash (main, custom endpoint), 2 runs: every status right;
  `…` marks exactly the blurred and cut-off words; furigana dropped,
  vertical text in order. Only miss: the workbook's heading and exercise
  numbers kept (2/2). Fixed in the prompt (headings and list numbering
  named with examples): 3/3 clean, the other pages unchanged.
- Gemini 3.5 flash-lite, GPT-6 luna, Claude Haiku 5.5, 1 run each: every
  status right. Haiku sometimes writes a sentence before the fenced JSON
  (a `bad_output` on the Portuguese page); the parser now reads a fenced
  block anywhere, or the outermost object: 2 runs, all right.

## Compatibility

A new endpoint only: no settings, note type, CLI or `--json` change. The
CLI's agent reads photos itself, so the CLI gets no transcription.
`docs/card-types.md` and `docs/card-types.zh-CN.md` say a photo works in
`#sentence` and `#from-text`.
