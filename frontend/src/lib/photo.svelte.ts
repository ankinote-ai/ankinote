/**
 * A photo of a page, read into text by the main model
 * (`/api/reading/transcribe`): for the reader (Generate → Text) and for
 * ticking sentences to make sentence cards of (Generate → Sentence). A photo
 * is the other way in, instead of typing: while one is in use it takes the
 * text box's place. It stays in view while it's read and after, so the
 * learner can check what the model read, and tick more sentences while the
 * cards made from it wait; once the last of them is saved, it goes. A STEM question's photo isn't read
 * here: it goes with the question to the card model as it is, beside what's
 * typed. Like the picker, each lives at module level, so switching
 * workspaces keeps it.
 */
import { api, failureOf, type ApiFailure, type Transcript } from "./api";
import type { Source } from "./generate.svelte";
import { layout } from "./picks";
import { PictureError, readPicture, type Picture } from "./picture";
import { SENTENCE_LIMIT } from "./picker.svelte";

/** What became of the photo: being read, read (all or partly), or why not. */
export type PhotoState = "reading" | Transcript["status"] | "failed";

/**
 * A sentence read from the photo. Only a usable one can be ticked: one too
 * long for a card, or with words the model couldn't read (`…`), isn't worth
 * a card, so the learner has nothing to judge.
 */
export type PhotoSentence = { text: string; fits: boolean; unclear: boolean; usable: boolean };

/** The sentences of the text read, as the reader splits them. */
export function photoSentences(text: string): PhotoSentence[] {
  return layout(text)
    .sentences.filter((sentence) => sentence.trim())
    .map((sentence) => {
      const fits = sentence.length <= SENTENCE_LIMIT;
      const unclear = sentence.includes("…");
      return { text: sentence, fits, unclear, usable: fits && !unclear };
    });
}

export class Photo {
  picture = $state<Picture | null>(null);
  state = $state<PhotoState | null>(null);
  /** The text read; empty unless `ok` or `partial`. */
  text = $state("");
  /** Why the photo couldn't be read: a server failure, or `picture.<code>`. */
  failure = $state<ApiFailure | null>(null);
  /** Sentence (index into `sentences`) → ticked, to make a card of. */
  checked = $state<Record<number, boolean>>({});
  /** Sentences already made into cards, from this photo. */
  made = $state<Record<number, boolean>>({});

  readonly sentences: PhotoSentence[] = $derived(this.text ? photoSentences(this.text) : []);
  /** The model read text from it: there is something to use. */
  readonly read = $derived(this.state === "ok" || this.state === "partial");
  /** A photo is in use: it takes the text box's place. */
  readonly active = $derived(this.picture !== null || this.state !== null);
  /** Ticked sentences that can still be made: what Generate makes. */
  readonly count = $derived(
    this.sentences.filter((s, i) => this.checked[i] && s.usable && !this.made[i]).length,
  );

  /** Counts takes, so the answer about a photo since replaced is dropped. */
  #take = 0;
  #source: Source | null = null;

  /**
   * Given to the cards made from this photo: once the last is saved, the
   * photo has done its job and goes. One taken since stays.
   */
  get source(): Source {
    const take = this.#take;
    this.#source ??= { saved: () => take === this.#take && this.clear() };
    return this.#source;
  }

  /** `reads`: have the main model read the photo into text; otherwise only shrink and keep it. */
  constructor(readonly reads = true) {}

  /**
   * Shrink the photo, show it, and have it read. True once its text is in
   * `text` (or, when it isn't read, once it's kept); false when it couldn't
   * be read, or another photo replaced it.
   */
  async take(file: File): Promise<boolean> {
    const take = ++this.#take;
    this.#reset();
    this.state = "reading";
    let picture: Picture;
    try {
      picture = await readPicture(file);
    } catch (error) {
      if (take !== this.#take) return false;
      const code = error instanceof PictureError ? error.code : "read";
      this.state = "failed";
      this.failure = { code: `picture_${code}`, detail: "" };
      return false;
    }
    if (take !== this.#take) return false;
    this.picture = picture;
    if (!this.reads) {
      this.state = null;
      return true;
    }
    try {
      const transcript = await api.transcribe({ data: picture.data, mime: picture.mime });
      if (take !== this.#take) return false;
      this.state = transcript.status;
      this.text = transcript.text;
      // One usable sentence: nothing to choose, it's ticked already.
      const usable = this.sentences.flatMap((s, i) => (s.usable ? [i] : []));
      if (usable.length === 1) this.checked = { [usable[0]!]: true };
      return this.read;
    } catch (error) {
      if (take !== this.#take) return false;
      this.state = "failed";
      this.failure = failureOf(error);
      return false;
    }
  }

  /** The ticked sentences, now marked made: their text, one card each. */
  takeChecked(): string[] {
    const lines: string[] = [];
    this.sentences.forEach((sentence, i) => {
      if (!this.checked[i] || !sentence.usable || this.made[i]) return;
      lines.push(sentence.text);
      this.made[i] = true;
    });
    this.checked = {};
    return lines;
  }

  /** Show a photo turned down elsewhere (a STEM card's), with why. */
  refused(picture: Picture, failure: ApiFailure) {
    this.#take += 1;
    this.#reset();
    this.picture = picture;
    this.state = "failed";
    this.failure = failure;
  }

  /** Drop the photo; a reading still under way is ignored. */
  clear() {
    this.#take += 1;
    this.#reset();
  }

  #reset() {
    this.picture = null;
    this.state = null;
    this.text = "";
    this.failure = null;
    this.checked = {};
    this.made = {};
    this.#source = null;
  }
}

/** The photo read into the reader (Generate → Text). */
export const textPhoto = new Photo();
/** The photo sentences are picked from (Generate → Sentence). */
export const sentencePhoto = new Photo();
/** The photo of a STEM question: sent with what's typed, not read into text. */
export const stemPhoto = new Photo(false);
