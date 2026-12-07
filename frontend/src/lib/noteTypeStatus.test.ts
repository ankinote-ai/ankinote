import { describe, expect, it } from "vitest";

import type { NoteTypeItem } from "./api";
import { needsSetUp, openingType } from "./noteTypeStatus";

const item = (key: string, over: Partial<NoteTypeItem> = {}): NoteTypeItem => ({
  key,
  name: key,
  deck: key,
  state: "synced",
  deck_exists: true,
  missing_fields: [],
  missing_templates: [],
  renamed_templates: [],
  css_differs: false,
  ...over,
});

const keys = ["word", "phrase", "sentence"];

describe("openingType", () => {
  it("opens on the first type Anki needs set up, not the first in the list", () => {
    const status = {
      word: item("word"),
      phrase: item("phrase", { state: "update", css_differs: true }),
      sentence: item("sentence", { state: "missing" }),
    };
    expect(openingType(keys, status)).toBe("phrase");
  });

  it("counts a missing deck as needing set-up", () => {
    const status = { word: item("word"), phrase: item("phrase"), sentence: item("sentence", { deck_exists: false }) };
    expect(needsSetUp(status.sentence)).toBe(true);
    expect(openingType(keys, status)).toBe("sentence");
  });

  it("opens on the first type when all are up to date or Anki hasn't answered", () => {
    const status = Object.fromEntries(keys.map((k) => [k, item(k)]));
    expect(openingType(keys, status)).toBe("word");
    expect(openingType(keys, null)).toBe("word");
  });
});
