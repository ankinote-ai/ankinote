import { describe, expect, it } from "vitest";

import { browserNative, chineseScript } from "./languages";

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
