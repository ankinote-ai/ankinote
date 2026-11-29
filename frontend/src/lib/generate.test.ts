import { beforeEach, describe, expect, it, vi } from "vitest";

import type { DraftNote, InputIssue } from "./api";

const api = vi.hoisted(() => ({
  generate: vi.fn(),
  saveDraft: vi.fn(),
  settings: vi.fn(),
}));

vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  api,
}));

const { session } = await import("./generate.svelte");

const note = (id: string): DraftNote => ({
  id,
  kind: "stem",
  headword: "Newton's second law?",
  variant: "formula",
  note_type: "AINote STEM Formula",
  deck: "AINote::STEM",
  gaps: [],
  css: "",
  cards: [],
  form: [],
  note_id: null,
  can_undo: false,
});

const typo: InputIssue = { kind: "typo", note: "", correction: "I overslept.", parts: [] };

/** Let the queue run: generation starts on a later tick. */
const settle = () => new Promise((resolve) => setTimeout(resolve, 0));

beforeEach(() => {
  session.rows.splice(0);
  api.generate.mockReset();
  api.saveDraft.mockReset();
});

describe("Generate session", () => {
  it("keeps a line's problems when saving it failed", async () => {
    session.kind = "sentence";
    api.generate.mockResolvedValue({ notes: [note("d1")], issues: [typo] });
    api.saveDraft.mockRejectedValue(new Error("Anki is not running"));
    session.add("I oversleeped.");
    await settle();
    const [row] = session.rows;

    await session.save(row!);

    expect(row!.state).toBe("ready");
    expect(row!.flagged).toBe(true);
    expect(session.readyCount).toBe(0); // "Save all" still leaves it
  });

  it("makes a STEM card again as a replacement for its draft", async () => {
    api.generate.mockResolvedValueOnce({ notes: [note("d1")] });
    api.generate.mockResolvedValueOnce({ notes: [note("d2")] });
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AINote::STEM", sync: null });
    session.addStem("F=ma");
    await settle();
    const [row] = session.rows;
    await session.save(row!);

    session.regenerate(row!);
    await settle();

    expect(api.generate.mock.calls[0]![2].replaces).toBeUndefined();
    expect(api.generate.mock.calls[1]![2].replaces).toBe("d1");
  });
});
