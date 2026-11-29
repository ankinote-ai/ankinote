import { describe, expect, it } from "vitest";

import tokens from "$themes/palettes.json";
import { paletteFallbackCss, savedPaletteScript, THEME_STORAGE_KEY } from "./paletteFallback";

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

describe("savedPaletteScript", () => {
  /** Run the script against a page whose storage holds `saved`. */
  function run(saved: string | null, systemDark = false) {
    const style: Record<string, string> = {};
    const root = {
      style: { setProperty: (name: string, value: string) => (style[name] = value), colorScheme: "" },
      dataset: {} as Record<string, string>,
    };
    const storage = { getItem: (key: string) => (key === THEME_STORAGE_KEY ? saved : null) };
    const matchMedia = () => ({ matches: systemDark });
    new Function("localStorage", "matchMedia", "document", savedPaletteScript(tokens))(storage, matchMedia, {
      documentElement: root,
    });
    return { style, root };
  }

  it("paints the saved palette and mode before the app runs", () => {
    const { style, root } = run(JSON.stringify({ palette: "kanagawa", mode: "dark" }));
    expect(style["--outer"]).toBe(tokens.palettes.kanagawa.dark.outer);
    expect(style["--on-accent"]).toBe(tokens.palettes.kanagawa.dark["on-accent"]);
    expect(root.style.colorScheme).toBe("dark");
    expect(root.dataset.theme).toBe("dark");
  });

  it("follows the system in system mode", () => {
    const saved = JSON.stringify({ palette: "gruvbox", mode: "system" });
    expect(run(saved, false).style["--tile"]).toBe(tokens.palettes.gruvbox.light.tile);
    expect(run(saved, true).style["--tile"]).toBe(tokens.palettes.gruvbox.dark.tile);
  });

  it.each([
    ["nothing saved", null],
    ["corrupt storage", "{"],
    ["an unknown palette", JSON.stringify({ palette: "toString", mode: "dark" })],
    ["an unknown mode", JSON.stringify({ palette: "kanagawa", mode: "dim" })],
  ])("leaves the fallback colours for %s", (_, saved) => {
    const { style, root } = run(saved);
    expect(style).toEqual({});
    expect(root.dataset.theme).toBeUndefined();
  });
});
