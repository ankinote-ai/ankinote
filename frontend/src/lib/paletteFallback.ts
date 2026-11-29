/**
 * The colours before JS runs, from the default palette in `palettes.json`
 * (light or dark as the system is, like the default "system" mode). Vite
 * puts it in index.html; theme.svelte.ts then sets the chosen palette on
 * :root's own style, which wins.
 */
type Tokens = {
  default: string;
  palettes: Record<string, { light: Record<string, string>; dark: Record<string, string> }>;
};

export function paletteFallbackCss(tokens: Tokens): string {
  const palette = tokens.palettes[tokens.default];
  if (!palette) throw new Error(`palettes.json: no default palette "${tokens.default}"`);
  const roles = (values: Record<string, string>) =>
    Object.entries(values)
      .map(([role, value]) => `--${role}: ${value};`)
      .join(" ");
  return `:root { ${roles(palette.dark)} }\n@media (prefers-color-scheme: light) { :root { ${roles(palette.light)} } }`;
}
