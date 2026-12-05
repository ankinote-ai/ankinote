import { describe, expect, it } from "vitest";

import { filterModels } from "./modelCombo";

const options = ["deepseek/deepseek-v4.1-flash", "deepseek/deepseek-v4.1-flash-fast", "Qwen/Qwen3.7-Max"];

describe("filterModels", () => {
  it("lists every model while nothing is typed", () => {
    expect(filterModels(options, "  ")).toEqual(options);
  });

  it("keeps the models containing what's typed, ignoring case", () => {
    expect(filterModels(options, "qwen")).toEqual(["Qwen/Qwen3.7-Max"]);
    expect(filterModels(options, "FLASH-fast")).toEqual(["deepseek/deepseek-v4.1-flash-fast"]);
  });

  it("is empty when nothing matches, so a model id of your own stays as typed", () => {
    expect(filterModels(options, "my-model")).toEqual([]);
  });
});
