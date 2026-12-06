import { describe, expect, it } from "vitest";

import { Drafts } from "./drafts.svelte";

describe("Drafts", () => {
  it("keeps what was typed when switching between Word, Phrase and Sentence", () => {
    const drafts = new Drafts();
    drafts.set("word", "take off");
    expect(drafts.get("phrase")).toBe("take off");
    expect(drafts.get("sentence")).toBe("take off");
  });

  it("gives STEM its own draft, so a sentence doesn't show up as a question", () => {
    const drafts = new Drafts();
    drafts.set("sentence", "So perhaps paradoxically, risk is low.");
    expect(drafts.get("stem")).toBe("");
    drafts.set("stem", "Why is the sky blue?");
    expect(drafts.get("sentence")).toBe("So perhaps paradoxically, risk is low.");
    expect(drafts.get("stem")).toBe("Why is the sky blue?");
  });
});
