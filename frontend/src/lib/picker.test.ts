import { beforeEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({ sortMarks: vi.fn() }));

vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  api,
}));

const { picker } = await import("./picker.svelte");

const TEXT = "The moon rose. Nobody was buying it.";

beforeEach(() => {
  picker.clear();
  api.sortMarks.mockReset().mockResolvedValue({
    items: [
      { text: "moon", kind: "word", marks: [1], sentence: 0, gloss: "" },
      { text: "buy it", kind: "phrase", marks: [2], sentence: 1, gloss: "" },
    ],
  });
  picker.text = TEXT;
  picker.read();
  picker.toggle(1); // moon
  picker.toggle(5); // buying
});

describe("Text picker", () => {
  it("leaves sentence cards unchecked: the picked words are what to learn", async () => {
    await picker.sort();

    expect(picker.queue(true)).toEqual([
      { kind: "word", text: "moon", context: "The moon rose." },
      { kind: "phrase", text: "buy it", context: "Nobody was buying it." },
    ]);
  });

  it("makes a sentence card once it is checked", async () => {
    await picker.sort();
    picker.sentenceCards[1] = true;

    expect(picker.queue(true).at(-1)).toEqual({ kind: "sentence", text: "Nobody was buying it." });
  });

  it("is a new text after New text, even the same words again", () => {
    const first = picker.source;
    picker.clear();
    picker.text = TEXT;
    picker.read();

    expect(picker.source).not.toBe(first);
  });

  it("stays the same text when it is opened to edit and read unchanged", () => {
    const first = picker.source;
    picker.edit();
    picker.read();

    expect(picker.source).toBe(first);
  });
});
