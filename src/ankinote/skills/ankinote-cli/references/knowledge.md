# Knowledge cards

`knowledge` takes any question, concept, or problem, on any subject and in
any language, and has no `--native`/`--target`. The card is written in the
language of the question.

- `--type [auto|concept|formula|procedure|example]`: `auto` (default) spends
  one extra AI call classifying the request. Pick a type when it's obvious:
  `example` for a problem to solve, `formula` for a law or equation,
  `procedure` for "how do I…", `concept` for "what is…".
- `--image <file>` (`add` only): a photographed problem for the AI to solve
  from. Needs a vision-capable text model; with `--type example` it's the
  usual way to turn a homework or textbook problem into a card. If the
  picture can't be used (unreadable, no question, or several questions
  without saying which), `add` fails with `"The picture can't be used: …"`:
  tell the user the reason and retry with the question named in the topic
  (e.g. `"question 3"`) or a sharper photo.
- `--thinking` defaults to `medium` for knowledge cards (a custom endpoint keeps its
  model's default; off for language cards). Use `high` for hard problems.
- Diagrams use the image profile; `--image-size` sets the square size.

```bash
ankinote knowledge add "What is a derivative?"
ankinote knowledge add "Solve the problem in this photo" --type example --image problem.jpg
ankinote knowledge batch --file topics.txt --type concept
```
