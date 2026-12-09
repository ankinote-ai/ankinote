# Photos of STEM Questions

Decided 2026-12-09 (user); after [Photos of Text](photo-text.md), which
builds the camera button this reuses. Built and checked 2026-12-09.

## Product decisions

- **Camera and picture icons**, as for text (`PhotoPick`): "Add a
  picture" becomes the two icon buttons beside Generate, the camera
  (`capture="environment"`) and a picture already on the device (a
  screenshot); a computer shows the picture button only, plus paste and
  drop. The thumbnail (`PhotoView`) sits under the text box, which shrinks
  and asks "Anything to add?": the photo is the question, the text a note on
  it. The "One card per request" hint beside Generate is gone, as Sentence
  and Text have none.
- **Not automatic.** A STEM photo often needs a line of its own ("question
  3", "only part b", "explain the method, not the answer"), so taking the
  photo only attaches it; the learner adds text if needed and makes the
  card as now. The thumbnail stays (tap to see it large) with Remove.
- **The picture goes to the card model as it is**, not through the text
  transcription: a diagram, a circuit or a graph would be lost as text.

## When the photo isn't usable

A new card from a picture may be refused: the user message carries
`stem/prompts/_picture.md` (only with a picture, never on a rewrite or
Fix LaTeX), and the model answers `{"picture_problem": "<reason>"}` instead
of the card, in the Auto classification call or the card call. The request
fails with 422 `picture_unusable`, its detail the reason:

| reason | the page |
| --- | --- |
| `unreadable` (blur, glare, cut off) | "Couldn't read the question in the photo" |
| `no_question` (nothing to learn in it) | "No question found in the photo" |
| `several` (more than one, and the text doesn't say which) | "The photo has several questions. Say which one in the box" |

The failed row shows the reason with **Back to the photo** (instead of
Regenerate, which would be turned down again) and Discard: it takes the row
off the list and puts its question and photo back in the STEM input, the
thumbnail showing the reason. Not automatic: on a phone the preview sits
above the input, and a row vanishing from it would be lost on the learner.

The text box can still be left empty when the photo holds the question.

## Checks

- A STEM prompt change: card-text-check on a STEM item set with pictures,
  that normal questions are never refused and the three bad kinds are.
- The CLI's `--json` results carry no error codes, only an `error` message:
  `stem add --image` reports the exception's text ("The picture can't be
  used: …", `PictureUnusable` in `stem/generator.py`). The `ankinote-cli`
  skill's `references/stem.md` should say what to do with it.

### Results (2026-12-09)

11 items over 7 rendered STEM pages (single calculus problem, geometry
problem with right-triangle diagram, multi-part (a)/(b) kinematics problem
with empty text and with `"only (b)"`, two-problem worksheet under Auto and
Problem with empty text and under Auto with `"question 2"`, blurred, cut
off, landscape with no question, and typed `"What is Bayes' theorem?"` with
the landscape picture):

- DeepSeek v4.1-flash (main, custom endpoint), 2 runs: 22/22 right — 0
  normal photos refused, every bad photo refused with the expected reason
  (including Auto refusing `two_problems` before the card call), `"only (b)"`
  and `"question 2"` answered only the asked part.
- GPT-6 luna, 1 run: 11/11 right.
- Gemini 3.5 flash-lite, 1 run: 10/11 right — 0 normal photos refused; only
  miss was solving problem 1 instead of refusing `several` when `card_type`
  was set explicitly to `example` (Auto refused `several`).
- Claude Haiku 5.5, 1 run: 10/11 right — 0 normal photos refused, every bad
  photo refused with the expected reason (1 unrelated schema validation error
  on `multipart_empty` where it echoed `additionalProperties: false`).

No prompt tuning needed for `_picture.md`. UI screenshots checked at 393,
768, 1280 and dark mode for both the refused row and Back to the photo.
