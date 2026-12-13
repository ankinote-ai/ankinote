<script lang="ts">
  import { ROUTES } from "../../lib/api";
  import ConnectionResults from "../../components/ConnectionResults.svelte";
  import ModelCombo from "../../components/ModelCombo.svelte";
  import RouteEditor from "../../components/RouteEditor.svelte";
  import SaveBar from "../../components/SaveBar.svelte";
  import StepNav from "../../components/StepNav.svelte";
  import Switch from "../../components/Switch.svelte";
  import { i18n, t, type MessageKey } from "../../lib/i18n.svelte";
  import { displayModel } from "../../lib/modelName";
  import { CUSTOM, ModelSetup, OFF } from "../../lib/modelSetup.svelte";
  import type { Provider, Route } from "../../lib/api";

  /**
   * `settings`: Settings → Models. The wizard picks one provider from tiles
   * and asks its key; Settings shows what each part uses and changes them one
   * by one. Either way a part changes from its row in the plan.
   */
  let { onnext = () => {}, settings = false }: { onnext?: () => void; settings?: boolean } = $props();

  const setup = new ModelSetup();
  let showKey = $state(false);
  /** The part whose row is open for changing, one at a time. */
  let editing = $state<Route | null>(null);

  void setup.load();

  const main = $derived(setup.mainProvider);
  const isCustom = $derived(setup.main === CUSTOM);
  const text = $derived(setup.routes.text);
  const savedHint = $derived(setup.savedKeyHint(setup.main, isCustom ? text.baseUrl.trim() : ""));
  const mainRoutes = $derived(ROUTES.filter((route) => setup.sameAsMain(route)));
  /** Names make room for a switch only when some line has one. */
  const anySwitch = $derived(ROUTES.some((route) => setup.canSwitch(route)));
  /** Pictures and audio are optional but worth having: off, the plan recommends them, once. */
  const offMedia = $derived((["image", "speech"] as const).filter((route) => setup.routes[route].provider === OFF));
  const recommend = $derived.by((): MessageKey | null => {
    if (offMedia.length === 2) return "model.recommend.both";
    return offMedia.length ? (`model.recommend.${offMedia[0]}` as MessageKey) : null;
  });
  // The main key can't make them (a custom endpoint may: it's just not set up for them).
  const elsewhereOnly = $derived(!isCustom && offMedia.some((route) => !main?.models[route]));
  /** The text model makes the saved target's cards worse: name the better one, quietly. */
  const betterText = $derived(setup.saved?.better_text_models[text.model]);
  const targetName = $derived(
    setup.saved ? t(`lang.${setup.saved.defaults.target_language}` as MessageKey) : "",
  );
  // Gemini's key steps (AI Studio, billing for pictures) are its own; others get the generic ones.
  const isGemini = $derived(main?.id === "gemini");
  const isBailian = $derived(main?.id === "bailian");
  const isVolcengine = $derived(main?.id === "volcengine");

  /** What a provider can make with its one key, for its tile. */
  function abilities(p: Provider): string {
    if (p.id === CUSTOM) return t("model.custom");
    const can = ROUTES.filter((route) => p.models[route]);
    if (can.length === ROUTES.length) return t("model.can.all");
    if (can.length === 1 && can[0] === "text") return t("model.can.textOnly");
    // Chinese and Japanese list with 、, not a comma.
    const sep = /^(zh|ja)/.test(i18n.locale) ? "、" : ", ";
    return can.map((route) => t(`model.route.${route}` as MessageKey)).join(sep);
  }

  function pick(id: string) {
    setup.select(id);
    showKey = false;
    editing = null;
  }

  /**
   * Who makes a part: off, or its provider. Your own endpoint goes by its
   * host, which says more than "OpenAI-compatible" once there's an address.
   */
  function maker(route: Route): string {
    const r = setup.routes[route];
    if (r.provider === OFF) return t("model.off");
    if (r.provider === CUSTOM) {
      try {
        return new URL(r.baseUrl.trim()).host || setup.label(CUSTOM);
      } catch {
        return setup.label(CUSTOM);
      }
    }
    return setup.label(r.provider);
  }

  function toggleEdit(route: Route) {
    editing = editing === route ? null : route;
    if (editing) void setup.loadOptions(editing);
  }

  /** Refresh on your own endpoint's model: it needs the address first. */
  let askedAddress = $state(false);

  async function fetchMainModels(): Promise<boolean> {
    if (!text.baseUrl.trim()) {
      askedAddress = true;
      document.getElementById("base-url")?.focus();
      return false;
    }
    await setup.loadOptions("text");
    return text.options.length > 0;
  }

  /** A new main key can list more models for the open part. */
  function refreshOptions() {
    if (editing) void setup.loadOptions(editing);
  }

  async function next() {
    if (await setup.save()) onnext();
  }

  let justSaved = $state(false);

  async function save() {
    justSaved = await setup.save();
  }

  const hint = $derived.by(() => {
    if (setup.canContinue) return "";
    if (setup.current && setup.results?.text.status !== "ok") {
      return t(settings ? "model.textFailedSave" : "model.textFailed");
    }
    return t(settings ? "model.testToSave" : "model.testFirst");
  });

  const errorText = $derived.by(() => {
    const error = setup.draftError;
    if (error) {
      return t(`model.err.${error.code}` as MessageKey, {
        route: t(`model.route.${error.route}` as MessageKey),
      });
    }
    return setup.failed ? t("model.err.server") : "";
  });
</script>


{#if setup.loadError}
  <p class="error" role="alert">{t("model.err.load")}</p>
{:else if main}
  {#snippet tile(p: Provider)}
    <label class="opt" class:custom={p.id === CUSTOM}>
      <input
        type="radio"
        name="main-provider"
        value={p.id}
        checked={setup.usesMain && setup.main === p.id}
        onchange={() => pick(p.id)}
      />
      <span class="name">
        <span class="radio" aria-hidden="true"></span>
        {p.id === CUSTOM ? t("model.customName") : setup.label(p.id)}
        {#if setup.isRecommended(p)}<span class="tag">{t("model.recommendedTag")}</span>{/if}
      </span>
      <span class="sub">{abilities(p)}</span>
    </label>
  {/snippet}

  <!-- The wizard: one provider and its key set up every part it can. -->
  {#if !settings}
    <fieldset class="mains">
      <legend class="label">{t("model.main")}</legend>
      <!-- The presets fill the grid; your own endpoint is a different kind of
           choice, so it gets its own row instead of being the odd one left over. -->
      <div class="grid">
        {#each setup.mainChoices.filter((p) => p.id !== CUSTOM) as p (p.id)}
          {@render tile(p)}
        {/each}
      </div>
      {#each setup.mainChoices.filter((p) => p.id === CUSTOM) as p (p.id)}
        {@render tile(p)}
      {/each}
      {#if setup.customized}<p class="note">{t("model.resetNote")}</p>{/if}
    </fieldset>

    {#if isCustom}
      <div class="field key">
        <label class="label" for="base-url">{t("model.baseUrl")}</label>
        <input
          id="base-url"
          class="input mono"
          type="url"
          bind:value={text.baseUrl}
          placeholder="http://localhost:11434/v1"
          autocomplete="off"
          spellcheck="false"
          autocapitalize="off"
          onchange={() => setup.loadOptions("text")}
        />
      </div>
    {:else}
      <section class="howto" aria-labelledby="howto-title">
        <h2 id="howto-title" class="label">{t("model.howTo")}</h2>
        <ol>
          <li>
            {#if isGemini}{t("model.howTo.key")}
            {:else if isBailian}{t("model.howTo.bailian.key")}
            {:else if isVolcengine}{t("model.howTo.volcengine.key")}
            {:else}{t("model.howTo.keyOther", { name: setup.label(main.id) })}{/if}
            {#if main.key_url}
              <a href={main.key_url} target="_blank" rel="noreferrer">
                {#if isGemini}{t("model.howTo.open")}
                {:else if isBailian}{t("model.howTo.bailian.open")}
                {:else if isVolcengine}{t("model.howTo.volcengine.open")}
                {:else}{t("model.howTo.openOther", { name: setup.label(main.id) })}{/if} ↗
              </a>
            {/if}
          </li>
          {#if isGemini && mainRoutes.includes("image")}<li>{t("model.howTo.billing")}</li>{/if}
        </ol>
        {#if isBailian}
          <p class="note">{t("model.howTo.bailian.payg")}</p>
        {/if}
        {#if isVolcengine}
          <p class="note">{t("model.howTo.volcengine.payg")}</p>
          <p class="note">{t("model.howTo.volcengine.speech")}</p>
        {/if}
        {#if isGemini}
          <p class="note">{t("model.howTo.noApis")}</p>
          {#if mainRoutes.includes("speech")}<p class="note">{t("model.howTo.freeLimits")}</p>{/if}
        {/if}
      </section>
    {/if}

    <div class="field key">
      <label class="label" for="api-key">
        {isCustom ? t("model.keyOptional") : t("model.routeKey", { name: setup.label(main.id) })}
      </label>
      <div class="key-row">
        <!-- Masked like a password, but not a login: password managers
             (1Password, LastPass, Bitwarden, Dashlane) are told to leave it,
             or Test and Save offer to save it as one. -->
        <input
          id="api-key"
          class="input mono"
          type={showKey ? "text" : "password"}
          bind:value={setup.apiKey}
          autocomplete="off"
          data-1p-ignore
          data-lpignore="true"
          data-bwignore
          data-form-type="other"
          spellcheck="false"
          autocapitalize="off"
          placeholder={savedHint ? t("model.keySaved", { hint: savedHint }) : ""}
          onchange={() => (isCustom ? setup.loadOptions("text") : refreshOptions())}
        />
        <button class="secondary" type="button" onclick={() => (showKey = !showKey)} aria-pressed={showKey}>
          {showKey ? t("model.hide") : t("model.show")}
        </button>
      </div>
    </div>

    {#if isCustom}
      <div class="field key">
        <label class="label" for="main-model">{t("model.model")}</label>
        <ModelCombo
          id="main-model"
          bind:value={text.model}
          options={text.options}
          loading={text.optionsLoading}
          onfetch={fetchMainModels}
        />
        {#if askedAddress && !text.baseUrl.trim()}
          <p class="note">{t("model.addressFirst")}</p>
        {:else if text.optionsLoading}
          <p class="note">{t("model.loadingModels")}</p>
        {:else if text.optionsFailed}
          <p class="note">{t("model.fetchFailed")}</p>
        {/if}
      </div>
    {/if}
  {/if}

  <!-- Each part on its row, changed from there: in the wizard the parts
       the provider can't make get set up elsewhere; in Settings this is
       the whole page. -->
  <div class="plan" class:first={settings}>
    <span class="label">{t("model.plan")}</span>
    <ul>
      {#each ROUTES as route (route)}
        {@const r = setup.routes[route]}
        {@const paused = r.provider !== OFF && !r.enabled}
        {@const open = editing === route}
        <li class:paused class:open>
          <div class="line">
            <!-- Pictures and audio switch on and off here, keeping their model; text lines up. -->
            {#if setup.canSwitch(route)}
              <Switch checked={setup.isOn(route)} onchange={(on) => setup.setEnabled(route, on)}>
                {t(`model.route.${route}` as MessageKey)}
              </Switch>
            {:else}
              <span class="route">
                {#if anySwitch}<span class="spacer"></span>{/if}{t(`model.route.${route}` as MessageKey)}
              </span>
            {/if}
            <span class="target">
              <!-- The wizard's tile already names the main provider. -->
              {#if setup.sameAsMain(route) && !settings}
                <span class="model">{displayModel(r.model)}</span>
              {:else}
                <span class="other">
                  {maker(route)}
                  {#if r.provider !== OFF}<span class="model">{displayModel(r.model)}</span>{/if}
                </span>
              {/if}
              {#if paused}<span class="tag-off">{t("model.disabled")}</span>{/if}
            </span>
            <button
              class="secondary edit"
              type="button"
              aria-expanded={open}
              aria-controls="edit-{route}"
              onclick={() => toggleEdit(route)}
            >
              {open ? t("model.close") : r.provider === OFF ? t("model.setUp") : t("model.change")}
            </button>
          </div>
          {#if open}
            <div class="editor" id="edit-{route}">
              <RouteEditor {setup} {route} inline mainKey={settings} />
            </div>
          {/if}
        </li>
      {/each}
    </ul>
    {#if betterText}
      <p class="note recommend">
        {t("model.betterText", { lang: targetName, model: displayModel(betterText) })}
      </p>
    {/if}
    {#if recommend}
      <p class="note recommend">
        {t(recommend)}
        {#if elsewhereOnly}{t("model.plan.unsupported", { name: setup.label(setup.main) })}{/if}
      </p>
    {/if}
  </div>

  <div class="test">
    <!-- Settings with nothing changed already works: testing is there, not urged. -->
    <button
      class={setup.current || (settings && setup.unchangedSave) ? "secondary" : "primary"}
      disabled={!setup.ready || setup.testing}
      onclick={() => setup.test()}
    >
      {setup.testing ? t("model.testing") : setup.results ? t("model.retest") : t("model.test")}
    </button>
  </div>

  {#if errorText}<p class="error" role="alert">{errorText}</p>{/if}

  {#if setup.current && setup.results}
    <ConnectionResults {setup} results={setup.results} {settings} />
  {/if}
{/if}

{#if settings}
  {#if setup.saved}
    <SaveBar
      onsave={save}
      changed={!setup.unchangedSave}
      canSave={setup.canContinue}
      busy={setup.saving}
      saved={justSaved}
      {hint}
    />
  {/if}
{:else}
  <StepNav {hint} onnext={next} nextDisabled={!setup.canContinue} busy={setup.saving} />
{/if}

<style>
  .label {
    font-size: 13px;
    font-weight: 400;
    color: var(--muted);
  }

  .mains {
    margin: 0 0 20px;
    padding: 0;
    border: 0;
    min-width: 0;
    max-width: 760px;
  }

  .mains legend {
    padding: 0;
    margin-bottom: 8px;
  }

  /* Three tiles a row (two on a phone); a last row that isn't full shares
     the whole width, so no tile is left hanging. */
  .mains .grid {
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 8px;
  }

  .mains .grid > .opt {
    grid-column: span 2;
  }

  .mains .grid > .opt:nth-last-child(2):nth-child(3n + 1),
  .mains .grid > .opt:last-child:nth-child(3n + 2) {
    grid-column: span 3;
  }

  .mains .grid > .opt:last-child:nth-child(3n + 1) {
    grid-column: span 6;
  }

  @container app (max-width: 600px) {
    .mains .grid {
      grid-template-columns: repeat(2, 1fr);
    }

    .mains .grid > .opt,
    .mains .grid > .opt:nth-last-child(2):nth-child(3n + 1),
    .mains .grid > .opt:last-child:nth-child(3n + 2),
    .mains .grid > .opt:last-child:nth-child(3n + 1) {
      grid-column: span 1;
    }

    .mains .grid > .opt:last-child:nth-child(odd) {
      grid-column: span 2;
    }
  }

  .opt {
    position: relative;
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
    cursor: pointer;
  }

  /* The radio stays focusable and announced; the tile is what shows. */
  .opt input {
    position: absolute;
    opacity: 0;
    width: 1px;
    height: 1px;
    margin: 0;
  }

  /* Your own endpoint: a full row under the presets, dashed until chosen. */
  .opt.custom {
    margin-top: 8px;
    flex-direction: row;
    flex-wrap: wrap;
    align-items: baseline;
    column-gap: 12px;
    border-style: dashed;
  }

  .opt:hover {
    border-color: var(--muted);
  }

  /* Chosen: a filled radio and a 2px frame, as in Appearance (--sel matches
     --outer in some light palettes, so the fill alone doesn't show). */
  .opt:has(input:checked) {
    border-style: solid;
    border-color: var(--accent);
    box-shadow: inset 0 0 0 1px var(--accent);
    background: var(--sel);
  }

  .opt:has(input:focus-visible) {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }

  .opt .name {
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 600;
  }

  .radio {
    width: 14px;
    height: 14px;
    flex: none;
    border: 2px solid var(--muted);
    border-radius: 50%;
  }

  .opt:has(input:checked) .radio {
    border-color: var(--accent);
    background: radial-gradient(var(--accent) 0 3px, transparent 3.5px);
  }

  .opt .tag {
    margin-left: 6px;
    white-space: nowrap;
    font-family: var(--mono);
    font-size: 12px;
    font-weight: 400;
    color: var(--accent);
  }

  .opt .sub {
    font-size: 13px;
    color: var(--muted);
  }

  .mains > .note {
    margin: 8px 0 0;
    max-width: 62ch;
  }

  /* "Not set up" or another provider: as quiet as a model name beside it. */
  .other {
    font-size: 14px;
    color: var(--muted);
  }

  .other .model {
    margin-left: 8px;
  }

  .howto {
    max-width: 62ch;
    margin: 0 0 20px;
    padding: 12px 16px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }

  .howto h2 {
    margin: 0 0 6px;
  }

  .howto ol {
    margin: 0 0 8px;
    padding-left: 1.4em;
  }

  .howto li + li {
    margin-top: 6px;
  }

  .howto .note + .note {
    margin-top: 6px;
  }

  .howto a {
    color: var(--accent);
    white-space: nowrap;
  }

  .key {
    max-width: 620px;
  }

  .key + .key {
    margin-top: 14px;
  }

  .key-row {
    display: flex;
    gap: 8px;
  }

  .key-row .input {
    flex: 1;
    min-width: 0;
  }

  .plan {
    margin: 16px 0 0;
    max-width: 760px;
  }

  /* Settings: the plan is the page. */
  .plan.first {
    margin-top: 0;
  }

  .plan ul {
    list-style: none;
    margin: 4px 0 0;
    padding: 0;
  }

  .plan li {
    padding: 2px 0;
  }

  .plan li + li {
    border-top: 1px solid var(--border);
  }

  /* Name, what makes it, and its button; the editor opens underneath. */
  .plan .line {
    display: grid;
    grid-template-columns: 9em minmax(0, 1fr) auto;
    column-gap: 12px;
    align-items: center;
    min-height: 48px;
  }

  .plan .route {
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 36px;
  }

  /* As wide as a switch, so every part's name lines up. */
  .plan .spacer {
    flex: none;
    width: 32px;
  }

  .plan .target {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    column-gap: 8px;
    min-width: 0;
  }

  /* Off, but kept: the model stays readable, faded, until switched back on. */
  .plan .paused .model,
  .plan .paused .other {
    opacity: 0.55;
  }

  .plan .tag-off {
    padding: 0 6px;
    border: 1px solid var(--border);
    border-radius: 4px;
    font-size: 12px;
    color: var(--muted);
  }

  .plan .recommend {
    margin-top: 6px;
  }

  .plan .model {
    font-family: var(--mono);
    font-size: 13px;
    color: var(--muted);
    overflow-wrap: anywhere;
  }

  .plan .edit {
    min-height: 36px;
    padding: 0 12px;
  }

  .plan .editor {
    margin: 4px 0 12px;
  }

  /* Phone: the name and its button on one line, what makes it under them. */
  @container app (max-width: 600px) {
    .plan .line {
      grid-template-columns: minmax(0, 1fr) auto;
      grid-template-areas: "name edit" "target target";
      row-gap: 2px;
      padding: 6px 0;
    }

    .plan .line > :global(:first-child) {
      grid-area: name;
    }

    .plan .target {
      grid-area: target;
    }

    .plan .edit {
      grid-area: edit;
    }
  }

  .test {
    margin: 20px 0 12px;
  }

  .test button:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  .error {
    margin: 0 0 12px;
    color: var(--err);
  }
</style>
