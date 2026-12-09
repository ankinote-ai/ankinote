import { describe, expect, it } from "vitest";

import { composing } from "./keys";

/** The tests run without a DOM: only the fields `composing` reads. */
const key = (fields: { isComposing?: boolean; keyCode?: number }) =>
  ({ key: "Enter", isComposing: false, keyCode: 13, ...fields }) as KeyboardEvent;

describe("composing", () => {
  it("is the input method's Enter while composing", () => {
    expect(composing(key({ isComposing: true }))).toBe(true);
  });

  it("is the input method's Enter in Safari, which only gives keyCode 229", () => {
    expect(composing(key({ keyCode: 229 }))).toBe(true);
  });

  it("is a plain Enter otherwise", () => {
    expect(composing(key({}))).toBe(false);
  });
});
