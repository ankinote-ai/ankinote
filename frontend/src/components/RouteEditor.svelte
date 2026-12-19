<script lang="ts">
  import type { Route } from "../lib/api";
  import { t, type MessageKey } from "../lib/i18n.svelte";
  import { displayModel } from "../lib/modelName";
  import { CUSTOM, OFF, type ModelSetup } from "../lib/modelSetup.svelte";
  import ModelCombo from "./ModelCombo.svelte";
  import Switch from "./Switch.svelte";

  let {
    setup,
    route,
    inline = false,
    mainKey = false,
  }: {
    setup: ModelSetup;
    route: Route;
    /** Under its row in the plan, which already names it and has its switch. */
    inline?: boolean;
    /** Ask for the main key here (Settings has no key field above the plan). */
    mainKey?: boolean;
  } = $props();

  const r = $derived(setup.routes[route]);
  const choices = $derived(setup.providersFor(route));
  const same = $derived(setup.sameAsMain(route));
  /** This route's key is asked here: its own, or the main one where nothing above asks. */
  const keyHere = $derived(!same || (mainKey && route === "text"));
  const recommended = $derived(setup.recommended(route));
  const savedHint = $derived(
    keyHere && r.provider !== OFF ? setup.savedKeyHint(r.provider, r.baseUrl.trim()) : "",
  );
  const keyValue = $derived(same ? setup.apiKey : r.apiKey);

  function setKey(value: string) {
    if (same) setup.apiKey = value;
    else r.apiKey = value;
  }
  const id = $derived(`route-${route}`);
  const keyUrl = $derived(r.provider === OFF ? "" : (setup.provider(r.provider)?.key_url ?? ""));

  // Cloud TTS is set up in the Cloud console in three steps; the last one is the key.
  const GOOGLE_TTS_STEPS = [
    { text: "model.gtts.billing", link: "model.gtts.billingLink", url: "https://console.cloud.google.com/billing" },
    {
      text: "model.gtts.enable",
      link: "model.gtts.enableLink",
      url: "https://console.cloud.google.com/apis/library/texttospeech.googleapis.com",
    },
    { text: "model.gtts.key", link: "model.gtts.keyLink", url: "" },
  ] as const;

  let keyInput = $state<HTMLInputElement>();
  let urlInput = $state<HTMLInputElement>();

  /** Refresh was pressed with nothing to list models with: say what's missing until it's there. */
  let asked = $state<"" | "key" | "address">("");
  const missing = $derived(asked && !setup.canListOptions(route) ? asked : "");

  /**
   * List the provider's models; true when there's a list to show. Without a
   * key (or, for your own endpoint, an address) refresh still answers: it says
   * what to fill in and goes there; the main key and address may be the
   * fields above the plan.
   */
  async function fetchModels(): Promise<boolean> {
    if (!setup.canListOptions(route)) {
      const address = r.provider === CUSTOM && !r.baseUrl.trim();
      asked = address ? "address" : "key";
      const field = keyHere ? (address ? urlInput : keyInput) : document.getElementById(address ? "base-url" : "api-key");
      field?.focus();
      return false;
    }
    asked = "";
    await setup.loadOptions(route);
    return r.options.length > 0;
  }
</script>

<fieldset class="route" class:inline>
  <legend class:unseen={inline}>
    {#if setup.canSwitch(route) && !inline}
      <Switch checked={setup.isOn(route)} onchange={(on) => setup.setEnabled(route, on)}>
        {t(`model.route.${route}` as MessageKey)}
      </Switch>
    {:else}
      {t(`model.route.${route}` as MessageKey)}
    {/if}
  </legend>

  <div class="row">
    <label class="field provider">
      <span class="label">{t("model.provider")}</span>
      <select
        class="input"
        value={r.provider}
        onchange={(e) => setup.setRouteProvider(route, e.currentTarget.value)}
      >
        <!-- Off is the switch; with nothing set up yet, this asks for a choice. -->
        {#if r.provider === OFF}<option value={OFF} disabled>{t("model.pickProvider")}</option>{/if}
        {#each choices as p (p.id)}
          <option value={p.id}>{setup.label(p.id)}</option>
        {/each}
      </select>
    </label>

    {#if r.provider !== OFF}
      <div class="field model">
        <label class="label" for={`${id}-model`}>{t("model.model")}</label>
        <ModelCombo
          id={`${id}-model`}
          bind:value={r.model}
          options={r.options}
          {recommended}
          loading={r.optionsLoading}
          onfetch={fetchModels}
        />
      </div>
    {/if}
  </div>

  {#if r.provider === OFF}
    <p class="note">{t(`model.off.${route}` as MessageKey)}</p>
  {:else}
    <p class="note" aria-live="polite">
      {#if missing}
        {t(missing === "address" ? "model.addressFirst" : "model.keyFirst")}
      {:else if r.optionsLoading}
        {t("model.loadingModels")}
      {:else if r.optionsFailed}
        {t("model.fetchFailed")}
      {:else if recommended && r.model.trim() === recommended}
        {t("model.isRecommended")}
      {:else if recommended}
        <button class="link" onclick={() => (r.model = recommended)}>
          {t("model.useRecommended", { model: displayModel(recommended) })}
        </button>
      {/if}
      <!-- The main model's own key is the one above, not something it shares. -->
      {#if same && !keyHere && route !== "text"}<span class="same"> · {t("model.sameKey")}</span>{/if}
    </p>

    {#if keyHere}
      <div class="row">
        {#if r.provider === CUSTOM}
          <label class="field">
            <span class="label">{t("model.baseUrl")}</span>
            <input
              bind:this={urlInput}
              class="input mono"
              type="url"
              bind:value={r.baseUrl}
              placeholder="http://localhost:11434/v1"
              onchange={() => setup.loadOptions(route)}
            />
          </label>
        {/if}
        <label class="field">
          <span class="label">
            {r.provider === CUSTOM ? t("model.keyOptional") : t("model.routeKey", { name: setup.label(r.provider) })}
          </span>
          <!-- Not a login: password managers are told to leave it (see ModelStep's key). -->
          <input
            bind:this={keyInput}
            class="input mono"
            type="password"
            value={keyValue}
            oninput={(e) => setKey(e.currentTarget.value)}
            autocomplete="off"
            data-1p-ignore
            data-lpignore="true"
            data-bwignore
            data-form-type="other"
            placeholder={savedHint ? t("model.keySaved", { hint: savedHint }) : ""}
            onchange={() => setup.loadOptions(route)}
          />
        </label>
      </div>
      {#if r.provider === "google_tts"}
        <ol class="note steps">
          {#each GOOGLE_TTS_STEPS as step (step.text)}
            <li>
              {t(step.text)}
              {#if step.url || keyUrl}
                <a href={step.url || keyUrl} target="_blank" rel="noreferrer">{t(step.link)} ↗</a>
              {/if}
            </li>
          {/each}
        </ol>
      {:else if keyUrl}
        {#if r.provider === "doubao_speech"}<p class="note">{t("model.doubao.key")}</p>{/if}
        {#if r.provider === "volcengine_plan"}<p class="note">{t("model.volcplan.key")}</p>{/if}
        <a class="note key-link" href={keyUrl} target="_blank" rel="noreferrer">
          {t("model.getKey", { name: setup.label(r.provider) })} ↗
        </a>
      {/if}
    {/if}
  {/if}
</fieldset>

<style>
  .route {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin: 0;
    padding: 14px 0 0;
    border: 0;
    border-top: 1px solid var(--border);
    min-width: 0;
  }

  legend {
    float: left;
    width: 100%;
    padding: 0;
    margin-bottom: 4px;
    font-weight: 600;
  }

  /* Under its row: a panel of its own, named by the row (for screen readers here). */
  .route.inline {
    padding: 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
  }

  legend.unseen {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }

  .row {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 10px;
  }

  .row:has(.provider) {
    grid-template-columns: 200px minmax(0, 1fr);
  }

  .key-link,
  .steps a {
    align-self: flex-start;
    color: var(--accent);
  }

  .steps {
    margin: 0;
    padding-left: 1.4em;
  }

  .steps li + li {
    margin-top: 4px;
  }

  .steps a {
    white-space: nowrap;
  }

  @container app (max-width: 600px) {
    .row,
    .row:has(.provider) {
      grid-template-columns: minmax(0, 1fr);
    }
  }
</style>
