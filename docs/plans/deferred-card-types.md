# Deferred Card Types

Designs and findings for card types that are
[waiting for demand](../roadmap.md#waiting-for-demand). Neither is scheduled;
this keeps what was worked out so a later build starts from it.

## Grammar cards

Raised and deferred 2026-11-25. If built:

- English as the target first (beta, hidden for other targets), since
  English grammar is where models are most reliable and Chinese speakers
  learning English are the likely audience. Fields stay language-neutral
  so other targets can follow without a note type change.
- A language card type next to Word/Phrase/Sentence, not a fifth STEM
  type (STEM Concept has no language pair, audio or ruby), with
  fill-in-the-blank on its examples.
- Input: the pattern as a textbook writes it (`〜ばかりだ`, `ser vs
  estar`), optionally with the sentence it was met in as context. The
  front is the model's normalized pattern, so spellings of one pattern
  land on one card. One point per card: too broad a topic returns
  narrower points to pick from; "A vs B" is one card about A with B under
  the contrast. Native-language "how do I say…" queries are left out.

## Scene cards with image occlusion

Raised and deferred 2026-11-25: a labeled scene (a kitchen with each object
named in the target language), the labels hidden by Anki's own Image
Occlusion masks. Findings:

- Write Anki's stock `Image Occlusion` notes; no new note type. The
  `Occlusion` field holds `{{cN::image-occlusion:rect:left=…:top=…:width=…:height=…:oi=1}}`
  with 0–1 coordinates, one `cN` per card. Rendering depends only on the
  field, so AnkiConnect's `addNote` should work as well as the direct
  backend's `add_image_occlusion_note` (unverified against Desktop;
  collections from before 23.10 may lack the type).
- AnkiNote draws the labels itself, never the image model (it misspells,
  above all CJK, and its text positions are unknown). Flow: text model
  lists the objects for a topic → image model draws them without text →
  vision model locates the listed objects → labels with leader lines
  composited onto the image, masks placed on the known label boxes.
- No per-word audio (`Back Extra` is shared by the note's cards); CJK
  labels need a bundled font. Generated scenes first; a user's own photo
  reuses the flow with harder detection.
