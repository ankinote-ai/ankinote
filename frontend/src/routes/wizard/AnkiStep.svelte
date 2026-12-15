<script lang="ts">
  import { onDestroy } from "svelte";
  import DeckRootField from "../../components/DeckRootField.svelte";
  import StepNav from "../../components/StepNav.svelte";
  import type { AnkiBackend, Direction, NoteTypeItem } from "../../lib/api";
  import { AnkiSetup, type Failure } from "../../lib/ankiSetup.svelte";
  import { t, tCode, type MessageKey } from "../../lib/i18n.svelte";

  /** `settings`: Settings → Anki; every action here saves itself, so no footer. */
  let {
    onback,
    onnext = () => {},
    settings = false,
    nextLabel,
  }: { onback?: () => void; onnext?: () => void; settings?: boolean; nextLabel?: string } = $props();

  const setup = new AnkiSetup();
  void setup.load();
  onDestroy(() => setup.dispose());

  let showPassword = $state(false);

  const status = $derived(setup.status);
  const sync = $derived(setup.sync);
  const builtin = $derived(setup.choice === "collection");
  const managed = $derived(builtin && !!status?.account_managed && setup.live);
  const directions = $derived(sync?.full_sync_required ? sync.directions : []);
  /**
   * One direction means Anki found one side empty: nothing gets replaced.
   * After AnkiNote's own field change, only uploading keeps that change.
   */
  const oneWay = $derived(
    setup.upgraded && directions.includes("upload")
      ? "upload"
      : directions.length === 1
        ? directions[0]!
        : null,
  );
  const choosing = $derived(
    setup.live && builtin && sync?.state === "needs_full_sync_choice" && !setup.syncing,
  );
  const showLogin = $derived(builtin && !managed && !setup.loggedIn && !setup.syncing);

  function failureText(failure: Failure | null): string {
    if (!failure) return "";
    // An unknown server code falls back to the generic message.
    return tCode("anki.err", failure.code, {
      url: status?.connect_url ?? "",
      path: status?.collection_path ?? "",
      detail: failure.detail,
    });
  }

  const openError = $derived(
    builtin && status?.open_error && !setup.live
      ? failureText({ scope: "connect", ...status.open_error })
      : "",
  );

  const syncLine = $derived.by((): { glyph: string; tone: string; text: string } | null => {
    if (!setup.live || !builtin || !sync || sync.state === "not_logged_in") return null;
    if (status?.busy) {
      return { glyph: "…", tone: "warn", text: t("anki.sync.full") };
    }
    if (setup.syncing) return { glyph: "…", tone: "warn", text: t("anki.sync.syncing") };
    if (sync.error === "credentials") return { glyph: "✗", tone: "err", text: t("anki.sync.credentials") };
    if (sync.state === "needs_full_sync_choice") {
      return { glyph: "!", tone: "warn", text: t(setup.upgraded ? "anki.sync.upgrade" : "anki.sync.choice") };
    }
    if (sync.error === "backup") return { glyph: "✗", tone: "err", text: t("anki.sync.backup") };
    if (sync.error === "media") {
      return { glyph: "!", tone: "warn", text: t("anki.sync.media") };
    }
    if (sync.state === "pending") {
      return {
        glyph: "!",
        tone: "warn",
        text: t(sync.initialized ? "anki.sync.offline" : "anki.sync.offlineFirst"),
      };
    }
    if (sync.state === "error") return { glyph: "✗", tone: "err", text: t("anki.sync.error") };
    return { glyph: "✓", tone: "ok", text: t("anki.sync.idle") };
  });

  /** Anki's own words for a sync it couldn't finish, so a screenshot says why. */
  const syncReason = $derived(
    syncLine?.tone === "err" && sync?.error === "driver" ? (sync.detail ?? "") : "",
  );

  const canRetry = $derived(
    setup.live && builtin && !setup.syncing && !!sync &&
      (sync.state === "pending" || (sync.state === "error" && sync.error !== "credentials")),
  );

  function pick(choice: AnkiBackend) {
    setup.select(choice);
  }

  function confirmFull(direction: Direction) {
    void setup.fullSync(direction);
  }

  const hint = $derived.by(() => {
    if (setup.ready) return "";
    if (setup.action === "types") return t("anki.types.working");
    if (!builtin) return t("anki.hint.desktop");
    if (choosing) return t(oneWay ? `anki.hint.go.${oneWay}` as MessageKey : "anki.hint.choice");
    return t(setup.loggedIn || managed ? "anki.hint.sync" : "anki.hint.builtin");
  });

  /** Note types by deck: the four STEM types share one, shown once across their rows. */
  const groups = $derived.by(() => {
    const out: { deck: string; types: NoteTypeItem[] }[] = [];
    for (const n of setup.noteTypes ?? []) {
      const last = out.at(-1);
      if (last?.deck === n.deck) last.types.push(n);
      else out.push({ deck: n.deck, types: [n] });
    }
    return out;
  });
  /** Nothing to look at when every type is in place and none was just changed: the list stays folded. */
  const typesSettled = $derived(
    !!setup.noteTypes?.every((n) => n.state === "synced" && (!n.result || n.result === "unchanged")),
  );
</script>

{#if setup.loadError}
  <p class="error" role="alert">{t("anki.err.load")}</p>
{:else if status}
  <div class="choices" role="radiogroup" aria-label={t("anki.choose")}>
    <button
      class="choice"
      role="radio"
      aria-checked={!builtin}
      disabled={!!setup.action}
      onclick={() => pick("connect")}
    >
      <span class="choice-title">
        <span class="dot" aria-hidden="true"></span>{t("anki.desktop")}
        {#if setup.desktopFound}<span class="tag found">{t("anki.desktop.found")}</span>{/if}
      </span>
      <span class="choice-text">{t("anki.desktop.text")}</span>
    </button>
    <button
      class="choice"
      role="radio"
      aria-checked={builtin}
      disabled={!status.builtin_available || !!setup.action}
      onclick={() => pick("collection")}
    >
      <span class="choice-title"><span class="dot" aria-hidden="true"></span>{t("anki.builtin")}</span>
      <span class="choice-text">
        {status.builtin_available ? t("anki.builtin.text") : t("anki.builtin.unavailable")}
      </span>
    </button>
  </div>

  {#if builtin}
    <section class="panel" aria-label={t("anki.builtin")}>
      {#if setup.desktopFound && !setup.live}
        <p class="warn-box" role="note">{t("anki.builtin.second")}</p>
      {/if}
      {#if openError}<p class="error" role="alert">{openError}</p>{/if}

      {#if managed}
        <p>{t("anki.managed", { account: status.account ?? "" })}</p>
      {:else if setup.loggedIn}
        <p class="account">
          <span class="key">AnkiWeb</span>
          <span class="mono">{status.account}</span>
          <button class="link" onclick={() => setup.logout()} disabled={!!setup.action}>
            {t("anki.logout")}
          </button>
        </p>
      {/if}

      {#if showLogin}
        {#if setup.live && sync?.error === "credentials"}
          <p class="note">{t("anki.relogin")}</p>
        {/if}
        <form
          class="login"
          onsubmit={(event) => {
            event.preventDefault();
            void setup.login();
          }}
        >
          <label class="field">
            <span class="label">{t("anki.email")}</span>
            <input
              class="input"
              type="email"
              autocomplete="username"
              autocapitalize="off"
              spellcheck="false"
              bind:value={setup.email}
            />
          </label>
          <div class="field">
            <label class="label" for="ankiweb-password">{t("anki.password")}</label>
            <div class="pw-row">
              <input
                id="ankiweb-password"
                class="input"
                type={showPassword ? "text" : "password"}
                autocomplete="current-password"
                bind:value={setup.password}
              />
              <button
                class="secondary"
                type="button"
                aria-pressed={showPassword}
                onclick={() => (showPassword = !showPassword)}
              >
                {showPassword ? t("model.hide") : t("model.show")}
              </button>
            </div>
          </div>
          <p class="note">{t("anki.passwordNote")}</p>
          <!-- Said where it happens: logging in starts that first sync. -->
          {#if !setup.live}<p class="note">{t("anki.builtin.first")}</p>{/if}
          <p class="note">
            {t("anki.noAccount")}
            <a href="https://ankiweb.net/account/signup" target="_blank" rel="noreferrer">
              {t("anki.signup")} ↗
            </a>
          </p>
          <div class="actions">
            <button class="primary" type="submit" disabled={!!setup.action}>
              {setup.action === "login" || setup.action === "connect"
                ? t("anki.loggingIn")
                : t("anki.login")}
            </button>
          </div>
          {#if setup.failure?.scope === "login" || setup.failure?.scope === "connect"}
            <p class="error" role="alert">{failureText(setup.failure)}</p>
          {/if}
        </form>
      {:else if builtin && status.account_managed && !setup.live}
        <p>{t("anki.managed", { account: status.account ?? "" })}</p>
        <div class="actions">
          <button class="primary" onclick={() => setup.connectBuiltin()} disabled={!!setup.action}>
            {setup.action === "connect" ? t("anki.connecting") : t("anki.connect")}
          </button>
        </div>
        {#if setup.failure?.scope === "connect"}
          <p class="error" role="alert">{failureText(setup.failure)}</p>
        {/if}
      {/if}

      {#if syncLine}
        <p class={`sync ${syncLine.tone}`} role="status" aria-live="polite">
          <span class="glyph" aria-hidden="true">{syncLine.glyph}</span>{syncLine.text}
        </p>
        {#if syncReason}<p class="sync-reason">{t("anki.sync.reason", { detail: syncReason })}</p>{/if}
      {/if}

      {#if canRetry}
        <div class="actions">
          <button class="secondary" onclick={() => setup.retrySync()} disabled={!!setup.action}>
            {setup.action === "sync" ? t("anki.syncing") : t("anki.retry")}
          </button>
        </div>
      {/if}
      {#if setup.failure?.scope === "sync"}
        <p class="error" role="alert">{failureText(setup.failure)}</p>
      {/if}

      {#if choosing}
        <div class="full" role="group" aria-labelledby="full-title">
          {#if oneWay}
            {@const kind = setup.upgraded ? "upgrade" : `only.${oneWay}`}
            <h2 id="full-title" class="full-title">{t(`anki.full.title.${kind}` as MessageKey)}</h2>
            <p>{t(`anki.full.${kind}` as MessageKey)}</p>
            {#if oneWay === "upload"}<p class="note">{t("anki.full.backup")}</p>{/if}
            <div class="actions">
              <button class="primary" onclick={() => confirmFull(oneWay)} disabled={!!setup.action}>
                {setup.action === "full" ? t("anki.syncing") : t(`anki.full.go.${oneWay}` as MessageKey)}
              </button>
            </div>
          {:else}
            <h2 id="full-title" class="full-title">{t("anki.full.title.both")}</h2>
            <p>{t("anki.full.both")}</p>
            <div class="options">
              {#each directions as d (d)}
                <label class="option" class:on={setup.direction === d}>
                  <input type="radio" name="direction" value={d} bind:group={setup.direction} />
                  <span class="option-body">
                    <strong>{t(`anki.full.keep.${d}` as MessageKey)}</strong>
                    <span class="flow mono" aria-hidden="true">
                      {#if d === "upload"}
                        <span>{t("anki.builtin")}</span> → <span class="replaced">AnkiWeb</span>
                      {:else}
                        <span>AnkiWeb</span> → <span class="replaced">{t("anki.builtin")}</span>
                      {/if}
                    </span>
                    <span class="note">{t(`anki.full.keepText.${d}` as MessageKey)}</span>
                  </span>
                </label>
              {/each}
            </div>
            <p class="note">{t("anki.full.backup")}</p>
            {#if setup.direction}
              <div class="actions">
                <button
                  class="primary danger"
                  onclick={() => confirmFull(setup.direction as Direction)}
                  disabled={!!setup.action}
                >
                  {setup.action === "full"
                    ? t("anki.syncing")
                    : t(`anki.full.replace.${setup.direction}` as MessageKey)}
                </button>
              </div>
            {/if}
          {/if}
        </div>
      {/if}
    </section>
  {:else}
    <section class="panel" aria-label={t("anki.desktop")}>
      {#if setup.desktopFound}
        <p class="sync ok" role="status">
          <span class="glyph" aria-hidden="true">✓</span>
          <span>{t("anki.desktop.detected")} <span class="mono url">{setup.desktop?.url}</span></span>
        </p>
      {:else}
        <p class="sync warn" role="status" aria-live="polite">
          <span class="glyph" aria-hidden="true">…</span>
          <span>{t("anki.desktop.missing")} <span class="mono url">{setup.desktop?.url ?? status.connect_url}</span></span>
        </p>
        <ol class="howto">
          <li>
            {t("anki.desktop.install")}
            <a href="https://apps.ankiweb.net" target="_blank" rel="noreferrer">apps.ankiweb.net ↗</a>
          </li>
          <li>{t("anki.desktop.addon")} <code class="mono">2055492159</code></li>
          <li>{t("anki.desktop.open")}</li>
        </ol>
      {/if}
      <div class="actions">
        <button
          class={setup.live && setup.noteTypes ? "secondary" : "primary"}
          onclick={() => setup.connectDesktop()}
          disabled={!!setup.action}
        >
          {setup.action === "connect" ? t("anki.connecting") : setup.live && setup.noteTypes ? t("anki.reconnect") : t("anki.connect")}
        </button>
      </div>
      {#if setup.failure?.scope === "connect"}
        <p class="error" role="alert">{failureText(setup.failure)}</p>
      {/if}
    </section>
  {/if}

  <!-- Once Anki takes writes, which is when the note types are listed. The
       setting comes before the status list below it. -->
  {#if settings && setup.live && setup.noteTypes}
    <DeckRootField {status} {builtin} onsaved={(root) => setup.deckRootSaved(root)} />
  {/if}

  {#if setup.live && (setup.noteTypes || setup.action === "types" || setup.failure?.scope === "types")}
    <section class="types" aria-labelledby="types-title" aria-busy={setup.action === "types"}>
      <h2 id="types-title" class="label">{t("anki.types.title")}</h2>
      {#if setup.noteTypes}
        {#if typesSettled}
          <details class="types-list">
            <summary>
              <span class="glyph" aria-hidden="true">✓</span>
              {t("anki.types.allSynced", { count: setup.noteTypes.length })}
            </summary>
            {@render typeList()}
          </details>
        {:else}
          {@render typeList()}
        {/if}
      {:else if setup.action === "types"}
        <p class="note">{t("anki.types.working")}</p>
      {/if}
      {#snippet typeList()}
        <ul>
          {#each groups as g (g.deck)}
            <li style:--rows={g.types.length}>
              <span class="mono deck">{g.deck}</span>
              {#each g.types as n (n.key)}
                <span class="mono name">{n.name}</span>
                <span class={`mono state ${n.state}`}>
                  {n.state === "synced" ? "✓" : "!"}
                  {t(`anki.types.${n.result ?? n.state}` as MessageKey)}
                </span>
              {/each}
            </li>
          {/each}
        </ul>
        <p class="note">{t("anki.types.safe")}</p>
      {/snippet}
      {#if setup.failure?.scope === "types"}
        <p class="error" role="alert">{failureText(setup.failure)}</p>
        <div class="actions">
          <button class="secondary" onclick={() => setup.prepare()} disabled={!!setup.action}>
            {t("anki.types.retry")}
          </button>
        </div>
      {/if}
    </section>
  {/if}
{/if}

{#if !settings}
  <StepNav {hint} {onback} {onnext} {nextLabel} nextDisabled={!setup.ready} />
{/if}

<style>
  .label {
    margin: 0 0 6px;
    font-size: 13px;
    font-weight: 400;
    color: var(--muted);
  }

  .mono {
    font-family: var(--mono);
    font-size: 13px;
  }

  .choices {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    max-width: 760px;
  }

  .choice {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 12px 14px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
    text-align: left;
    cursor: pointer;
  }

  .choice:hover:not(:disabled) {
    border-color: var(--muted);
  }

  /* A 2px frame, as in Appearance: --sel alone can match --outer. */
  .choice[aria-checked="true"] {
    border-color: var(--accent);
    box-shadow: inset 0 0 0 1px var(--accent);
    background: var(--sel);
  }

  .choice:disabled {
    cursor: not-allowed;
  }

  .choice:disabled[aria-checked="false"] {
    opacity: 0.6;
  }

  .choice-title {
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 600;
  }

  .dot {
    width: 14px;
    height: 14px;
    flex: none;
    border: 2px solid var(--muted);
    border-radius: 50%;
  }

  [aria-checked="true"] .dot {
    border-color: var(--accent);
    background: radial-gradient(var(--accent) 0 3px, transparent 3.5px);
  }

  .tag {
    margin-left: auto;
    padding: 0 6px;
    border-radius: 4px;
    font-family: var(--mono);
    font-size: 12px;
    font-weight: 400;
    color: var(--accent);
    border: 1px solid currentColor;
  }

  .tag.found {
    color: var(--ok);
  }

  .choice-text {
    color: var(--muted);
    font-size: 14px;
  }

  .panel {
    max-width: 620px;
    margin-top: 20px;
  }

  .panel > p {
    margin: 0 0 12px;
  }

  .login {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  .pw-row {
    display: flex;
    gap: 8px;
  }

  .pw-row .input {
    flex: 1;
    min-width: 0;
  }

  .actions {
    margin: 4px 0 12px;
  }

  .login .actions {
    margin: 0;
  }

  .actions button:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  .account {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 6px 12px;
  }

  .account .key {
    color: var(--muted);
    font-size: 13px;
    font-family: var(--mono);
  }

  .sync {
    display: flex;
    gap: 8px;
  }

  .sync-reason {
    margin-top: 4px;
    padding-left: calc(1em + 8px);
    color: var(--muted);
    overflow-wrap: anywhere;
  }

  .glyph {
    font-family: var(--mono);
    min-width: 1em;
  }

  .sync.ok .glyph,
  .types-list summary .glyph {
    color: var(--ok);
  }

  .sync.warn .glyph {
    color: var(--warn);
  }

  .sync.err .glyph {
    color: var(--err);
  }

  .url {
    overflow-wrap: anywhere;
  }

  .warn-box {
    margin: 0 0 12px;
    padding: 10px 14px;
    border: 1px solid var(--warn);
    border-radius: 8px;
    background: var(--outer);
  }

  .full {
    margin: 8px 0 12px;
    padding: 12px 16px;
    border: 1px solid var(--warn);
    border-radius: 8px;
    background: var(--outer);
  }

  .full p {
    margin: 0 0 10px;
  }

  .full-title {
    margin: 0 0 6px;
    font-size: 16px;
    font-weight: 600;
  }

  .options {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-bottom: 10px;
  }

  .option {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    min-height: 36px;
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 6px;
    cursor: pointer;
  }

  .option.on {
    border-color: var(--accent);
    box-shadow: inset 0 0 0 1px var(--accent);
    background: var(--sel);
  }

  .option input {
    margin-top: 5px;
    accent-color: var(--accent);
  }

  .option-body {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  /* Which way the copy goes; the side that gets replaced is struck out. */
  .flow {
    color: var(--muted);
  }

  .flow .replaced {
    color: var(--err);
    text-decoration: line-through;
  }

  .danger {
    background: var(--err);
  }

  .howto {
    margin: 0 0 12px;
    padding-left: 1.4em;
  }

  .howto li + li {
    margin-top: 6px;
  }

  .howto a {
    white-space: nowrap;
  }

  .howto code {
    padding: 1px 6px;
    border-radius: 4px;
    background: var(--sel);
  }

  .panel > .note {
    margin-bottom: 12px;
  }

  .types {
    max-width: 760px;
    margin-top: 20px;
  }

  .types ul {
    list-style: none;
    margin: 0 0 8px;
    padding: 0;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }

  /* One row per deck: its note types stack in the first column, the deck spans them. */
  .types li {
    display: grid;
    grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr) 9em;
    grid-auto-flow: dense;
    column-gap: 12px;
    row-gap: 4px;
    padding: 8px 12px;
  }

  .types li + li {
    border-top: 1px solid var(--border);
  }

  .types .deck {
    grid-column: 2;
    grid-row: 1 / span var(--rows);
    align-self: center;
  }

  .types .name {
    grid-column: 1;
  }

  .types .state {
    grid-column: 3;
  }

  .types-list summary {
    width: fit-content;
    margin: 0 0 8px;
    cursor: pointer;
  }

  .types-list summary .glyph {
    display: inline-block;
    margin: 0 4px;
  }

  .name,
  .deck {
    overflow-wrap: anywhere;
  }

  .deck {
    color: var(--muted);
  }

  .state.synced {
    color: var(--ok);
  }

  .state.update,
  .state.missing {
    color: var(--warn);
  }

  .error {
    margin: 0 0 12px;
    color: var(--err);
  }

  @container app (max-width: 600px) {
    .choices {
      grid-template-columns: minmax(0, 1fr);
    }

    /* The deck heads its note types. */
    .types li {
      grid-template-columns: minmax(0, 1fr) auto;
    }

    .types .deck {
      grid-column: 1 / -1;
      grid-row: auto;
    }

    .types .state {
      grid-column: 2;
    }
  }
</style>
