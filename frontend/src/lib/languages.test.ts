import { describe, expect, it } from "vitest";

import { browserNative, chineseScript, isMonolingual, pairAllowed } from "./languages";

describe("chineseScript", () => {
  it.each([
    ["zh", "Hans"],
    ["zh-CN", "Hans"],
    ["zh-SG", "Hans"],
    ["zh-Hans", "Hans"],
    ["zh-TW", "Hant"],
    ["zh-HK", "Hant"],
    ["zh-MO", "Hant"],
    ["zh-Hant", "Hant"],
    ["zh-Hant-CN", "Hant"],
    // The script says it outright; the region only guesses.
    ["zh-Hans-HK", "Hans"],
    ["zh-Hans-TW", "Hans"],
    ["ZH-hant-tw", "Hant"],
  ])("%s is %s", (tag, script) => {
    expect(chineseScript(tag)).toBe(script);
  });

  it.each(["en", "ja-JP", "zhuang", ""])("%s isn't Chinese", (tag) => {
    expect(chineseScript(tag)).toBeNull();
  });
});

describe("browserNative", () => {
  it("reads a Simplified script tag in a Traditional region as Simplified", () => {
    expect(browserNative(["zh-Hans-HK"])).toBe("Chinese(Simplified)");
  });

  it("takes the first browser language ankinote knows", () => {
    expect(browserNative(["nl-NL", "zh-TW", "en"])).toBe("Chinese(Traditional)");
    expect(browserNative(["de-AT"])).toBe("German");
    expect(browserNative(["nl"])).toBeNull();
  });
});

// Monolingual cards (#4): the targets marked `monolingual` by GET /api/languages.
describe("monolingual pairs", () => {
  const monolingual = ["English"];

  it("English for English is monolingual", () => {
    expect(isMonolingual("English", "English", monolingual)).toBe(true);
  });

  it.each([
    ["Chinese(Simplified)", "English"],
    ["English", "French"],
    // Not in the server's list (yet).
    ["Japanese", "Japanese"],
    ["Chinese(Traditional)", "Chinese(Simplified)"],
  ])("%s for %s isn't", (native, target) => {
    expect(isMonolingual(native, target, monolingual)).toBe(false);
  });

  it("follows the server's list, not English", () => {
    expect(isMonolingual("English", "English", [])).toBe(false);
    expect(isMonolingual("French", "French", ["English", "French"])).toBe(true);
  });

});

// Only the pairs GET /api/languages offers can be chosen (2026-12-01).
describe("pairAllowed", () => {
  const pairs = { English: ["English"], "Chinese(Simplified)": ["English"], Japanese: ["English"] };

  it.each([
    ["Chinese(Simplified)", "English", true],
    ["English", "English", true],
    ["Japanese", "English", true],
    ["Japanese", "Japanese", false],
    ["Chinese(Simplified)", "Japanese", false],
    // Taken out: a saved German native is no choice.
    ["German", "English", false],
  ])("%s → %s allowed: %s", (native, target, allowed) => {
    expect(pairAllowed(native, target, pairs)).toBe(allowed);
  });
});
