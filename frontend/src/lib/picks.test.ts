import { describe, expect, it } from "vitest";

import { adjacent, layout, listItems, sortRequest, wordsOf } from "./picks";

/** The tile index of the `n`th (from 0) occurrence of `word`. */
function at(l: ReturnType<typeof layout>, word: string, n = 0): number {
  const found = l.tiles
    .map((tile, i) => [l.text.slice(tile.start, tile.end), i] as const)
    .filter(([w]) => w === word);
  return found[n]![1];
}

describe("layout", () => {
  it("shows every character of the text, words as tiles", () => {
    const text = "I'll pick you up, okay?\n\nSee you.";
    const l = layout(text);
    expect(l.pieces.map((p) => p.text).join("")).toBe(text);
    expect(l.tiles.map((t) => text.slice(t.start, t.end))).toEqual([
      "I'll",
      "pick",
      "you",
      "up",
      "okay",
      "See",
      "you",
    ]);
  });

  it("splits sentences, keeping an abbreviation inside its sentence", () => {
    const l = layout("Dr. Smith came late. He left with Mrs. Li, e.g. at six!\nNew line");
    expect(l.sentences).toEqual([
      "Dr. Smith came late.",
      "He left with Mrs. Li, e.g. at six!",
      "New line",
    ]);
  });

  it("splits Chinese into words", () => {
    const l = layout("我们明天去公园。");
    expect(l.tiles.length).toBeGreaterThan(2);
    expect(l.sentences).toEqual(["我们明天去公园。"]);
  });
});

describe("adjacent", () => {
  it("joins words across spaces and hyphens, not commas or sentences", () => {
    const l = layout("A well-known fact, okay. Next one");
    expect(adjacent(l, at(l, "well"))).toBe(true);
    expect(adjacent(l, at(l, "known"))).toBe(true);
    expect(adjacent(l, at(l, "fact"))).toBe(false);
    expect(adjacent(l, at(l, "okay"))).toBe(false);
  });
});

describe("sortRequest", () => {
  const text = "  Prices rise.\nThe manager tried to talk them into staying.";
  const l = layout(text);

  it("sends each marked sentence once, with marks relative to it", () => {
    const marks = [at(l, "into"), at(l, "rise"), at(l, "talk")];
    const request = sortRequest(l, marks);
    expect(request.sentences).toEqual([
      { text: "Prices rise.", marks: [{ start: 7, end: 11 }] },
      {
        text: "The manager tried to talk them into staying.",
        marks: [
          { start: 21, end: 25 },
          { start: 31, end: 35 },
        ],
      },
    ]);
    expect(request.tiles).toEqual([at(l, "rise"), at(l, "talk"), at(l, "into")]);
    expect(request.sentence).toEqual([0, 1]);
  });

  it("maps the sorted items back to the marked words and sentences", () => {
    const request = sortRequest(l, [at(l, "talk"), at(l, "into")]);
    const [item] = listItems(request, [
      { text: "talk someone into something", kind: "phrase", marks: [1, 2], sentence: 0, gloss: "说服" },
    ]);
    expect(item).toEqual({
      text: "talk someone into something",
      kind: "phrase",
      gloss: "说服",
      tiles: [at(l, "talk"), at(l, "into")],
      sentence: 1,
      on: true,
    });
    expect(wordsOf(l, item!.tiles)).toBe("talk … into");
    expect(l.sentences[item!.sentence]).toBe("The manager tried to talk them into staying.");
  });
});

describe("wordsOf", () => {
  it("keeps a stretch of neighbouring words as written", () => {
    const l = layout("A well-known fact.");
    expect(wordsOf(l, [at(l, "well"), at(l, "known")])).toBe("well-known");
  });
});
