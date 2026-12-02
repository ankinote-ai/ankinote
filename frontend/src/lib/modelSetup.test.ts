import { beforeEach, describe, expect, it, vi } from "vitest";

import type { Provider, RouteView, Settings } from "./api";

const api = vi.hoisted(() => ({
  providers: vi.fn(),
  settings: vi.fn(),
}));

vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  api,
}));

const { CUSTOM, ModelSetup, OFF } = await import("./modelSetup.svelte");

const providers: Provider[] = [
  {
    id: "gemini",
    label: "Gemini",
    recommended: true,
    models: { text: "gemini-text", image: "gemini-image", speech: "gemini-tts" },
    base_url: "",
    key_url: "",
  },
  { id: "deepseek", label: "DeepSeek", recommended: false, models: { text: "deepseek-chat" }, base_url: "", key_url: "" },
  { id: CUSTOM, label: "Other", recommended: false, models: {}, base_url: "", key_url: "" },
];

const view = (over: Partial<RouteView>): RouteView => ({
  profile: "default",
  provider: "gemini",
  model: "",
  base_url: "",
  key_hint: "",
  follows_preset: false,
  vision: "",
  ...over,
});

const settings = (models: Settings["models"]): Settings => ({
  needs_setup: false,
  ui_language: "en",
  defaults: { native_language: "en", target_language: "es", generate_image: false },
  anki_backend: "ankiconnect",
  anki_collection_path: "",
  models,
});

const customSaved = settings({
  text: view({ provider: CUSTOM, model: "my-model", base_url: "http://llm.local/v1", key_hint: "…a1b2" }),
  image: null,
  speech: null,
});

async function loaded(saved: Settings) {
  api.providers.mockResolvedValue(providers);
  api.settings.mockResolvedValue(saved);
  const setup = new ModelSetup();
  await setup.load();
  return setup;
}

describe("ModelSetup.select", () => {
  beforeEach(() => vi.clearAllMocks());

  it("brings back a saved custom endpoint after switching away and back", async () => {
    const setup = await loaded(customSaved);
    setup.select("gemini");
    expect(setup.routes.text.provider).toBe("gemini");

    setup.select(CUSTOM);

    expect(setup.routes.text).toMatchObject({ provider: CUSTOM, model: "my-model", baseUrl: "http://llm.local/v1" });
    expect(setup.savedKeyHint(CUSTOM, setup.routes.text.baseUrl)).toBe("…a1b2");
    expect(setup.unchangedSave).toBe(true);
  });

  it("brings back a saved preset's routes, including ones pointed elsewhere", async () => {
    const setup = await loaded(
      settings({
        text: view({ model: "gemini-pro", key_hint: "…k1" }),
        image: view({ model: "gemini-image", key_hint: "…k1" }),
        speech: null,
      }),
    );
    setup.select("deepseek");
    setup.select("gemini");

    expect(setup.routes.text).toMatchObject({ provider: "gemini", model: "gemini-pro" });
    expect(setup.routes.speech.provider).toBe(OFF);
    expect(setup.unchangedSave).toBe(true);
  });

  it("gives a provider that wasn't saved its recommended models", async () => {
    const setup = await loaded(customSaved);
    setup.select("gemini");

    expect(setup.routes.text).toMatchObject({ provider: "gemini", model: "gemini-text" });
    expect(setup.routes.speech).toMatchObject({ provider: "gemini", model: "gemini-tts" });
    expect(setup.unchangedSave).toBe(false);
  });
});

describe("ModelSetup.useMain", () => {
  beforeEach(() => vi.clearAllMocks());

  it("turns pictures off and back on with the main key, as a plan choice", async () => {
    const setup = await loaded(settings({ text: null, image: null, speech: null }));
    setup.select("gemini");

    setup.useMain("image", false);

    expect(setup.routes.image.provider).toBe(OFF);
    expect(setup.payload.image).toBeNull();
    expect(setup.customized).toBe(false);

    setup.useMain("image", true);

    expect(setup.routes.image).toMatchObject({ provider: "gemini", model: "gemini-image" });
  });
});
