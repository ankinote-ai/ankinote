/**
 * State for "Connect an AI model": the main provider is the one writing the
 * cards, and its one key serves every route it can (the wizard picks it from
 * tiles, Gemini recommended; Bailian in Simplified Chinese, as Gemini can't
 * be reached from mainland China). Any route can point at another provider with
 * its own key, from its row in the plan. Pictures and audio each have an
 * on/off switch that keeps their provider and model while off. Shared by the
 * wizard and Settings → Models.
 */
import { i18n, known, t } from "./i18n.svelte";
import {
  api,
  DraftError,
  ROUTES,
  type Provider,
  type Route,
  type RouteCheck,
  type RouteIn,
  type RoutesIn,
  type Settings,
} from "./api";

export const CUSTOM = "custom";
export const OFF = "off";

export type RouteState = {
  /** A provider id, or OFF: never set up (image and speech only). */
  provider: string;
  model: string;
  /** Switched off, keeping provider and model (image and speech only). */
  enabled: boolean;
  /** Only used when this route's provider differs from the main one. */
  apiKey: string;
  baseUrl: string;
  options: string[];
  optionsLoading: boolean;
  /** The last model list request failed or came back empty. */
  optionsFailed: boolean;
};

function emptyRoute(): RouteState {
  return { provider: OFF, model: "", enabled: true, apiKey: "", baseUrl: "", options: [], optionsLoading: false, optionsFailed: false };
}

export class ModelSetup {
  providers = $state<Provider[]>([]);
  saved = $state<Settings | null>(null);
  loadError = $state(false);

  /** The chosen main provider; its key is the one asked for at the top. */
  main = $state("");
  apiKey = $state("");
  routes = $state<Record<Route, RouteState>>({
    text: emptyRoute(),
    image: emptyRoute(),
    speech: emptyRoute(),
  });

  results = $state<Record<Route, RouteCheck> | null>(null);
  /** The payload the results belong to; editing anything invalidates them. */
  private resultsFor = $state("");
  private savedFor = $state("");
  testing = $state(false);
  saving = $state(false);
  draftError = $state<DraftError | null>(null);
  failed = $state(false);

  readonly payload = $derived(this.buildPayload());
  private readonly payloadKey = $derived(JSON.stringify(this.payload));
  readonly current = $derived(this.results !== null && this.resultsFor === this.payloadKey);
  readonly unchangedSave = $derived(
    this.saved !== null && !this.saved.needs_setup && this.savedFor === this.payloadKey,
  );
  readonly canContinue = $derived(
    this.unchangedSave || (this.current && this.results?.text.status === "ok"),
  );
  /** Whether any route uses the main provider's key. */
  readonly usesMain = $derived(ROUTES.some((route) => this.sameAsMain(route)));
  /** Whether anything differs from what picking the main provider sets, so "Advanced" opens. */
  readonly customized = $derived(
    ROUTES.some((route) => {
      const r = this.routes[route];
      // Pictures or audio switched off is a choice in the plan, not Advanced.
      if (route !== "text" && r.provider === OFF) return false;
      // A custom main provider writes the cards; nothing else follows from it.
      if (this.main === CUSTOM && route === "text") return r.provider !== CUSTOM;
      const model = this.provider(this.main)?.models[route];
      if (!model) return r.provider !== OFF;
      return r.provider !== this.main || r.model.trim() !== model;
    }),
  );
  /** Providers that can be the main one: any preset that writes cards, then a custom endpoint. */
  readonly mainChoices = $derived(
    [...this.providers]
      .filter((p) => p.id === CUSTOM || p.models.text)
      .sort(
        (a, b) =>
          Number(this.isRecommended(b)) - Number(this.isRecommended(a)) ||
          Number(a.id === CUSTOM) - Number(b.id === CUSTOM),
      ),
  );
  /** Every route that's on has a model, a key and (custom) an address. */
  readonly ready = $derived(ROUTES.every((route) => this.routeReady(route)));

  provider(id: string): Provider | undefined {
    return this.providers.find((p) => p.id === id);
  }

  /** Display name; the custom endpoint's name is a description, so it's translated, and so are brands with a local name. */
  label(id: string): string {
    if (id === CUSTOM) return t("model.custom");
    const key = `model.provider.${id}`;
    return known(key) ? t(key) : (this.provider(id)?.label ?? "");
  }

  /** The wizard's pick for the interface language. */
  isRecommended(p: Provider): boolean {
    const claimed = this.providers.some((x) => x.recommended_locales?.includes(i18n.locale));
    return claimed ? (p.recommended_locales?.includes(i18n.locale) ?? false) : p.recommended;
  }

  get mainProvider(): Provider | undefined {
    return this.provider(this.main);
  }

  /** Providers that can serve `route`. The custom endpoint can serve any. */
  providersFor(route: Route): Provider[] {
    return this.providers.filter((p) => p.id === CUSTOM || p.models[route]);
  }

  /** The hint for a saved key of this provider, e.g. "…a1b2". */
  savedKeyHint(providerId: string, baseUrl = ""): string {
    const views = this.saved ? Object.values(this.saved.models) : [];
    const view = views.find(
      (v) => v && v.key_hint && v.provider === providerId && (providerId !== CUSTOM || v.base_url === baseUrl),
    );
    return view?.key_hint ?? "";
  }

  sameAsMain(route: Route): boolean {
    return this.routes[route].provider === this.main;
  }

  /** Whether the route makes anything: set up and switched on. */
  isOn(route: Route): boolean {
    const r = this.routes[route];
    return r.provider !== OFF && r.enabled;
  }

  /** Whether this route can be tested and saved as it stands. */
  routeReady(route: Route): boolean {
    if (!this.isOn(route)) return route !== "text";
    return this.routeComplete(route);
  }

  /** Whether the route has a model, a key and (custom) an address. */
  private routeComplete(route: Route): boolean {
    const r = this.routes[route];
    if (r.provider === OFF || !r.model.trim()) return false;
    if (r.provider === CUSTOM) return r.baseUrl.trim() !== "";
    const key = this.sameAsMain(route) ? this.apiKey : r.apiKey;
    return key.trim() !== "" || this.savedKeyHint(r.provider) !== "";
  }

  async load() {
    try {
      const [providers, saved] = await Promise.all([api.providers(), api.settings()]);
      this.providers = providers;
      this.saved = saved;
    } catch {
      this.loadError = true;
      return;
    }
    const saved = this.savedMain();
    if (saved) {
      this.select(saved);
      this.savedFor = JSON.stringify(this.buildPayload());
    } else {
      this.select(this.providers.find((p) => this.isRecommended(p))?.id ?? this.providers[0]?.id ?? "");
    }
  }

  /** The main provider of a finished setup: the one writing the cards. */
  private savedMain(): string {
    const text = this.saved && !this.saved.needs_setup ? this.saved.models.text : null;
    return text && this.mainChoices.some((p) => p.id === text.provider) ? text.provider : "";
  }

  /**
   * Pick the main provider. The saved one gets back what was saved (its key
   * stays on the server); any other resets every route to its recommended
   * model, or off.
   */
  select(id: string) {
    if (id !== this.main) this.apiKey = "";
    this.main = id;
    this.draftError = null;
    if (this.saved && id === this.savedMain()) {
      for (const route of ROUTES) {
        const view = this.saved.models[route];
        this.routes[route] =
          view && this.provider(view.provider)
            ? {
                ...emptyRoute(),
                provider: view.provider,
                model: view.model,
                enabled: view.enabled,
                baseUrl: view.provider === CUSTOM ? view.base_url : "",
              }
            : emptyRoute();
      }
      return;
    }
    const provider = this.provider(id);
    for (const route of ROUTES) {
      const model = provider?.models[route];
      // A switched-off route stays off on the new provider.
      const enabled = route === "text" || this.routes[route].enabled;
      if (model) this.routes[route] = { ...emptyRoute(), provider: id, model, enabled };
      else if (id === CUSTOM && route === "text") this.routes[route] = { ...emptyRoute(), provider: id };
      else this.routes[route] = { ...emptyRoute(), enabled };
    }
  }

  /**
   * Point one route at another provider, using its recommended model; on or
   * off stays as it was. The cards' provider is the main one, so moving them
   * moves it too (the other parts stay where they are).
   */
  setRouteProvider(route: Route, id: string) {
    if (route === "text") this.moveMain(id);
    const model = id === OFF ? "" : (this.provider(id)?.models[route] ?? "");
    const enabled = this.routes[route].enabled;
    this.routes[route] = { ...emptyRoute(), provider: id, model, enabled };
    void this.loadOptions(route);
  }

  /**
   * Make `id` the main provider without touching the routes. A key typed so
   * far stays with its provider: the old main's moves to the routes still on
   * it, and one typed for the new main on another route becomes the main key.
   */
  private moveMain(id: string) {
    if (id === this.main) return;
    let key = "";
    for (const route of ROUTES) {
      const r = this.routes[route];
      if (r.provider === this.main) r.apiKey = this.apiKey;
      else if (r.provider === id && r.apiKey) key ||= r.apiKey;
    }
    this.main = id;
    this.apiKey = key;
  }

  /** Whether `route` has an on/off switch: it's set up, or the main key can make it. */
  canSwitch(route: Route): boolean {
    if (route === "text") return false;
    return this.routes[route].provider !== OFF || Boolean(this.mainProvider?.models[route]);
  }

  /**
   * Switch `route` on or off. Off keeps its provider and model; on, a route
   * never set up starts on the main key at its recommended model.
   */
  setEnabled(route: Route, on: boolean) {
    if (on && this.routes[route].provider === OFF) this.setRouteProvider(route, this.main);
    this.routes[route].enabled = on;
  }

  recommended(route: Route): string {
    return this.provider(this.routes[route].provider)?.models[route] ?? "";
  }

  private routeIn(route: Route): RouteIn | null {
    const r = this.routes[route];
    if (r.provider === OFF || !r.provider) return null;
    const key = r.provider === this.main ? this.apiKey : r.apiKey;
    return {
      provider: r.provider,
      model: r.model.trim(),
      base_url: r.provider === CUSTOM ? r.baseUrl.trim() : "",
      api_key: key.trim() || null,
      enabled: r.enabled,
    };
  }

  /** A switched-off route is kept only when it could be switched back on as it is. */
  private mediaIn(route: Route): RouteIn | null {
    if (!this.routes[route].enabled && !this.routeComplete(route)) return null;
    return this.routeIn(route);
  }

  private buildPayload(): RoutesIn {
    return {
      text: this.routeIn("text") ?? { provider: this.main, model: "", base_url: "", api_key: null, enabled: true },
      image: this.mediaIn("image"),
      speech: this.mediaIn("speech"),
    };
  }

  /** Whether there is a key (or, for a custom endpoint, an address) to list models with. */
  canListOptions(route: Route): boolean {
    const target = this.routeIn(route);
    if (!target) return false;
    if (target.provider === CUSTOM) return target.base_url !== "";
    return Boolean(target.api_key) || this.savedKeyHint(target.provider) !== "";
  }

  /** Fill a route's model suggestions from what the provider lists for this key. */
  async loadOptions(route: Route) {
    const target = this.routeIn(route);
    const r = this.routes[route];
    r.optionsFailed = false;
    if (!target || !this.canListOptions(route)) {
      if (target?.provider !== CUSTOM) r.options = [];
      return;
    }
    r.optionsLoading = true;
    try {
      const list = await api.listModels(route, target);
      r.options = list.models;
      r.optionsFailed = list.models.length === 0;
    } catch {
      r.options = [];
      r.optionsFailed = true;
    } finally {
      r.optionsLoading = false;
    }
  }

  async test() {
    this.testing = true;
    this.failed = false;
    this.draftError = null;
    const sent = this.payloadKey;
    try {
      this.results = await api.testModels(this.payload);
      this.resultsFor = sent;
    } catch (error) {
      this.results = null;
      if (error instanceof DraftError) this.draftError = error;
      else this.failed = true;
    } finally {
      this.testing = false;
    }
  }

  /** Save the routes; true when there is nothing left to do on this step. */
  async save(): Promise<boolean> {
    if (this.unchangedSave) return true;
    this.saving = true;
    this.failed = false;
    try {
      this.saved = await api.saveModels(this.payload);
      this.apiKey = "";
      for (const route of ROUTES) this.routes[route].apiKey = "";
      this.savedFor = this.payloadKey;
      return true;
    } catch (error) {
      if (error instanceof DraftError) this.draftError = error;
      else this.failed = true;
      return false;
    } finally {
      this.saving = false;
    }
  }
}
