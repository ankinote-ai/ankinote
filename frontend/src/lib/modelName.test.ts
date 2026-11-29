import { describe, expect, it } from "vitest";

import { displayModel } from "./modelName";

describe("displayModel", () => {
  it("drops the provider prefix, underscores included", () => {
    expect(displayModel("gemini/gemini-3-flash")).toBe("gemini-3-flash");
    expect(displayModel("fal_ai/fal-ai/flux/schnell")).toBe("fal-ai/flux/schnell");
  });

  it("keeps an id without one, and an organisation's name", () => {
    expect(displayModel("gpt-5.6-luna")).toBe("gpt-5.6-luna");
    expect(displayModel("Qwen/Qwen3-8B")).toBe("Qwen/Qwen3-8B");
  });
});
