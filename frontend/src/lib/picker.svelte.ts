/**
 * The Generate page's text input: the learner pastes a text, marks the words
 * they don't know in the reader, has the main model sort the marks into what
 * to learn (`picks.ts`), checks that list, and makes the cards. Like the
 * session, it lives at module level, so switching workspaces keeps it.
 */
import { api, failureOf, type ApiFailure, type Kind } from "./api";
import type { Source } from "./generate.svelte";
import { layout, listItems, sortRequest, type Layout, type ListItem } from "./picks";

/** The server sorts at most this many marks at once. */
export const MARK_LIMIT = 60;
/** Longer sentences can't be sentence cards (the server's text limit). */
export const SENTENCE_LIMIT = 300;

export type QueueItem = { kind: Kind; text: string; context?: string };

class Picker {
  /** The text as typed or pasted. */
  text = $state("");
  /** The text is in the reader, to mark words in. */
  reading = $state(false);
  /** This text, as the cards made from it know it: a new one for every other text. */
  source = $state<Source>(newSource());
  /** Marked words (tile indices), in text order. */
  marks = $state<number[]>([]);
  /** Words already made into cards, from this text. */
  made = $state<number[]>([]);
  /** What the model sorted the marks into; null until sorted. */
  items = $state<ListItem[] | null>(null);
  /** Sentence (layout index) → make a sentence card of it. */
  sentenceCards = $state<Record<number, boolean>>({});
  /** When the sort under way started; 0 when none. */
  sorting = $state(0);
  failure = $state<ApiFailure | null>(null);
  /** The marks the list was sorted from. */
  #sortedMarks = $state("");
  /** The text the marks belong to. */
  #read = "";

  readonly layout: Layout | null = $derived(this.reading ? layout(this.text) : null);
  /** Marks were added or removed since the list was sorted. */
  readonly stale = $derived(this.items !== null && JSON.stringify(this.marks) !== this.#sortedMarks);

  /** Show the text in the reader. The marks stay if the text didn't change. */
  read(): boolean {
    if (!this.text.trim()) return false;
    if (this.text !== this.#read) this.#reset(true);
    this.#read = this.text;
    this.reading = true;
    return true;
  }

  /** Back to the box, to change the text. */
  edit() {
    this.reading = false;
  }

  /** Start over with another text. */
  clear() {
    this.text = "";
    this.reading = false;
    this.#read = "";
    this.#reset(true);
  }

  #reset(all: boolean) {
    this.marks = [];
    this.items = null;
    this.sentenceCards = {};
    this.failure = null;
    if (all) {
      this.made = [];
      this.source = newSource();
    }
  }

  toggle(tile: number) {
    this.marks = this.marks.includes(tile)
      ? this.marks.filter((t) => t !== tile)
      : [...this.marks, tile].sort((a, b) => a - b);
    // An item whose words were all unmarked goes.
    if (this.items) this.items = this.items.filter((item) => item.tiles.some((t) => this.marks.includes(t)));
  }

  async sort() {
    const l = this.layout;
    if (!l || !this.marks.length || this.sorting || this.marks.length > MARK_LIMIT) return;
    const marks = [...this.marks];
    const request = sortRequest(l, marks);
    this.sorting = Date.now();
    this.failure = null;
    try {
      const { items } = await api.sortMarks(request.sentences);
      // The text changed (or left the reader) meanwhile: the marks are gone.
      if (l.text !== this.layout?.text) return;
      // Keep what the learner changed on an item sorted the same way again.
      const before = new Map((this.items ?? []).map((item) => [item.tiles.join(), item]));
      this.items = listItems(request, items).map((item) => {
        const old = before.get(item.tiles.join());
        return old ? { ...item, text: old.text, kind: old.kind, on: old.on } : item;
      });
      const cards: Record<number, boolean> = {};
      // Off until asked for: the picked words are what the learner came for.
      for (const item of this.items) cards[item.sentence] = this.sentenceCards[item.sentence] ?? false;
      this.sentenceCards = cards;
      this.#sortedMarks = JSON.stringify(marks);
    } catch (error) {
      this.failure = failureOf(error);
    } finally {
      this.sorting = 0;
    }
  }

  /** Whether sentence `i` can be a sentence card. */
  sentenceFits(i: number): boolean {
    return (this.layout?.sentences[i]?.length ?? Infinity) <= SENTENCE_LIMIT;
  }

  /**
   * The cards to make, sentence by sentence: the checked items (with their
   * sentence as context), then that sentence's card if asked for.
   */
  queue(sentenceCards: boolean): QueueItem[] {
    const l = this.layout;
    if (!l || !this.items) return [];
    const out: QueueItem[] = [];
    const sentences = [...new Set(this.items.map((item) => item.sentence))].sort((a, b) => a - b);
    for (const sentence of sentences) {
      const context = l.sentences[sentence]!;
      for (const item of this.items) {
        if (item.sentence !== sentence || !item.on || !item.text.trim()) continue;
        const text = item.text.trim();
        out.push(text === context ? { kind: item.kind, text } : { kind: item.kind, text, context });
      }
      if (sentenceCards && this.sentenceCards[sentence] && this.sentenceFits(sentence)) {
        out.push({ kind: "sentence", text: context });
      }
    }
    return out;
  }

  /** The cards were queued: the marks become words already made. */
  sent() {
    this.made = [...new Set([...this.made, ...this.marks])];
    this.#reset(false);
  }
}

function newSource(): Source {
  return { saved() {} };
}

export const picker = new Picker();
