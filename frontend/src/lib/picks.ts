/**
 * Marking words in a pasted text on the Generate page. The text is shown as
 * its words; the learner taps the ones they don't know, and the main model
 * sorts the marks into the items to learn (`/api/reading/sort`): a word, or
 * the expression it is part of there ("buying" in "nobody was buying it" →
 * "buy it"; "talk" and "into" → "talk someone into something"). The learner
 * checks that list; each item becomes a word or phrase card made with its
 * sentence as context, and each sentence may also become a sentence card.
 *
 * Words and sentences come from `Intl.Segmenter`, which also splits Chinese
 * and Japanese into words.
 */

/** A word that can be picked: where it is in the text, and in which sentence. */
export type Tile = { start: number; end: number; sentence: number };

/** The text as shown: words (with their tile index) and what's between them. */
export type Piece = { text: string; tile: number | null };

export type Layout = {
  text: string;
  pieces: Piece[];
  tiles: Tile[];
  /** Each sentence, spaces squashed: the context a card is made with. */
  sentences: string[];
  spans: { start: number; end: number }[];
};

/** What may stand between two words that still read as one stretch: spaces, a hyphen, an apostrophe. */
const LINKING = /^[ \t 　\-‐‑'’]*$/u;

function squash(text: string): string {
  return text.replace(/\s+/gu, " ").trim();
}

/** A full stop after a short capitalised word or a single letter: Dr. Mr. St. J. e.g. */
const ABBREVIATION = /(?:^|[\s(])(?:\p{Lu}\p{Ll}{0,2}|\p{L})\.$/u;

/**
 * Sentence spans of `text`. The segmenter also breaks after abbreviations
 * ("Dr. Smith"); a break is undone where the next sentence starts in lower
 * case, or the full stop follows a short capitalised word or a single
 * letter. That sometimes joins two real sentences ("I met Tom. He …"),
 * which only makes the context longer; a line break always ends one.
 */
function sentenceSpans(text: string): { start: number; end: number }[] {
  const spans: { start: number; end: number }[] = [];
  for (const s of new Intl.Segmenter(undefined, { granularity: "sentence" }).segment(text)) {
    const last = spans.at(-1);
    const before = last && text.slice(last.start, last.end);
    const next = s.segment.trimStart();
    const joins =
      before !== undefined &&
      !/\n/u.test(before) &&
      (ABBREVIATION.test(before.trimEnd()) || /^\p{Ll}/u.test(next));
    if (last && joins) last.end = s.index + s.segment.length;
    else spans.push({ start: s.index, end: s.index + s.segment.length });
  }
  return spans;
}

export function layout(text: string): Layout {
  const spans = sentenceSpans(text);
  const pieces: Piece[] = [];
  const tiles: Tile[] = [];
  let sentence = 0;
  for (const s of new Intl.Segmenter(undefined, { granularity: "word" }).segment(text)) {
    if (!s.isWordLike) {
      const last = pieces.at(-1);
      if (last && last.tile === null) last.text += s.segment;
      else pieces.push({ text: s.segment, tile: null });
      continue;
    }
    while (sentence < spans.length - 1 && s.index >= spans[sentence]!.end) sentence += 1;
    pieces.push({ text: s.segment, tile: tiles.length });
    tiles.push({ start: s.index, end: s.index + s.segment.length, sentence });
  }
  const sentences = spans.map((span) => squash(text.slice(span.start, span.end)));
  return { text, pieces, tiles, sentences, spans };
}

/** Whether tiles `a` and `a + 1` read as one stretch: same sentence, only spaces or a hyphen between. */
export function adjacent(layout: Layout, a: number): boolean {
  const left = layout.tiles[a];
  const right = layout.tiles[a + 1];
  if (!left || !right || left.sentence !== right.sentence) return false;
  return LINKING.test(layout.text.slice(left.end, right.start));
}

/** The sentences holding marks, as the sort request sends them, and how to map its answer back. */
export type SortRequest = {
  sentences: { text: string; marks: { start: number; end: number }[] }[];
  /** Mark id - 1 → its tile. */
  tiles: number[];
  /** Request sentence → layout sentence. */
  sentence: number[];
};

export function sortRequest(layout: Layout, marks: number[]): SortRequest {
  const request: SortRequest = { sentences: [], tiles: [], sentence: [] };
  let base = 0;
  for (const tile of [...marks].sort((a, b) => a - b)) {
    const { start, end, sentence } = layout.tiles[tile]!;
    if (request.sentence.at(-1) !== sentence) {
      const span = layout.spans[sentence]!;
      const raw = layout.text.slice(span.start, span.end);
      base = span.start + raw.length - raw.trimStart().length;
      request.sentences.push({ text: raw.trim(), marks: [] });
      request.sentence.push(sentence);
    }
    request.sentences.at(-1)!.marks.push({ start: start - base, end: end - base });
    request.tiles.push(tile);
  }
  return request;
}

export type ItemKind = "word" | "phrase";

/** An item the model sorted the marks into, as the server sends it. */
export type SortedItem = { text: string; kind: ItemKind; marks: number[]; sentence: number; gloss: string };

/** A row of the list the learner checks before cards are made. */
export type ListItem = {
  text: string;
  kind: ItemKind;
  gloss: string;
  /** The marked words it came from. */
  tiles: number[];
  /** Its sentence in the layout. */
  sentence: number;
  /** Make a card for it. */
  on: boolean;
};

export function listItems(request: SortRequest, items: SortedItem[]): ListItem[] {
  return items.map((item) => ({
    text: item.text,
    kind: item.kind,
    gloss: item.gloss,
    tiles: item.marks.map((id) => request.tiles[id - 1]!).filter((t) => t !== undefined),
    sentence: request.sentence[item.sentence]!,
    on: true,
  }));
}

/** The words a list item came from, as the text has them ("talk … into"). */
export function wordsOf(layout: Layout, tiles: number[]): string {
  const parts: string[] = [];
  let first = tiles[0]!;
  tiles.forEach((tile, i) => {
    const next = tiles[i + 1];
    if (next === tile + 1 && adjacent(layout, tile)) return;
    parts.push(squash(layout.text.slice(layout.tiles[first]!.start, layout.tiles[tile]!.end)));
    if (next !== undefined) first = next;
  });
  return parts.join(" … ");
}
