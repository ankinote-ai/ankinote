import { describe, expect, it } from "vitest";

import { Photo, photoSentences } from "./photo.svelte";

describe("photoSentences", () => {
  it("splits the text read into sentences, as the reader does", () => {
    expect(photoSentences("Dr. Smith came late. He was tired.\n\nShe left.").map((s) => s.text)).toEqual([
      "Dr. Smith came late.",
      "He was tired.",
      "She left.",
    ]);
  });

  it("can't use a sentence too long for a card", () => {
    const long = `Then ${"word ".repeat(70).trim()}.`;
    const [first, second] = photoSentences(`It was late. ${long}`);
    expect(first).toEqual({ text: "It was late.", fits: true, unclear: false, usable: true });
    expect(second).toMatchObject({ fits: false, usable: false });
  });

  it("can't use a sentence with words the model couldn't read", () => {
    const [first, second] = photoSentences("The bus she usually … was gone. She walked home.");
    expect(first).toMatchObject({ unclear: true, usable: false });
    expect(second).toMatchObject({ unclear: false, usable: true });
  });

  it("splits Japanese at its full stops", () => {
    expect(photoSentences("朝刊を読む。駅まで歩いた。").map((s) => s.text)).toEqual(["朝刊を読む。", "駅まで歩いた。"]);
  });
});

describe("Photo.takeChecked", () => {
  it("gives the ticked sentences once and marks them made", () => {
    const photo = new Photo();
    photo.text = "It rained all day. We stayed home. Nobody minded.";
    photo.checked = { 0: true, 2: true };
    expect(photo.count).toBe(2);

    expect(photo.takeChecked()).toEqual(["It rained all day.", "Nobody minded."]);
    expect(photo.made).toEqual({ 0: true, 2: true });
    expect(photo.count).toBe(0);

    photo.checked = { 0: true, 1: true };
    expect(photo.count).toBe(1);
    expect(photo.takeChecked()).toEqual(["We stayed home."]);
  });

  it("skips a ticked sentence that can't be a card", () => {
    const photo = new Photo();
    photo.text = "It … rained. We stayed home.";
    photo.checked = { 0: true, 1: true };
    expect(photo.takeChecked()).toEqual(["We stayed home."]);
  });
});
