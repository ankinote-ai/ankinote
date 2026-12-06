import type { Kind } from "./api";

/**
 * What is typed in the Generate input, per kind. Word, Phrase and Sentence
 * share one draft, so a line typed under the wrong kind follows the switch;
 * a STEM question is a different thing and keeps its own.
 */
export class Drafts {
  language = $state("");
  stem = $state("");

  get(kind: Kind): string {
    return kind === "stem" ? this.stem : this.language;
  }

  set(kind: Kind, text: string) {
    if (kind === "stem") this.stem = text;
    else this.language = text;
  }
}
