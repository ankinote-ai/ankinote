/**
 * The Generate workspace's session: every line of input becomes a queue
 * row that generates in the background (a few at a time), and the preview
 * follows the selected row. Nothing reaches Anki until a row is saved.
 *
 * A saved row is in Anki: it stays on the list, marked saved, so the list
 * is everything made this session; the selection moves on to the next row
 * waiting (a STEM row stays shown, for a follow-up). Removed from the list,
 * its drafts go. A saved word, phrase or sentence isn't made again: Anki
 * would get its notes twice.
 *
 * A ready or saved note can have its fields edited first (`Editing`);
 * applying an edit replaces the note's preview, and a saved row goes back
 * to ready until it's saved again. A STEM note's editor previews the edit
 * live, and a STEM note can be rewritten by the model from an instruction.
 * Edits and rewrites can be undone.
 *
 * The model may report problems with a line (a likely typo, several
 * sentences on one line): the row is flagged and offers to correct or split
 * the line, or to keep the notes as made. "Save all" leaves flagged rows.
 * A misspelled word or phrase is made as the correction instead; the row
 * says so and can be made again as typed, but isn't held back.
 *
 * A word or phrase typed on its own has its senses listed first
 * (`senses.ts`): with more than one, the row waits as "choosing" while the
 * others go on, and is made for the senses checked. A made card can go back
 * to its list and be made again for others.
 *
 * Words and phrases can also be picked from a pasted text instead
 * (`picker.svelte.ts`): one row per pick, with its sentence as context.
 * Checking a pick already says "make this card", so with `autoSave` on a
 * picked row goes to Anki as soon as it's made; one the model saw a problem
 * with, or that failed, stays in the list for a look.
 *
 * The session lives at module level, so switching workspaces keeps it.
 * The server keeps the drafts on disk until they're saved or discarded, so
 * after a reload or a restart the page makes the unsaved rows again
 * (`restore`); a row it drops (removed, made again) discards its drafts.
 * An edit not yet applied lives only in the page.
 */
import { isMonolingual } from "./languages";
import type { Picture } from "./picture";
import { randomId } from "./randomId";
import { type ChosenSense, choicesOf, chosen, type SenseChoice } from "./senses";
import {
  api,
  type ApiFailure,
  type CardSide,
  type DraftNote,
  type FormField,
  type FormRow,
  failureOf,
  type FormValues,
  type InputIssue,
  type KeptRow,
  type Kind,
  type MathError,
  type SavedNote,
  type StemType,
  THINKING,
  type Thinking,
} from "./api";

/** Providers rate-limit; two at a time keeps a batch moving without 429s. */
const CONCURRENCY = 2;
const STORAGE_KEY = "ankinote.generate";

/**
 * Where rows came from (a photo's sentences), told once the last of them is
 * in Anki: its job is done.
 */
export type Source = { saved(): void };

/** A saved row stays listed, in Anki, until it's removed. */
export type RowState = "queued" | "listing" | "choosing" | "generating" | "ready" | "saving" | "saved" | "failed";
export type Failure = ApiFailure & { during: "generate" | "save" | "edit" | "rewrite" | "undo" };

/** The model turned down the row's photo (blurred, no question, several): go back to it, not Regenerate. */
export function refusedPhoto(row: { failure: Failure | null }): boolean {
  return row.failure?.during === "generate" && row.failure.code.startsWith("picture_");
}

/** Wait this long after the last keystroke before previewing an edit. */
const LIVE_DELAY_MS = 300;

/** The editor's working copy: a lines field is one text, one item per line. */
export type EditValues = Record<string, string | FormRow[]>;

function editValues(form: FormField[]): EditValues {
  return Object.fromEntries(
    form.map((f) => [f.key, f.type === "lines" ? f.value.join("\n") : $state.snapshot(f.value)]),
  );
}

function formValues(form: FormField[], values: EditValues): FormValues {
  return Object.fromEntries(
    form.map((f) => {
      const value = values[f.key]!;
      return [f.key, f.type === "lines" ? (value as string).split("\n") : $state.snapshot(value)];
    }),
  );
}

/** One note's fields being edited, until applied or cancelled. */
export class Editing {
  values = $state<EditValues>({});
  applying = $state(false);
  failure = $state<Failure | null>(null);
  /** STEM: the cards as the edit stands (null until it differs). */
  live = $state<CardSide[] | null>(null);
  /** STEM: why the edit as it stands can't be previewed (a blank field…). */
  liveFailure = $state<Failure | null>(null);
  readonly #original: string;
  #asked = 0;
  #timer: ReturnType<typeof setTimeout> | null = null;

  constructor(readonly note: DraftNote) {
    this.values = editValues(note.form);
    this.#original = JSON.stringify(this.payload());
  }

  /** Whether the editor shows the card beside the form as you type. */
  get isLive(): boolean {
    return this.note.kind === "stem";
  }

  /** Preview the edit as it stands, once typing pauses. */
  schedule() {
    if (!this.isLive) return;
    if (this.#timer) clearTimeout(this.#timer);
    this.#timer = setTimeout(() => void this.#preview(), LIVE_DELAY_MS);
  }

  stop() {
    if (this.#timer) clearTimeout(this.#timer);
    this.#asked += 1;
  }

  async #preview() {
    const asked = ++this.#asked;
    if (!this.changed) {
      this.live = null;
      this.liveFailure = null;
      return;
    }
    try {
      const { cards } = await api.previewDraft(this.note.id, this.payload());
      if (asked !== this.#asked) return;
      this.live = cards;
      this.liveFailure = null;
    } catch (error) {
      // Keep showing the last edit that could be previewed.
      if (asked === this.#asked) this.liveFailure = failureOf(error, "edit");
    }
  }

  payload(): FormValues {
    return formValues(this.note.form, this.values);
  }

  get changed(): boolean {
    return JSON.stringify(this.payload()) !== this.#original;
  }
}

export class Row {
  readonly id = randomId();
  state = $state<RowState>("queued");
  /** One note per part of speech for a word. */
  notes = $state<DraftNote[]>([]);
  /** Which of `notes` the preview shows. */
  pick = $state(0);
  startedAt = $state(0);
  /** What the generation under way was asked for besides the text. */
  asked = $state({ image: false, audio: false });
  failure = $state<Failure | null>(null);
  saved = $state<SavedNote | null>(null);
  /** When it was saved last: the saved rows list newest first. */
  savedAt = 0;
  /** Set while the selected note's fields are being edited. */
  editing = $state<Editing | null>(null);
  /** Set while the model rewrites the note; when it started. */
  rewriting = $state(0);
  /** The rewrite under way only fixes the formulas the preview couldn't show. */
  fixing = $state(false);
  undoing = $state(false);
  /** A rewrite or undo that didn't happen; the note is as it was. */
  changeFailure = $state<Failure | null>(null);
  /** Words and phrases: the senses were listed (or needn't be): the next step makes the card. */
  listed = false;
  /** The senses listed, checked or not, to choose from; null until listed. */
  choices = $state<SenseChoice[] | null>(null);
  /** The word or phrase as the list read it (its dictionary form). */
  lemma = $state("");
  /** The senses the card is made for; empty for the model's own. */
  senses = $state<ChosenSense[]>([]);
  /** What the model saw wrong with the line; the notes follow it as typed. */
  issues = $state<InputIssue[]>([]);
  /** The user chose to keep the notes despite `issues` (or saved them). */
  issuesKept = $state(false);

  /** STEM: the type asked for; undefined lets the model choose. */
  readonly cardType?: StemType;
  /** STEM: how hard the model thinks; undefined is the server's default. */
  readonly thinking?: Thinking;
  /** STEM: a picture of the question, read by the model. */
  readonly picture?: Picture;
  /** Words and phrases: the sentence the item was met in; regenerating keeps it. */
  readonly context?: string;
  /** Words and phrases: made from the spelling given, never a correction. */
  readonly asTyped: boolean;
  /** Checked in a text's list (`addPicks`): may be saved as soon as it's made. */
  readonly picked: boolean;
  /** Where the line came from, told once it and the rest from there are saved. */
  readonly source?: Source;

  constructor(
    readonly kind: Kind,
    readonly text: string,
    extra: {
      cardType?: StemType;
      thinking?: Thinking;
      picture?: Picture;
      context?: string;
      asTyped?: boolean;
      picked?: boolean;
      source?: Source;
    } = {},
  ) {
    this.cardType = extra.cardType;
    this.thinking = extra.thinking;
    this.picture = extra.picture;
    this.context = extra.context;
    this.asTyped = extra.asTyped ?? false;
    this.picked = extra.picked ?? false;
    this.source = extra.source;
  }

  get note(): DraftNote | null {
    return this.notes[this.pick] ?? null;
  }

  /** Has a preview that can be saved (again). */
  get saveable(): boolean {
    return this.notes.length > 0 && (this.state === "ready" || this.state === "saved");
  }

  /** Ready, with problems the user hasn't seen off yet (a correction included). */
  get noticed(): boolean {
    return this.state === "ready" && this.issues.length > 0 && !this.issuesKept;
  }

  /** Noticed for problems the notes still have: "Save all" waits for a decision. */
  get flagged(): boolean {
    return this.noticed && this.issues.some((issue) => issue.kind !== "corrected");
  }

  /** Not made yet, so nothing is lost by letting it go (one being made again keeps its card). */
  get cancellable(): boolean {
    const early = ["queued", "listing", "choosing", "generating"].includes(this.state);
    return early && !this.notes.length;
  }

  /** Can go back to its list of senses and be made for others. */
  get rechoosable(): boolean {
    const typed = (this.kind === "word" || this.kind === "phrase") && !this.context;
    return typed && this.state === "ready" && !this.editing && !this.busy && !!(this.choices || this.senses.length);
  }

  /**
   * Can be made again. Not a word, phrase or sentence once in Anki: its new
   * notes would be added beside the old ones (a STEM card replaces its note).
   */
  get remakeable(): boolean {
    return this.kind === "stem" || !this.notes.some((n) => n.note_id != null);
  }

  get busy(): boolean {
    return (
      this.state === "queued" ||
      this.state === "listing" ||
      this.state === "generating" ||
      this.state === "saving" ||
      !!this.rewriting ||
      this.undoing ||
      !!this.editing?.applying
    );
  }
}

/** A row the server kept unsaved, as it was before a reload or restart. */
function keptRow(kept: KeptRow): Row {
  const picture = kept.picture && { ...kept.picture, url: `data:${kept.picture.mime};base64,${kept.picture.data}` };
  const row = new Row(kept.kind, kept.text, {
    cardType: kept.card_type ?? undefined,
    thinking: kept.thinking ?? undefined,
    picture: picture ?? undefined,
    context: kept.context ?? undefined,
    asTyped: kept.as_typed,
  });
  row.notes = kept.notes;
  row.issues = kept.issues;
  row.senses = kept.senses ?? [];
  row.listed = true;
  row.state = "ready";
  return row;
}

/** The server forgets drafts the page dropped; one it can't reach is evicted later. */
/** Not under way: or under way but only being made, which a cancel lets go. */
/** Rows saved so far this page load, to order the saved rows by. */
let savedCount = 0;

function droppable(row: Row): boolean {
  if (row.state === "saved") return false;
  return row.state === "queued" || row.state === "listing" || row.state === "generating" || !row.busy;
}

function pending(row: Row): boolean {
  return row.state === "ready" || row.state === "failed" || row.state === "choosing";
}

/** A word or phrase typed on its own: its senses are listed before it's made. */
function needsList(row: Row): boolean {
  return (row.kind === "word" || row.kind === "phrase") && !row.context && !row.listed;
}

function discard(notes: DraftNote[]) {
  for (const note of notes) void api.discardDraft(note.id).catch(() => {});
}

type Stored = {
  kind: Kind;
  fromText: boolean;
  stemType: StemType | "auto";
  thinking: Thinking | "auto";
  autoSave: boolean;
};

function stored(): Partial<Stored> {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) ?? "{}") as Partial<Stored>;
  } catch {
    return {};
  }
}

class Session {
  rows = $state<Row[]>([]);
  selectedId = $state<string | null>(null);
  kind = $state<Kind>(stored().kind ?? "word");
  /** The input is a text to pick words and phrases from (`picker.svelte.ts`), not lines. */
  fromText = $state(stored().fromText ?? false);
  /** STEM: the type new rows ask for; "auto" lets the model choose. */
  // Procedure isn't offered as a chip; a choice saved before that falls back to Auto.
  stemType = $state<StemType | "auto">(
    stored().stemType === "procedure" ? "auto" : (stored().stemType ?? "auto"),
  );
  /** STEM: how hard the model thinks; "auto" leaves it to the server (medium). */
  thinking = $state<Thinking | "auto">(
    THINKING.includes(stored().thinking as Thinking) ? (stored().thinking as Thinking) : "auto",
  );
  /** Picked rows go to Anki as soon as they're made, without problems. */
  autoSave = $state(stored().autoSave ?? true);
  /** Whether an image model is set up: pictures and diagrams come with it. */
  imageAvailable = $state(true);
  /** Whether a speech model is set up: audio comes with it. */
  audioAvailable = $state(true);
  /** Whether the main model can read a picture; "unknown" may be tried. */
  vision = $state<"yes" | "no" | "unknown">("unknown");
  /** The saved pair explains the target in itself (English → English): no sentence cards. */
  monolingual = $state(false);
  /** Words of the saved target can be picked from a text (English only so far). */
  readingOffered = $state(true);
  /** The saved target language (`Language` value), once known. */
  target = $state("");
  /** The row saved last: the preview of the next one says where it went. */
  lastSaved = $state<{ row: Row; saved: SavedNote } | null>(null);
  /** The saved rows are unfolded under the rest. */
  savedOpen = $state(false);
  /** Ticks every second while something generates, for elapsed times. */
  now = $state(Date.now());

  #timer: ReturnType<typeof setInterval> | null = null;
  #saving: Promise<unknown> = Promise.resolve();
  /** The kept rows were brought back (once per page load). */
  #restored = false;

  readonly selected = $derived(this.rows.find((r) => r.id === this.selectedId) ?? null);
  /** The rows still to deal with (made, being made, or failed), in the order asked for. */
  readonly waitingRows = $derived(this.rows.filter((r) => r.state !== "saved"));
  /** The rows in Anki, newest first: folded under the rest unless `savedOpen`. */
  readonly savedRows = $derived(
    this.rows.filter((r) => r.state === "saved").sort((a, b) => b.savedAt - a.savedAt),
  );
  /** The rows as the list shows them, top to bottom. */
  readonly shownRows = $derived(this.savedOpen ? [...this.waitingRows, ...this.savedRows] : this.waitingRows);
  /** Ready rows "Save all" would save: not those flagged for a look first. */
  readonly readyCount = $derived(this.rows.filter((r) => r.state === "ready" && !r.flagged).length);
  /** Rows "Discard all" takes. */
  readonly discardable = $derived(this.rows.filter(droppable).length);
  /** Made and not saved: what "Discard all" asks about first. */
  readonly unsavedCount = $derived(this.rows.filter((r) => r.state === "ready").length);
  /** Made or failed, waiting for the user: to save, decide on, or make again. */
  readonly pendingCount = $derived(this.rows.filter(pending).length);

  constructor() {
    $effect.root(() => {
      $effect(() => {
        const value: Stored = {
          kind: this.kind,
          fromText: this.fromText,
          stemType: this.stemType,
          thinking: this.thinking,
          autoSave: this.autoSave,
        };
        try {
          localStorage.setItem(STORAGE_KEY, JSON.stringify(value));
        } catch {
          // Not persisted.
        }
      });
    });
  }

  /**
   * Learn which media will be made. Runs each time the
   * page opens, since Settings may have added or removed the image or speech
   * model. Only Settings counts: a key in the environment doesn't.
   */
  async load() {
    const restoring = this.#restored ? null : this.restore();
    this.#restored = true;
    try {
      const settings = await api.settings();
      this.imageAvailable = settings.models.image?.enabled ?? false;
      this.audioAvailable = settings.models.speech?.enabled ?? false;
      this.vision = settings.models.text?.vision || "unknown";
    } catch {
      // Keep what was known; a failed request shows on the row.
    }
    try {
      const languages = await api.languages();
      const monolingual = languages.targets.filter((t) => t.monolingual).map((t) => t.id);
      this.monolingual = isMonolingual(languages.native, languages.target, monolingual);
      // Sentence cards translate; a sentence choice saved before falls back.
      if (this.monolingual && this.kind === "sentence") this.kind = "word";
      this.readingOffered = languages.targets.find((t) => t.id === languages.target)?.reading ?? false;
      this.target = languages.target;
      // The Text input saved before falls back for a target it can't read.
      if (!this.readingOffered) this.fromText = false;
    } catch {
      // A sentence row would get the server's refusal.
    }
    // Not reached: try again the next time the page opens.
    if (restoring && !(await restoring)) this.#restored = false;
  }

  /**
   * Bring back the rows the server kept unsaved, before those made since;
   * a row the page already has isn't added twice. False if it can't tell.
   */
  async restore(): Promise<boolean> {
    let kept: KeptRow[];
    try {
      kept = (await api.keptDrafts()).rows;
    } catch {
      return false;
    }
    const shown = new Set(this.rows.flatMap((r) => r.notes.map((n) => n.id)));
    const rows = kept.filter((k) => !k.notes.some((n) => shown.has(n.id))).map(keptRow);
    if (!rows.length) return true;
    this.rows.unshift(...rows);
    if (!this.selected) this.selectedId = rows[0]!.id;
    return true;
  }

  /**
   * Queue one row per non-empty line, as typed; returns how many were added.
   * `source` is told once the last of them is saved.
   */
  add(input: string, source?: Source): number {
    const seen = new Set<string>();
    const rows = input
      .split("\n")
      .map((line) => line.trim())
      .filter((line) => line && !seen.has(line) && (seen.add(line), true))
      .map((line) => new Row(this.kind, line, { source }));
    this.#queue(rows);
    return rows.length;
  }

  /** Queue one row per word or phrase picked from a text; the same pick twice once. */
  addPicks(items: { kind: Kind; text: string; context?: string }[], source?: Source): number {
    const seen = new Set<string>();
    const rows = items
      .filter((item) => {
        const key = JSON.stringify([item.kind, item.text, item.context]);
        return !seen.has(key) && (seen.add(key), true);
      })
      .map((item) => new Row(item.kind, item.text, { context: item.context, picked: true, source }));
    this.#queue(rows);
    return rows.length;
  }

  /** How many cards from `source` are still being made or saved. */
  working(source: Source): number {
    return this.rows.filter((r) => r.source === source && r.busy).length;
  }

  /** How many cards from `source` are in Anki. */
  savedCount(source: Source): number {
    return this.rows.filter((r) => r.source === source && r.state === "saved").length;
  }

  #queue(rows: Row[]) {
    if (!rows.length) return;
    this.rows.push(...rows);
    // Follow the new input unless the user is looking at a finished card.
    if (!this.selected || !this.selected.saveable) this.selectedId = rows[0]!.id;
    this.#pump();
  }

  /** Queue one STEM card: the whole text is one question, with its picture if any. */
  addStem(input: string, picture?: Picture): boolean {
    const text = input.trim();
    if (!text && !picture) return false;
    const type = this.stemType !== "auto" ? this.stemType : undefined;
    const thinking = this.thinking !== "auto" ? this.thinking : undefined;
    const row = new Row("stem", text, { cardType: type, thinking, picture });
    this.rows.push(row);
    // Follow the new input unless the user is looking at a finished card.
    if (!this.selected || !this.selected.saveable) this.selectedId = row.id;
    this.#pump();
    return true;
  }

  /** Show the first row waiting for the user, unless one is shown already. */
  selectPending() {
    if (this.selected && pending(this.selected)) return;
    const row = this.rows.find(pending);
    if (row) this.selectedId = row.id;
  }

  /**
   * Another input was chosen: a saved card shown is put away (it stays
   * listed, a click away), and so is the line saying where the last one went.
   * A card still waiting for the user stays shown.
   */
  putAwaySaved() {
    if (this.selected?.state === "saved") this.selectedId = null;
    this.lastSaved = null;
  }

  select(row: Row) {
    this.selectedId = row.id;
    this.lastSaved = null;
    if (row.state === "saved") this.savedOpen = true;
  }

  /** Take every saved row off the list (they're in Anki), and their drafts. */
  clearSaved() {
    for (const row of this.savedRows) {
      if (row.busy) continue;
      row.editing?.stop();
      this.rows.splice(this.rows.indexOf(row), 1);
      discard(row.notes);
      if (this.selectedId === row.id) this.selectedId = null;
    }
    this.lastSaved = null;
    this.savedOpen = false;
  }

  /** Move the selection up (-1) or down (+1) the queue. */
  step(delta: number) {
    const rows = this.shownRows;
    if (!rows.length) return;
    this.lastSaved = null;
    const index = rows.findIndex((r) => r.id === this.selectedId);
    const next = index < 0 ? 0 : Math.min(Math.max(index + delta, 0), rows.length - 1);
    this.selectedId = rows[next]!.id;
  }

  regenerate(row: Row) {
    if (row.busy || row.state === "choosing" || !row.remakeable) return;
    row.editing?.stop();
    row.editing = null;
    row.state = "queued";
    row.failure = null;
    row.changeFailure = null;
    this.#pump();
  }

  /** Make the row's card for the senses checked on its list (again, for a made one). */
  choose(row: Row) {
    if (row.state !== "choosing" || !row.choices) return;
    const senses = chosen(row.choices);
    if (!senses.length) return;
    row.senses = senses;
    row.state = "queued";
    row.failure = null;
    row.changeFailure = null;
    this.#pump();
  }

  /** Back to a made card's list of senses, checked as it was made; listed first if not yet. */
  changeSenses(row: Row) {
    if (!row.rechoosable) return;
    row.failure = null;
    if (row.choices) {
      const made = new Set(row.senses.map((s) => `${s.part_of_speech}|${s.gloss}`));
      if (made.size) for (const c of row.choices) c.on = made.has(`${c.part_of_speech}|${c.gloss}`);
      row.state = "choosing";
      return;
    }
    row.listed = false;
    row.state = "queued";
    this.#pump();
  }

  /** Leave the list of senses for the card as it was made. */
  keepCard(row: Row) {
    if (row.state === "choosing" && row.notes.length) row.state = "ready";
  }

  /** Keep the notes as made, despite the problems the model saw in the line. */
  keepAsIs(row: Row) {
    row.issuesKept = true;
  }

  /**
   * Make `row`'s line again as `texts` (a corrected line, or one row per part
   * of a split line), in its place. The unsaved notes are dropped. `asTyped`
   * keeps a spelling the model corrected.
   */
  /** Make `row` again as `texts`, one row each; `kind` turns a knowledge line into a word or phrase. */
  replaceLine(row: Row, texts: string[], asTyped = false, kind: Kind = row.kind) {
    const lines = texts.map((text) => text.trim()).filter(Boolean);
    if (row.busy || row.state === "saved" || !lines.length) return;
    row.editing?.stop();
    const rows = lines.map((text) => new Row(kind, text, { context: row.context, asTyped, source: row.source }));
    this.rows.splice(this.rows.indexOf(row), 1, ...rows);
    discard(row.notes);
    if (this.selectedId === row.id) this.selectedId = rows[0]!.id;
    this.#pump();
  }

  /** Discard a row that isn't working (a saved row: take it off the list), and its drafts. */
  remove(row: Row) {
    if (row.busy) return;
    this.lastSaved = null;
    this.#drop(row);
  }

  /**
   * A STEM row whose photo the model turned down, taken off the list: its
   * question and photo, to go back to the input with the reason.
   */
  takeBack(row: Row): { text: string; picture: Picture; failure: Failure } | null {
    if (row.state !== "failed" || !row.picture || !refusedPhoto(row)) return null;
    this.#drop(row);
    return { text: row.text, picture: row.picture, failure: row.failure! };
  }

  /** Take a row not made yet off the list; one being generated is let go, and what it makes discarded. */
  cancel(row: Row) {
    if (!row.cancellable) return;
    this.lastSaved = null;
    this.#drop(row);
    this.#pump();
  }

  /** Every row and its drafts, made or not, but one saved, being saved, rewritten or undone. */
  discardAll() {
    for (const row of this.rows.filter(droppable)) {
      row.editing?.stop();
      this.#drop(row);
    }
    this.lastSaved = null;
    this.#pump();
  }

  /** Take `row` off the list and its drafts off the server; the next row is selected. */
  #drop(row: Row) {
    if (!this.rows.includes(row)) return;
    // The next row as the list shows it, else the one above.
    const shown = this.shownRows;
    const at = shown.indexOf(row);
    const next = at < 0 ? null : (shown[at + 1] ?? shown[at - 1] ?? null);
    this.rows.splice(this.rows.indexOf(row), 1);
    discard(row.notes);
    if (this.selectedId === row.id) this.selectedId = next?.id ?? null;
  }

  /** Start editing the note the preview shows. */
  edit(row: Row) {
    const note = row.note;
    if (!note || !row.saveable || row.editing || row.busy) return;
    row.changeFailure = null;
    row.editing = new Editing(note);
  }

  cancelEdit(row: Row) {
    if (row.editing?.applying) return;
    row.editing?.stop();
    row.editing = null;
  }

  /** Send the edit; on success the note's preview is replaced. False if it failed. */
  async applyEdit(row: Row): Promise<boolean> {
    const editing = row.editing;
    if (!editing || editing.applying) return false;
    if (!editing.changed) {
      editing.stop();
      row.editing = null;
      return true;
    }
    editing.stop();
    editing.applying = true;
    editing.failure = null;
    try {
      this.#replace(row, await api.editDraft(editing.note.id, editing.payload()));
      if (row.editing === editing) row.editing = null;
      return true;
    } catch (error) {
      editing.failure = failureOf(error, "edit");
      return false;
    } finally {
      editing.applying = false;
    }
  }

  /** A changed note takes the old one's place; Anki has the old one until saved again. */
  #replace(row: Row, updated: DraftNote) {
    const index = row.notes.findIndex((n) => n.id === updated.id);
    if (index >= 0) row.notes[index] = updated;
    if (row.state === "saved") {
      row.state = "ready";
      row.saved = null;
    }
    row.failure = null;
    row.changeFailure = null;
  }

  /** STEM: have the model rewrite the selected note. False if it didn't. */
  async rewrite(row: Row, instruction: string, cardType?: StemType): Promise<boolean> {
    return this.#remake(row, false, (id) => api.rewriteDraft(id, instruction.trim(), cardType));
  }

  /** STEM: have the model fix just the formulas the preview reported. */
  async fixLatex(row: Row, errors: MathError[]): Promise<boolean> {
    if (!errors.length) return false;
    return this.#remake(row, true, (id) => api.fixLatex(id, errors));
  }

  async #remake(row: Row, fixing: boolean, call: (id: string) => Promise<DraftNote>): Promise<boolean> {
    const note = row.note;
    if (!note || note.kind !== "stem" || !row.saveable || row.busy || row.editing) return false;
    row.rewriting = Date.now();
    row.fixing = fixing;
    row.changeFailure = null;
    this.#tick();
    try {
      this.#replace(row, await call(note.id));
      return true;
    } catch (error) {
      row.changeFailure = failureOf(error, "rewrite");
      return false;
    } finally {
      row.rewriting = 0;
      row.fixing = false;
      this.#tick();
    }
  }

  /** Put back the note as it was before its last edit or rewrite. */
  async undo(row: Row) {
    const note = row.note;
    if (!note?.can_undo || !row.saveable || row.busy || row.editing) return;
    row.undoing = true;
    row.changeFailure = null;
    try {
      this.#replace(row, await api.undoDraft(note.id));
    } catch (error) {
      row.changeFailure = failureOf(error, "undo");
    } finally {
      row.undoing = false;
    }
  }

  /**
   * Save every note of `row` (applying an open edit first); saves run one at
   * a time. A saved row stays listed as saved; one that failed stays
   * ready, saying why. `auto`: a pick saved by itself, not from the preview.
   */
  async save(row: Row, auto = false): Promise<void> {
    if (row.rewriting || row.undoing) return;
    if (row.editing && !(await this.applyEdit(row))) return;
    if (!row.saveable) return;
    row.state = "saving";
    row.failure = null;
    const run = this.#saving.then(async () => {
      try {
        let last: SavedNote | null = null;
        for (const note of row.notes) {
          last = await api.saveDraft(note.id);
          note.note_id = last.note_id;
        }
        row.saved = last;
        row.savedAt = ++savedCount;
        row.state = "saved";
        // Only once saved: a failed save leaves the problems to decide on.
        row.issuesKept = true;
        if (row.kind !== "stem") {
          // On to the next card waiting; a STEM row stays shown, for a follow-up.
          this.lastSaved = { row, saved: last! };
          if (this.selectedId === row.id) {
            const index = this.rows.indexOf(row);
            const next = [...this.rows.slice(index + 1), ...this.rows.slice(0, index)].find(pending);
            if (next) this.selectedId = next.id;
          }
          const source = row.source;
          if (source && !this.rows.some((r) => r.source === source && r.state !== "saved")) source.saved();
        }
        // Saved by hand and still shown (nothing else waits, or a STEM row): the
        // saved rows open to show where it went. A pick saved by itself wasn't looked at.
        if (!auto && this.selectedId === row.id) this.savedOpen = true;
      } catch (error) {
        row.failure = failureOf(error, "save");
        row.state = "ready";
      }
    });
    this.#saving = run;
    return run;
  }

  saveAllReady() {
    for (const row of this.rows) if (row.state === "ready" && !row.flagged) void this.save(row);
  }

  #pump() {
    let running = this.rows.filter((r) => r.state === "generating" || r.state === "listing").length;
    for (const row of this.rows) {
      if (running >= CONCURRENCY) break;
      if (row.state !== "queued") continue;
      running += 1;
      void (needsList(row) ? this.#list(row) : this.#generate(row));
    }
    this.#tick();
  }

  /**
   * List the senses of a word or phrase typed on its own. With more than one
   * (or for a made card going back to its list), the row waits for a choice;
   * otherwise it's made at once. A failed list makes the card as before: that
   * request says what's wrong, if anything is.
   */
  async #list(row: Row) {
    row.state = "listing";
    row.startedAt = Date.now();
    const kind = row.kind as "word" | "phrase";
    try {
      const listed = await api.listSenses(kind, row.text, row.asTyped);
      if (!this.rows.includes(row)) return;
      row.lemma = listed.lemma;
      row.choices = choicesOf(listed.senses);
    } catch {
      if (!this.rows.includes(row)) return;
    }
    row.listed = true;
    const many = (row.choices?.length ?? 0) > 1;
    row.state = row.choices?.length && (many || row.notes.length) ? "choosing" : "queued";
    if (row.state === "queued" && row.notes.length) row.state = "ready";
    this.#pump();
  }

  async #generate(row: Row) {
    row.state = "generating";
    row.startedAt = Date.now();
    row.saved = null;
    const pictures = row.kind === "word" || row.kind === "stem";
    // Pictures and audio follow Settings → Models; the server decides.
    const options = {
      card_type: row.cardType,
      thinking: row.thinking,
      reference_image: row.picture && { data: row.picture.data, mime: row.picture.mime },
      context: row.context,
      as_typed: row.asTyped || undefined,
      senses: row.senses.length ? row.senses : undefined,
      // Made again: a saved STEM card updates its note, even with a new front.
      replaces: row.kind === "stem" ? row.notes[0]?.id : undefined,
    };
    row.asked = {
      image: pictures && this.imageAvailable,
      audio: row.kind !== "stem" && this.audioAvailable,
    };
    try {
      const made = await api.generate(row.kind, row.text, options);
      if (!this.rows.includes(row)) {
        // Cancelled meanwhile: nothing will show these.
        discard(made.notes);
        return;
      }
      // Made again: the notes it had are gone from the page.
      discard(row.notes.filter((old) => !made.notes.some((n) => n.id === old.id)));
      row.notes = made.notes;
      row.issues = made.issues ?? [];
      row.issuesKept = false;
      row.pick = 0;
      row.state = "ready";
      if (row.picked && this.autoSave && !row.noticed) void this.save(row, true);
    } catch (error) {
      if (!this.rows.includes(row)) return;
      const failure = failureOf(error, "generate");
      // A STEM photo the model turned down: its reason is the code (`picture_several`).
      if (failure.code === "picture_unusable") failure.code = `picture_${failure.detail}`;
      row.failure = failure;
      row.state = "failed";
    }
    this.#pump();
  }

  #tick() {
    const active = this.rows.some((r) => r.state === "generating" || r.state === "listing" || r.rewriting);
    if (active && !this.#timer) {
      this.now = Date.now();
      this.#timer = setInterval(() => (this.now = Date.now()), 1000);
    } else if (!active && this.#timer) {
      clearInterval(this.#timer);
      this.#timer = null;
    }
  }
}

export const session = new Session();
