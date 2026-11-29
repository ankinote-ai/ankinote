import { describe, expect, it } from "vitest";

import tokens from "$themes/palettes.json";
import { paletteFallbackCss } from "./paletteFallback";

describe("paletteFallbackCss", () => {
  it("is the default palette, dark unless the system is light", () => {
    const palette = tokens.palettes[tokens.default as keyof typeof tokens.palettes];
    const css = paletteFallbackCss(tokens);
    const [dark, light] = css.split("@media (prefers-color-scheme: light)");
    for (const role of tokens.roles) {
      expect(dark).toContain(`--${role}: ${palette.dark[role as keyof typeof palette.dark]};`);
      expect(light).toContain(`--${role}: ${palette.light[role as keyof typeof palette.light]};`);
    }
  });

  it("refuses a default that isn't a palette", () => {
    expect(() => paletteFallbackCss({ ...tokens, default: "missing" })).toThrow(/missing/);
  });
});
