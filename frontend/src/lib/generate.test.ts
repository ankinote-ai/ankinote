import { beforeEach, describe, expect, it, vi } from "vitest";

import type { DraftNote, InputIssue, KeptRow } from "./api";

const api = vi.hoisted(() => ({
  generate: vi.fn(),
  listSenses: vi.fn(),
  saveDraft: vi.fn(),
  settings: vi.fn(),
  keptDrafts: vi.fn(),
  discardDraft: vi.fn(),
}));

vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  api,
}));

const { session } = await import("./generate.svelte");
const { Photo } = await import("./photo.svelte");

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
  session.selectedId = null;
  session.lastSaved = null;
  session.savedOpen = false;
  api.generate.mockReset();
  // Nothing to choose unless a test lists senses: the card is made at once.
  api.listSenses.mockReset().mockResolvedValue({ lemma: "", senses: [] });
  api.saveDraft.mockReset();
  api.keptDrafts.mockReset();
  api.discardDraft.mockReset().mockResolvedValue({ discarded: true });
});

const kept = (notes: DraftNote[], extra: Partial<KeptRow> = {}): KeptRow => ({
  kind: "word",
  text: "moon",
  context: null,
  as_typed: false,
  card_type: null,
  thinking: null,
  picture: null,
  issues: [],
  notes,
  ...extra,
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

  it("keeps a saved STEM row listed and selected, for a follow-up", async () => {
    api.generate.mockResolvedValue({ notes: [note("d1")] });
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AINote::STEM", sync: null });
    session.addStem("F=ma");
    await settle();
    const [row] = session.rows;

    await session.save(row!);

    expect(session.rows).toEqual([row]);
    expect(row!.state).toBe("saved");
    expect(row!.saveable).toBe(true); // rewritten, it's saved again
    expect(session.selectedId).toBe(row!.id);
    expect(session.lastSaved).toBeNull();
    expect(api.discardDraft).not.toHaveBeenCalled();
  });

  it("keeps a saved row listed, with its drafts, and moves on to the next card waiting", async () => {
    api.keptDrafts.mockResolvedValue({
      rows: [kept([note("d1"), note("d2")]), kept([note("d3")], { text: "sun" })],
    });
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AINote::English", sync: null });
    await session.restore();
    const [moon, sun] = session.rows;

    await session.save(moon!);

    expect(session.rows).toEqual([moon, sun]);
    expect(moon!.state).toBe("saved");
    expect(moon!.saved).toEqual({ note_id: 7, deck: "AINote::English", sync: null });
    expect(session.selectedId).toBe(sun!.id);
    expect(session.lastSaved).toEqual({ row: moon, saved: { note_id: 7, deck: "AINote::English", sync: null } });
    expect(session.savedOpen).toBe(false);
    // Its card can still be looked at: the server keeps the drafts until the row goes.
    expect(api.discardDraft).not.toHaveBeenCalled();
  });

  it("forgets a saved row's drafts once it is taken off the list", async () => {
    api.keptDrafts.mockResolvedValue({ rows: [kept([note("d1"), note("d2")])] });
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AINote::English", sync: null });
    await session.restore();
    const [moon] = session.rows;
    await session.save(moon!);

    session.remove(moon!);

    expect(session.rows).toEqual([]);
    expect(api.discardDraft.mock.calls).toEqual([["d1"], ["d2"]]);
  });

  it("saves every ready row with Save all, keeping them listed as saved", async () => {
    api.keptDrafts.mockResolvedValue({
      rows: [kept([note("d1")]), kept([note("d2")], { text: "sun" }), kept([note("d3")], { text: "star" })],
    });
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AINote::English", sync: null });
    await session.restore();
    const [moon, sun, star] = session.rows;
    session.select(sun!);

    session.saveAllReady();
    await settle();

    expect(session.rows).toEqual([moon, sun, star]);
    expect(session.rows.map((r) => r.state)).toEqual(["saved", "saved", "saved"]);
    expect(session.selectedId).toBe(sun!.id);
    expect(session.lastSaved?.row).toBe(star);
    expect(api.saveDraft.mock.calls).toEqual([["d1"], ["d2"], ["d3"]]);
  });

  it("doesn't make a saved word card again: Anki would have it twice", async () => {
    api.keptDrafts.mockResolvedValue({ rows: [kept([note("d1")])] });
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AINote::English", sync: null });
    await session.restore();
    const [moon] = session.rows;
    await session.save(moon!);

    session.regenerate(moon!);

    expect(moon!.state).toBe("saved");
    expect(api.generate).not.toHaveBeenCalled();
  });

  it("puts a saved card away when another input is chosen: it stays listed", async () => {
    api.keptDrafts.mockResolvedValue({ rows: [kept([note("d1")])] });
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AINote::English", sync: null });
    await session.restore();
    const [moon] = session.rows;
    await session.save(moon!);
    expect(session.selectedId).toBe(moon!.id);

    session.putAwaySaved();

    expect(session.selectedId).toBeNull();
    expect(session.lastSaved).toBeNull();
    expect(session.rows).toEqual([moon]);
  });

  it("keeps a card that still waits shown when another input is chosen", async () => {
    api.keptDrafts.mockResolvedValue({ rows: [kept([note("d1")])] });
    await session.restore();
    const [moon] = session.rows;

    session.putAwaySaved();

    expect(session.selectedId).toBe(moon!.id);
  });

  it("leaves the selection on another row when a row is saved", async () => {
    api.keptDrafts.mockResolvedValue({
      rows: [kept([note("d1")]), kept([note("d2")], { text: "sun" }), kept([note("d3")], { text: "star" })],
    });
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AINote::English", sync: null });
    await session.restore();
    const [moon, , star] = session.rows;
    session.select(star!);

    await session.save(moon!);

    expect(session.selectedId).toBe(star!.id);
  });

  it("leaves saved rows on the list with Discard all: they are in Anki", async () => {
    api.keptDrafts.mockResolvedValue({ rows: [kept([note("d1")]), kept([note("d2")], { text: "sun" })] });
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AINote::English", sync: null });
    await session.restore();
    const [moon] = session.rows;
    await session.save(moon!);

    session.discardAll();

    expect(session.rows).toEqual([moon]);
    expect(api.discardDraft.mock.calls).toEqual([["d2"]]);
  });

  it("keeps a row whose save failed, selected, with its drafts", async () => {
    api.generate.mockResolvedValue({ notes: [note("d1")] });
    api.saveDraft.mockRejectedValue(new Error("Anki is not running"));
    session.addStem("F=ma");
    await settle();
    const [row] = session.rows;

    await session.save(row!);

    expect(session.rows).toEqual([row]);
    expect(session.selectedId).toBe(row!.id);
    expect(api.discardDraft).not.toHaveBeenCalled();
  });

  it("takes a word line as typed: brackets don't mark a sentence any more", async () => {
    api.generate.mockResolvedValue({ notes: [note("d1")] });
    session.kind = "word";

    session.add("We sat on the [bank] of the river.");
    await settle();

    expect(api.generate.mock.calls[0]![1]).toBe("We sat on the [bank] of the river.");
    expect(api.generate.mock.calls[0]![2].context).toBeUndefined();
  });

  it("leaves pictures and audio to Settings → Models", async () => {
    api.settings.mockResolvedValue({
      needs_setup: false,
      ui_language: "zh-CN",
      defaults: { native_language: "zh-CN", target_language: "en-US", generate_image: true },
      anki_backend: "collection",
      anki_collection_path: "",
      models: { text: null, image: { provider: "gemini", enabled: true }, speech: { provider: "gemini", enabled: false } },
    });
    api.generate.mockResolvedValue({ notes: [note("d1")] });
    session.kind = "word";
    await session.load();

    session.add("moon");
    await settle();

    const options = api.generate.mock.calls[0]![2];
    expect(options).not.toHaveProperty("image");
    expect(options).not.toHaveProperty("audio");
    // The wait it shows: a picture is coming, audio isn't.
    expect(session.rows[0]!.asked).toEqual({ image: true, audio: false });
  });

  it("brings back the rows the server kept unsaved, as they were asked for", async () => {
    api.keptDrafts.mockResolvedValue({
      rows: [
        kept([note("d1"), note("d2")], { context: "The moon rose.", as_typed: true, issues: [typo] }),
        kept([note("d3")], {
          kind: "stem",
          text: "",
          card_type: "formula",
          thinking: "high",
          picture: { data: "iVBO", mime: "image/png" },
        }),
      ],
    });

    await session.restore();

    const [word, stem] = session.rows;
    expect(session.rows).toHaveLength(2);
    expect(word!.state).toBe("ready");
    expect(word!.notes.map((n) => n.id)).toEqual(["d1", "d2"]);
    expect([word!.text, word!.context, word!.asTyped]).toEqual(["moon", "The moon rose.", true]);
    expect(word!.flagged).toBe(true);
    expect([stem!.cardType, stem!.thinking]).toEqual(["formula", "high"]);
    expect(stem!.picture).toEqual({ data: "iVBO", mime: "image/png", url: "data:image/png;base64,iVBO" });
    expect(session.selectedId).toBe(word!.id);
  });

  it("restores before the rows made since, and never a row twice", async () => {
    api.generate.mockResolvedValue({ notes: [note("d2")] });
    session.kind = "word";
    session.add("sun");
    await settle();
    api.keptDrafts.mockResolvedValue({ rows: [kept([note("d1")]), kept([note("d2")], { text: "sun" })] });

    await session.restore();

    expect(session.rows.map((r) => r.notes[0]!.id)).toEqual(["d1", "d2"]);
  });

  it("discards the drafts of a row it removes", async () => {
    api.generate.mockResolvedValue({ notes: [note("d1"), note("d2")] });
    session.kind = "word";
    session.add("moon");
    await settle();

    session.remove(session.rows[0]!);

    expect(api.discardDraft.mock.calls).toEqual([["d1"], ["d2"]]);
  });

  it("discards a row brought back after a reload, and selects the next one", async () => {
    api.keptDrafts.mockResolvedValue({ rows: [kept([note("d1")]), kept([note("d2")], { text: "sun" })] });
    await session.restore();
    const [moon, sun] = session.rows;
    expect(session.selectedId).toBe(moon!.id);

    session.remove(moon!);

    expect(session.rows).toEqual([sun]);
    expect(session.selectedId).toBe(sun!.id);
    expect(api.discardDraft.mock.calls).toEqual([["d1"]]);
  });

  it("discards the notes a regeneration replaced, once the new ones are made", async () => {
    api.generate.mockResolvedValueOnce({ notes: [note("d1")] });
    api.generate.mockResolvedValueOnce({ notes: [note("d2")] });
    session.kind = "word";
    session.add("moon");
    await settle();

    session.regenerate(session.rows[0]!);
    expect(api.discardDraft).not.toHaveBeenCalled();
    await settle();

    expect(api.discardDraft.mock.calls).toEqual([["d1"]]);
  });

  it("discards the notes of a line made again as corrected", async () => {
    api.generate.mockResolvedValueOnce({ notes: [note("d1")], issues: [typo] });
    api.generate.mockResolvedValue({ notes: [note("d2")] });
    session.kind = "sentence";
    session.add("I oversleeped.");
    await settle();

    session.replaceLine(session.rows[0]!, ["I overslept."]);

    expect(api.discardDraft.mock.calls).toEqual([["d1"]]);
  });

  it("turns a knowledge line about a word into a word line", async () => {
    const better = { kind: "word_card", note: "", correction: "serendipity", parts: [] } as const;
    api.generate.mockResolvedValueOnce({ notes: [note("d1")], issues: [better] });
    session.kind = "stem";
    session.add("What does serendipity mean?");
    await settle();

    session.replaceLine(session.rows[0]!, ["serendipity"], false, "word");
    await settle();

    expect(session.rows.map((r) => [r.kind, r.text])).toEqual([["word", "serendipity"]]);
    expect(api.discardDraft.mock.calls).toEqual([["d1"]]);
    // A word without a context sentence lists its senses first, as typed in.
    expect(api.listSenses).toHaveBeenCalledWith("word", "serendipity", false);
  });

  it("cancels a row still waiting its turn: it is never generated", async () => {
    api.generate.mockReturnValue(new Promise(() => {}));
    session.kind = "word";
    session.add("moon\nsun\nstar");
    await settle();
    const star = session.rows[2]!;
    expect(star.state).toBe("queued");

    session.cancel(star);
    await settle();

    expect(session.rows.map((r) => r.text)).toEqual(["moon", "sun"]);
    expect(api.generate).toHaveBeenCalledTimes(2);
  });

  it("cancels a row being generated: what it makes is discarded, and the next line starts", async () => {
    let finish!: (made: { notes: DraftNote[] }) => void;
    api.generate.mockReturnValueOnce(new Promise((resolve) => (finish = resolve)));
    api.generate.mockReturnValue(new Promise(() => {}));
    session.kind = "word";
    session.add("moon\nsun\nstar");
    await settle();
    const moon = session.rows[0]!;
    session.selectedId = moon.id;

    session.cancel(moon);
    await settle();
    expect(api.generate).toHaveBeenCalledTimes(3); // star took moon's turn
    expect(session.selectedId).toBe(session.rows[0]!.id);

    finish({ notes: [note("d1")] });
    await settle();

    expect(session.rows.map((r) => r.text)).toEqual(["sun", "star"]);
    expect(api.discardDraft.mock.calls).toEqual([["d1"]]);
  });

  it("discards every row, made or not, but leaves a save under way", async () => {
    api.keptDrafts.mockResolvedValue({
      rows: [kept([note("d1")]), kept([note("d2")], { text: "sun" }), kept([note("d3")], { text: "star" })],
    });
    await session.restore();
    const [, , star] = session.rows;
    star!.state = "saving";
    api.generate.mockReturnValue(new Promise(() => {}));
    session.kind = "word";
    session.add("sky");
    await settle();

    expect(session.discardable).toBe(3);
    expect(session.unsavedCount).toBe(2);
    session.discardAll();

    expect(session.rows).toEqual([star]);
    expect(session.selectedId).toBe(star!.id);
    expect(api.discardDraft.mock.calls).toEqual([["d1"], ["d2"]]);
  });

  describe("words picked from a text", () => {
    const saved = { note_id: 7, deck: "AINote::English", sync: null };
    const picks = [
      { kind: "word" as const, text: "moon", context: "The moon rose." },
      { kind: "word" as const, text: "sun", context: "The sun set." },
    ];

    beforeEach(() => {
      session.autoSave = true;
      api.saveDraft.mockResolvedValue(saved);
    });

    it("go to Anki as soon as they are made, the pick being the confirmation", async () => {
      api.generate.mockResolvedValueOnce({ notes: [note("d1")] }).mockResolvedValueOnce({ notes: [note("d2")] });

      session.addPicks(picks);
      await settle();
      await settle();

      expect(api.saveDraft.mock.calls).toEqual([["d1"], ["d2"]]);
      expect(session.rows.map((r) => r.state)).toEqual(["saved", "saved"]);
      expect(session.pendingCount).toBe(0);
    });

    it("stay in the list when the model saw a problem, or making them failed", async () => {
      api.generate.mockResolvedValueOnce({ notes: [note("d1")], issues: [typo] }).mockRejectedValueOnce(new Error("429"));

      session.addPicks(picks);
      await settle();
      await settle();

      expect(api.saveDraft).not.toHaveBeenCalled();
      expect(session.rows.map((r) => r.state)).toEqual(["ready", "failed"]);
      expect(session.pendingCount).toBe(2);
    });

    it("wait to be saved by hand with the switch off", async () => {
      session.autoSave = false;
      api.generate.mockResolvedValue({ notes: [note("d1")] });

      session.addPicks(picks.slice(0, 1));
      await settle();

      expect(api.saveDraft).not.toHaveBeenCalled();
      expect(session.rows.map((r) => r.state)).toEqual(["ready"]);
    });

    it("never saves typed lines by itself", async () => {
      session.kind = "word";
      api.generate.mockResolvedValue({ notes: [note("d1")] });

      session.add("moon");
      await settle();

      expect(api.saveDraft).not.toHaveBeenCalled();
    });

    it("selects the first row needing a look", async () => {
      api.generate.mockResolvedValueOnce({ notes: [note("d1")] }).mockResolvedValueOnce({ notes: [note("d2")], issues: [typo] });

      session.addPicks(picks);
      await settle();
      await settle();
      session.selectedId = null;
      session.selectPending();

      expect(session.selected?.text).toBe("sun");
    });
  });
});

describe("the saved cards, folded under the rest", () => {
  const saved = { note_id: 7, deck: "AINote::English", sync: null };

  /** Three rows brought back, moon and sun saved (sun last). */
  async function twoSaved() {
    api.keptDrafts.mockResolvedValue({
      rows: [kept([note("d1")]), kept([note("d2")], { text: "sun" }), kept([note("d3")], { text: "star" })],
    });
    api.saveDraft.mockResolvedValue(saved);
    await session.restore();
    const [moon, sun, star] = session.rows;
    session.select(star!);
    await session.save(moon!);
    await session.save(sun!);
    return { moon: moon!, sun: sun!, star: star! };
  }

  it("list the rows still to deal with first, then the saved ones, newest first", async () => {
    const { moon, sun, star } = await twoSaved();

    expect(session.waitingRows).toEqual([star]);
    expect(session.savedRows).toEqual([sun, moon]);
  });

  it("stay folded while there is another card to look at", async () => {
    await twoSaved();

    expect(session.savedOpen).toBe(false);
  });

  it("open when the card just saved is the one still shown", async () => {
    api.keptDrafts.mockResolvedValue({ rows: [kept([note("d1")])] });
    api.saveDraft.mockResolvedValue(saved);
    await session.restore();
    const [moon] = session.rows;

    await session.save(moon!);

    expect(session.selectedId).toBe(moon!.id);
    expect(session.savedOpen).toBe(true);
  });

  it("stay folded when picked cards save themselves: the reader is in view, not the card", async () => {
    api.generate.mockResolvedValue({ notes: [note("d1")] });
    api.saveDraft.mockResolvedValue(saved);
    session.autoSave = true;

    session.addPicks([{ kind: "word", text: "auction", context: "Multiple auctions going on." }]);
    await settle();
    await settle();

    expect(session.rows[0]!.state).toBe("saved");
    expect(session.savedOpen).toBe(false);
  });

  it("are skipped by the arrow keys while folded", async () => {
    const { sun, star } = await twoSaved();

    session.step(1);
    expect(session.selectedId).toBe(star.id);

    session.savedOpen = true;
    session.step(1);
    expect(session.selectedId).toBe(sun.id);
  });

  it("are all taken off the list with Clear, their drafts with them", async () => {
    const { moon, sun, star } = await twoSaved();
    session.select(sun);
    api.discardDraft.mockClear();

    session.clearSaved();

    expect(session.rows).toEqual([star]);
    expect(session.selectedId).toBeNull();
    expect(new Set(api.discardDraft.mock.calls.flat())).toEqual(new Set(["d1", "d2"]));
    expect(moon.state).toBe("saved");
  });
});

describe("cards picked from a text", () => {
  const word = (id: string): DraftNote => ({ ...note(id), kind: "word", headword: "incentive" });

  it("tell the reader what is being made from its text, and how many are in Anki", async () => {
    let finish!: (value: { notes: DraftNote[] }) => void;
    api.generate.mockReturnValue(new Promise((resolve) => (finish = resolve)));
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AnkiNote::Words", sync: null });
    session.autoSave = true;
    const text = { saved() {} };
    session.addPicks([{ kind: "word", text: "incentive", context: "as part of employee incentive programs" }], text);
    await settle();

    expect(session.working(text)).toBe(1);

    finish({ notes: [word("d1")] });
    await settle();
    await settle();

    expect(session.working(text)).toBe(0);
    expect(session.savedCount(text)).toBe(1);
  });

  it("aren't reported for another text: New text starts over", async () => {
    api.generate.mockResolvedValue({ notes: [word("d1")] });
    api.saveDraft.mockResolvedValue({ note_id: 7, deck: "AnkiNote::Words", sync: null });
    session.autoSave = true;
    const before = { saved() {} };
    session.addPicks([{ kind: "word", text: "incentive", context: "employee incentive programs" }], before);
    await settle();
    await settle();

    const after = { saved() {} };
    expect(session.savedCount(before)).toBe(1);
    expect(session.savedCount(after)).toBe(0);
    expect(session.working(after)).toBe(0);
  });
});

describe("the senses of a word typed on its own", () => {
  const DREAM = {
    lemma: "dream",
    senses: [
      { gloss: "梦", part_of_speech: "noun", pick: true },
      { gloss: "梦想", part_of_speech: "noun", pick: true },
      { gloss: "做梦", part_of_speech: "verb", pick: false },
    ],
  };

  beforeEach(() => {
    session.kind = "word";
  });

  it("are listed first, and the card waits for a choice", async () => {
    api.listSenses.mockResolvedValue(DREAM);
    session.add("dream");
    await settle();
    const [row] = session.rows;

    expect(api.listSenses).toHaveBeenCalledWith("word", "dream", false);
    expect(api.generate).not.toHaveBeenCalled();
    expect(row!.state).toBe("choosing");
    expect(row!.lemma).toBe("dream");
    expect(row!.choices!.map((c) => c.on)).toEqual([true, true, false]);
    expect(row!.cancellable).toBe(true);
  });

  it("make the card for exactly the senses checked", async () => {
    api.listSenses.mockResolvedValue(DREAM);
    api.generate.mockResolvedValue({ notes: [note("n1"), note("v1")] });
    session.add("dream");
    await settle();
    const row = session.rows[0]!;
    row.choices![1]!.on = false;
    row.choices![2]!.on = true;

    session.choose(row);
    await settle();

    expect(api.generate).toHaveBeenCalledWith(
      "word",
      "dream",
      expect.objectContaining({
        senses: [
          { gloss: "梦", part_of_speech: "noun" },
          { gloss: "做梦", part_of_speech: "verb" },
        ],
      }),
    );
    expect(row.state).toBe("ready");
  });

  it("make a word with one sense at once, as the model sees it", async () => {
    api.listSenses.mockResolvedValue({ lemma: "moon", senses: [{ gloss: "月亮", part_of_speech: "noun", pick: true }] });
    api.generate.mockResolvedValue({ notes: [note("d1")] });
    session.add("moon");
    await settle();

    expect(api.generate).toHaveBeenCalledWith("word", "moon", expect.objectContaining({ senses: undefined }));
    expect(session.rows[0]!.state).toBe("ready");
    expect(session.rows[0]!.rechoosable).toBe(true);
  });

  it("aren't listed for a word picked from a text: its sentence says which", async () => {
    api.generate.mockResolvedValue({ notes: [note("d1")] });
    session.addPicks([{ kind: "word", text: "dream", context: "I had a dream." }]);
    await settle();

    expect(api.listSenses).not.toHaveBeenCalled();
    expect(api.generate).toHaveBeenCalledOnce();
    expect(session.rows[0]!.rechoosable).toBe(false);
  });

  it("that can't be listed leave the card to be made as before", async () => {
    api.listSenses.mockRejectedValue(new Error("timeout"));
    api.generate.mockResolvedValue({ notes: [note("d1")] });
    session.add("dream");
    await settle();

    expect(api.generate).toHaveBeenCalledOnce();
    expect(session.rows[0]!.state).toBe("ready");
  });

  it("of a made card can be chosen again, or the card kept", async () => {
    api.listSenses.mockResolvedValue(DREAM);
    api.generate.mockResolvedValueOnce({ notes: [note("n1")] }).mockResolvedValueOnce({ notes: [note("v1")] });
    session.add("dream");
    await settle();
    const row = session.rows[0]!;
    row.choices![1]!.on = false;
    session.choose(row);
    await settle();

    session.changeSenses(row);
    expect(row.state).toBe("choosing");
    expect(row.choices!.map((c) => c.on)).toEqual([true, false, false]);
    session.keepCard(row);
    expect(row.state).toBe("ready");

    session.changeSenses(row);
    row.choices![0]!.on = false;
    row.choices![2]!.on = true;
    session.choose(row);
    await settle();

    expect(api.listSenses).toHaveBeenCalledOnce();
    expect(row.notes.map((n) => n.id)).toEqual(["v1"]);
    expect(api.discardDraft).toHaveBeenCalledWith("n1");
  });

  it("of a row waiting for a choice go with it when it is cancelled", async () => {
    api.listSenses.mockResolvedValue(DREAM);
    session.add("dream");
    await settle();

    session.cancel(session.rows[0]!);

    expect(session.rows).toEqual([]);
    expect(api.generate).not.toHaveBeenCalled();
  });
});

describe("a STEM photo the model turns down", () => {
  const picture = { data: "eA==", mime: "image/jpeg" as const, url: "data:image/jpeg;base64,eA==" };

  it("names the reason, and goes back to the input with its question", async () => {
    const { ApiError } = await import("./api");
    api.generate.mockRejectedValueOnce(new ApiError(422, "picture_unusable", "several"));
    session.addStem("Explain the method", picture);
    await settle();
    await settle();

    const [row] = session.rows;
    expect(row!.failure?.code).toBe("picture_several");

    const back = session.takeBack(row!);
    expect(back).toMatchObject({ text: "Explain the method", picture, failure: { code: "picture_several" } });
    expect(session.rows).toEqual([]);
  });

  it("is the only failure taken back: others are made again", async () => {
    const { ApiError } = await import("./api");
    api.generate.mockRejectedValueOnce(new ApiError(504, "timeout", ""));
    session.addStem("", picture);
    await settle();
    await settle();

    expect(session.takeBack(session.rows[0]!)).toBeNull();
    expect(session.rows).toHaveLength(1);
  });
});

describe("sentences ticked from a photo", () => {
  const saved = { note_id: 7, deck: "AINote::English", sync: null };

  /** A photo read into three sentences, the first two made into cards. */
  async function madeFrom(photo: InstanceType<typeof Photo>) {
    photo.state = "ok";
    photo.text = "It rained all day. We stayed home. Nobody minded.";
    photo.checked = { 0: true, 1: true };
    session.kind = "sentence";
    api.generate.mockResolvedValueOnce({ notes: [note("d1")] }).mockResolvedValueOnce({ notes: [note("d2")] });
    api.saveDraft.mockResolvedValue(saved);
    session.add(photo.takeChecked().join("\n"), photo.source);
    await settle();
    return session.rows.slice();
  }

  it("lets the photo go once every card made from it is in Anki", async () => {
    const photo = new Photo();
    const [first, second] = await madeFrom(photo);

    await session.save(first!);
    // A card from it still waits: more can be ticked meanwhile.
    expect(photo.active).toBe(true);

    await session.save(second!);
    expect(photo.active).toBe(false);
    expect(photo.text).toBe("");
  });

  it("keeps a photo taken since", async () => {
    const photo = new Photo();
    const [first, second] = await madeFrom(photo);
    photo.clear();
    photo.state = "ok";
    photo.text = "A new page.";

    await session.save(first!);
    await session.save(second!);

    expect(photo.text).toBe("A new page.");
  });

  it("keeps the photo when its cards were discarded, not saved", async () => {
    const photo = new Photo();
    await madeFrom(photo);

    session.discardAll();

    expect(photo.active).toBe(true);
  });

  it("follows a line made again in parts", async () => {
    const photo = new Photo();
    const [first, second] = await madeFrom(photo);
    api.generate.mockResolvedValueOnce({ notes: [note("d3")] });
    session.replaceLine(first!, ["It rained all day."]);
    await settle();

    await session.save(second!);
    expect(photo.active).toBe(true);
    await session.save(session.rows[0]!);
    expect(photo.active).toBe(false);
  });
});
