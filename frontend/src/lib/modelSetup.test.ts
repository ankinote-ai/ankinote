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
const { i18n } = await import("./i18n.svelte");

const providers: Provider[] = [
  {
    id: "gemini",
    label: "Gemini",
    recommended: true,
    recommended_locales: [],
    models: { text: "gemini-text", image: "gemini-image", speech: "gemini-tts" },
    base_url: "",
    key_url: "",
  },
  {
    id: "deepseek",
    label: "DeepSeek",
    recommended: false,
    recommended_locales: [],
    models: { text: "deepseek-chat" },
    base_url: "",
    key_url: "",
  },
  {
    id: "bailian",
    label: "Alibaba Cloud Bailian",
    recommended: false,
    recommended_locales: ["zh-CN"],
    models: { text: "qwen-text", image: "qwen-image", speech: "qwen-tts" },
    base_url: "",
    key_url: "",
  },
  {
    id: "volcengine",
    label: "Volcengine Ark",
    recommended: false,
    recommended_locales: [],
    models: { text: "ark-text", image: "ark-image" },
    base_url: "",
    key_url: "",
  },
  {
    id: "doubao_speech",
    label: "Doubao Speech",
    recommended: false,
    recommended_locales: [],
    models: { speech: "seed-tts-2.0" },
    base_url: "",
    key_url: "",
  },
  { id: CUSTOM, label: "Other", recommended: false, recommended_locales: [], models: {}, base_url: "", key_url: "" },
];

const view = (over: Partial<RouteView>): RouteView => ({
  profile: "default",
  provider: "gemini",
  model: "",
  base_url: "",
  key_hint: "",
  follows_preset: false,
  enabled: true,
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
  better_text_models: {},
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

describe("ModelSetup recommended provider", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    i18n.locale = "en";
  });

  const fresh = settings({ text: null, image: null, speech: null });

  it("picks Gemini first in most interface languages", async () => {
    i18n.locale = "ja";
    const setup = await loaded({ ...fresh, needs_setup: true });

    expect(setup.main).toBe("gemini");
    expect(setup.mainChoices.map((p) => p.id)).toEqual(["gemini", "deepseek", "bailian", "volcengine", CUSTOM]);
    expect(setup.label("bailian")).toBe("Alibaba Cloud Bailian");
  });

  it("picks Bailian first in Simplified Chinese, under its Chinese name", async () => {
    i18n.locale = "zh-CN";
    const setup = await loaded({ ...fresh, needs_setup: true });

    expect(setup.main).toBe("bailian");
    expect(setup.mainChoices.map((p) => p.id)).toEqual(["bailian", "gemini", "deepseek", "volcengine", CUSTOM]);
    expect(setup.isRecommended(setup.provider("gemini")!)).toBe(false);
    expect(setup.label("bailian")).toBe("阿里云百炼");
    expect(setup.label("volcengine")).toBe("火山方舟");
    expect(setup.label("doubao_speech")).toBe("豆包语音");
  });
});

describe("Volcengine Ark with Doubao Speech", () => {
  beforeEach(() => vi.clearAllMocks());

  it("leaves audio to Doubao Speech, with its own key", async () => {
    const setup = await loaded(settings({ text: null, image: null, speech: null }));

    setup.select("volcengine");
    expect(setup.routes.speech.provider).toBe(OFF);
    expect(setup.providersFor("speech").map((p) => p.id)).toContain("doubao_speech");

    setup.apiKey = "ark-key";
    setup.setRouteProvider("speech", "doubao_speech");
    setup.routes.speech.apiKey = "speech-key";

    expect(setup.main).toBe("volcengine");
    expect(setup.payload.text).toMatchObject({ provider: "volcengine", model: "ark-text", api_key: "ark-key" });
    expect(setup.payload.image).toMatchObject({ provider: "volcengine", model: "ark-image", api_key: "ark-key" });
    expect(setup.payload.speech).toMatchObject({
      provider: "doubao_speech",
      model: "seed-tts-2.0",
      api_key: "speech-key",
    });
  });
});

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

describe("ModelSetup.setEnabled", () => {
  beforeEach(() => vi.clearAllMocks());

  it("switches pictures off keeping the model, and back on", async () => {
    const setup = await loaded(settings({ text: null, image: null, speech: null }));
    setup.select("gemini");
    setup.apiKey = "AIza-key";
    setup.routes.image.model = "gemini-image-pro";

    setup.setEnabled("image", false);

    expect(setup.isOn("image")).toBe(false);
    expect(setup.routes.image).toMatchObject({ provider: "gemini", model: "gemini-image-pro" });
    expect(setup.payload.image).toMatchObject({ provider: "gemini", model: "gemini-image-pro", enabled: false });

    setup.setEnabled("image", true);

    expect(setup.payload.image).toMatchObject({ model: "gemini-image-pro", enabled: true });
  });

  it("starts a route never set up on the main key", async () => {
    const setup = await loaded(customSaved);
    setup.select("gemini");
    setup.routes.speech = { ...setup.routes.speech, provider: OFF, model: "" };
    expect(setup.canSwitch("speech")).toBe(true);

    setup.setEnabled("speech", true);

    expect(setup.routes.speech).toMatchObject({ provider: "gemini", model: "gemini-tts", enabled: true });
  });

  it("brings back a saved switched-off route as off, with its model", async () => {
    const setup = await loaded(
      settings({
        text: view({ model: "gemini-text", key_hint: "…k1" }),
        image: view({ model: "gemini-image", key_hint: "…k1", enabled: false }),
        speech: null,
      }),
    );

    expect(setup.routes.image).toMatchObject({ provider: "gemini", model: "gemini-image", enabled: false });
    expect(setup.ready).toBe(true);
    expect(setup.unchangedSave).toBe(true);
  });

  it("forgets a switched-off route that couldn't be switched back on", async () => {
    const setup = await loaded(settings({ text: null, image: null, speech: null }));
    setup.select("gemini");
    setup.apiKey = "AIza-key";
    setup.routes.image.model = "";

    setup.setEnabled("image", false);

    expect(setup.ready).toBe(true);
    expect(setup.payload.image).toBeNull();
  });

  it("keeps a switched-off route off on another main provider", async () => {
    const setup = await loaded(settings({ text: null, image: null, speech: null }));
    setup.select("deepseek");
    setup.setEnabled("image", false);

    setup.select("gemini");

    expect(setup.isOn("image")).toBe(false);
    expect(setup.routes.image.model).toBe("gemini-image");
  });
});

describe("ModelSetup.setRouteProvider", () => {
  beforeEach(() => vi.clearAllMocks());

  const geminiSaved = settings({
    text: view({ provider: "gemini", model: "gemini-text", key_hint: "…g1" }),
    image: view({ provider: "gemini", model: "gemini-image", key_hint: "…g1" }),
    speech: null,
  });

  it("makes the cards' provider the main one, keeping the other parts", async () => {
    const setup = await loaded(geminiSaved);

    setup.setRouteProvider("text", "deepseek");

    expect(setup.main).toBe("deepseek");
    expect(setup.routes.text).toMatchObject({ provider: "deepseek", model: "deepseek-chat" });
    expect(setup.routes.image).toMatchObject({ provider: "gemini", model: "gemini-image" });
    expect(setup.sameAsMain("text")).toBe(true);
  });

  it("keeps a typed key with the provider it was typed for", async () => {
    const setup = await loaded(geminiSaved);
    setup.apiKey = "new-gemini-key";

    setup.setRouteProvider("text", "deepseek");

    expect(setup.apiKey).toBe("");
    expect(setup.payload.image?.api_key).toBe("new-gemini-key");
    expect(setup.payload.text.api_key).toBeNull();
  });

  it("takes the key already typed for the new main provider", async () => {
    const setup = await loaded(geminiSaved);
    setup.setRouteProvider("speech", "deepseek");
    setup.routes.speech.apiKey = "ds-key";

    setup.setRouteProvider("text", "deepseek");

    expect(setup.apiKey).toBe("ds-key");
    expect(setup.payload.text.api_key).toBe("ds-key");
  });

  it("leaves the main provider alone when another part changes", async () => {
    const setup = await loaded(geminiSaved);

    setup.setRouteProvider("image", CUSTOM);

    expect(setup.main).toBe("gemini");
    expect(setup.routes.text.provider).toBe("gemini");
  });
});
