/** The rules every palette in palettes.json keeps (docs/design/design-language.md). */
import { describe, expect, it } from "vitest";

import tokens from "$themes/palettes.json";

/** WCAG 2 relative luminance of `#RRGGBB`. */
function luminance(hex: string): number {
  const [r, g, b] = [1, 3, 5].map((i) => {
    const c = parseInt(hex.slice(i, i + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!;
}

function contrast(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x);
  return (hi! + 0.05) / (lo! + 0.05);
}

const TEXT_ROLES = ["fg", "muted", "accent", "accent2", "ok", "warn", "err"] as const;

const cases = Object.entries(tokens.palettes).flatMap(([id, p]) =>
  (["light", "dark"] as const).map((mode) => [`${id} ${mode}`, p[mode] as Record<string, string>] as const),
);

describe.each(cases)("%s", (_, values) => {
  it("defines every role", () => {
    expect(Object.keys(values).sort()).toEqual([...tokens.roles].sort());
  });

  it.each(TEXT_ROLES)("%s reaches WCAG AA on --tile", (role) => {
    expect(contrast(values[role]!, values.tile!)).toBeGreaterThanOrEqual(4.5);
  });

  it("--on-accent reaches WCAG AA on --accent", () => {
    expect(contrast(values["on-accent"]!, values.accent!)).toBeGreaterThanOrEqual(4.5);
  });
});
