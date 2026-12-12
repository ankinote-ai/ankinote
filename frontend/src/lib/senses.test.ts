import { describe, expect, it } from "vitest";
import { canToggle, choicesOf, chosen, groups, type ListedSense } from "./senses";

const DREAM: ListedSense[] = [
  { gloss: "梦", part_of_speech: "noun", pick: true },
  { gloss: "梦想", part_of_speech: "noun", pick: true },
  { gloss: "做梦", part_of_speech: "verb", pick: false },
];

describe("choosing senses", () => {
  it("starts with the picked senses checked", () => {
    expect(chosen(choicesOf(DREAM))).toEqual([
      { gloss: "梦", part_of_speech: "noun" },
      { gloss: "梦想", part_of_speech: "noun" },
    ]);
  });

  it("groups a word's senses by part of speech", () => {
    expect(groups(choicesOf(DREAM)).map((g) => [g.part, g.items.map((c) => c.gloss)])).toEqual([
      ["noun", ["梦", "梦想"]],
      ["verb", ["做梦"]],
    ]);
  });

  it("never unchecks the last sense", () => {
    const choices = choicesOf([{ gloss: "a", part_of_speech: "noun", pick: true }]);
    expect(canToggle(choices, "word", choices[0]!)).toBe(false);
  });

  it("keeps three senses to a word's part of speech", () => {
    const choices = choicesOf(
      ["a", "b", "c", "d"].map((gloss) => ({ gloss, part_of_speech: "noun", pick: gloss !== "d" })),
    );
    choices.push({ gloss: "v", part_of_speech: "verb", on: false });
    expect(canToggle(choices, "word", choices[3]!)).toBe(false);
    expect(canToggle(choices, "word", choices[4]!)).toBe(true);
  });

  it("keeps three senses to a phrase in all", () => {
    const choices = choicesOf(
      ["a", "b", "c", "d"].map((gloss) => ({ gloss, part_of_speech: null, pick: gloss !== "d" })),
    );
    expect(canToggle(choices, "phrase", choices[3]!)).toBe(false);
  });

});
