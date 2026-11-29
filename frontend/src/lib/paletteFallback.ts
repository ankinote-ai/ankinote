/**
 * The first paint's colours, from `palettes.json`, for Vite to put in
 * index.html: a style with the default palette, then a script that paints a
 * saved choice over it before the app loads. theme.svelte.ts then sets the
 * same roles on :root's own style.
 */
type Tokens = {
  default: string;
  palettes: Record<string, { light: Record<string, string>; dark: Record<string, string> }>;
};

/** Where theme.svelte.ts keeps the chosen palette and mode. */
export const THEME_STORAGE_KEY = "ankinote.theme";

/** The default palette, light or dark as the system is (the default "system" mode). */
export function paletteFallbackCss(tokens: Tokens): string {
  const palette = tokens.palettes[tokens.default];
  if (!palette) throw new Error(`palettes.json: no default palette "${tokens.default}"`);
  const roles = (values: Record<string, string>) =>
    Object.entries(values)
      .map(([role, value]) => `--${role}: ${value};`)
      .join(" ");
  return `:root { ${roles(palette.dark)} }\n@media (prefers-color-scheme: light) { :root { ${roles(palette.light)} } }`;
}

/**
 * A saved palette and mode painted before the app's module loads, so a
 * choice other than the default doesn't flash the default first. Checks the
 * choice as theme.svelte.ts does and leaves the fallback when it's not valid.
 */
export function savedPaletteScript(tokens: Tokens): string {
  const palettes = Object.fromEntries(
    Object.entries(tokens.palettes).map(([id, p]) => [id, { light: p.light, dark: p.dark }]),
  );
  // Nothing in it may close the <script> that carries it.
  const data = JSON.stringify(palettes).replace(/</g, "\\u003c");
  return `(function () {
  try {
    var saved = JSON.parse(localStorage.getItem(${JSON.stringify(THEME_STORAGE_KEY)}) || "null");
    var palettes = ${data};
    if (!saved || !Object.prototype.hasOwnProperty.call(palettes, saved.palette)) return;
    if (["system", "light", "dark"].indexOf(saved.mode) < 0) return;
    var dark = saved.mode === "dark" || (saved.mode === "system" && matchMedia("(prefers-color-scheme: dark)").matches);
    var values = palettes[saved.palette][dark ? "dark" : "light"];
    var root = document.documentElement;
    for (var role in values) root.style.setProperty("--" + role, values[role]);
    root.style.colorScheme = dark ? "dark" : "light";
    root.dataset.theme = dark ? "dark" : "light";
  } catch (e) {
    // Storage blocked or corrupt: the default palette stays.
  }
})();`;
}
