# Photos of STEM Questions

Decided 2026-12-09 (user); after [Photos of Text](photo-text.md), which
builds the camera button this reuses. The icons are built (2026-12-09);
refusing an unusable photo is next.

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

Today the STEM model makes some card from any picture. The model's JSON
gets a way to refuse instead (a field such as `picture_problem`), and the
request fails with 422 `picture_unusable`, its detail the reason:

| reason | the page |
| --- | --- |
| `unreadable` (blur, glare, cut off) | "Couldn't read the question in the photo" |
| `no_question` (nothing to learn in it) | "No question found in the photo" |
| `several` (more than one, and the text doesn't say which) | "The photo has several questions: say which one in the box"; the photo stays |

The text box can still be left empty when the photo holds the question.

## Checks

- A STEM prompt change: card-text-check on a STEM item set with pictures,
  that normal questions are never refused and the three bad kinds are.
- The CLI's `stem add --image` gets the new `--json` error code (added
  only, per the compatibility rules); the `ankinote-cli` skill's
  `references/stem.md` says so.
