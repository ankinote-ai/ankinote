<script lang="ts">
  import CardPreview from "../components/CardPreview.svelte";
  import CardThemePicker from "../components/CardThemePicker.svelte";
  import Pane from "../components/Pane.svelte";
  import type { NoteTypeInfo, NoteTypeItem } from "../lib/api";
  import { t } from "../lib/i18n.svelte";
  import { setupErrorText } from "../lib/messages";
  import { noteTypes } from "../lib/noteTypes.svelte";
  import { needsSetUp, openingType } from "../lib/noteTypeStatus";
  import { link, router } from "../lib/router.svelte";
  import { sectionFor } from "../lib/settings";
  import { cardTheme } from "../lib/cardTheme.svelte";
  import { palettes } from "../lib/theme.svelte";

  // Anki's state is read again on every visit: it may have changed in Anki.
  void noteTypes.load();
  // Each visit starts from the saved card theme; untried picks are dropped.
  void cardTheme.load();

  /** The list entry above the note types that opens the card theme. */
  const THEME = "theme";

  let list = $state<HTMLUListElement>();

  const types = $derived(noteTypes.types ?? []);
  const wanted = $derived(router.path.replace(/^\/notetypes\/?/, "").split("/")[0] ?? "");
  const showTheme = $derived(wanted === THEME);
  /** With no type in the address, the one to open, picked once Anki first answers
      (later picks would jump away from a type the moment it's set up). */
  let opening = $state<string>();
  $effect(() => {
    if (opening === undefined && noteTypes.status && types.length) {
      opening = openingType(
        types.map((type) => type.key),
        noteTypes.status,
      );
    }
  });
  const info = $derived(
    showTheme
      ? undefined
      : (types.find((n) => n.key === wanted) ?? types.find((n) => n.key === opening) ?? types[0]),
  );

  // On a phone the types are a scrolling strip: keep the open one in sight.
  $effect(() => {
    if (info) list?.querySelector(`[data-key="${info.key}"]`)?.scrollIntoView({ block: "nearest", inline: "nearest" });
  });
  const themeLabel = $derived.by(() => {
    const saved = cardTheme.saved;
    if (!saved) return "";
    const name = (id: string) => palettes.find((p) => p.id === id)?.name ?? id;
    return saved.light === saved.dark
      ? name(saved.light)
      : t("cardtheme.both", { light: name(saved.light), dark: name(saved.dark) });
  });
  const status = $derived(info && noteTypes.status ? noteTypes.status[info.key] : undefined);
  const sample = $derived(info ? noteTypes.samples[info.key] : undefined);
  const result = $derived(info ? noteTypes.results[info.key] : undefined);
  const busy = $derived(!!noteTypes.busy || noteTypes.checking);

  /** The last sample that loaded, shown while the next one is on its way. */
  let shownSample = $state<Exclude<typeof sample, "failed" | undefined>>();

  $effect(() => {
    if (info) void noteTypes.sample(info.key);
  });

  $effect(() => {
    if (sample && sample !== "failed") shownSample = sample;
  });

  function name(type: NoteTypeInfo): string {
    return type.stem_type ? t(`stem.type.${type.stem_type}`) : t(`generate.kind.${type.kind}`);
  }

  function fullName(type: NoteTypeInfo): string {
    return type.stem_type ? `${t("generate.kind.stem")} · ${name(type)}` : name(type);
  }

  /** The list's status mark: ✓ up to date, ! needs an update, + not created. */
  function mark(item: NoteTypeItem | undefined): { glyph: string; tone: string; text: string } {
    if (!item) {
      return noteTypes.checking
        ? { glyph: "…", tone: "muted", text: "" }
        : { glyph: "·", tone: "muted", text: "" };
    }
    const done = noteTypes.results[item.key];
    if (item.state === "missing") return { glyph: "+", tone: "new", text: t("anki.types.missing") };
    if (needsSetUp(item)) return { glyph: "!", tone: "warn", text: t("anki.types.update") };
    const text = done && done !== "unchanged" ? t(`anki.types.${done}`) : t("anki.types.synced");
    return { glyph: "✓", tone: "ok", text };
  }

  /** What setting the selected type up would change, in words. */
  const changes = $derived.by((): string[] => {
    if (!status || status.state === "missing") return [];
    const out: string[] = [];
    if (status.missing_fields.length) {
      out.push(t("notetypes.change.fields", { names: status.missing_fields.join(", ") }));
    }
    if (status.missing_templates.length) {
      const names = status.missing_templates.join(", ");
      out.push(t("notetypes.change.templates", { names }));
    }
    // Anki can't merge these; its next sync replaces AnkiWeb's copy.
    if (status.missing_fields.length || status.missing_templates.length) {
      out.push(t("notetypes.change.replace"));
    }
    if (status.renamed_templates.length) {
      const names = status.renamed_templates.join(", ");
      out.push(t("notetypes.change.renamed", { names }));
    }
    if (status.css_differs) out.push(t("notetypes.change.css"));
    if (!status.deck_exists) out.push(t("notetypes.change.deck", { deck: status.deck }));
    return out;
  });

  function select(key: string) {
    router.go(`/notetypes/${key}`);
  }

  function onKey(event: KeyboardEvent) {
    if (event.ctrlKey || event.metaKey || event.altKey || !types.length) return;
    const target = event.target as HTMLElement;
    if (target.closest("input, textarea, select, [contenteditable]")) return;
    if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
    event.preventDefault();
    const keys = [THEME, ...types.map((type) => type.key)];
    const i = keys.indexOf(info?.key ?? THEME) + (event.key === "ArrowDown" ? 1 : -1);
    const next = keys[Math.max(0, Math.min(keys.length - 1, i))]!;
    select(next);
    list?.querySelector<HTMLElement>(`[data-key="${next}"]`)?.focus();
  }
</script>

<svelte:window onkeydown={onKey} />

{#snippet goFix(code: string)}
  {@const section = sectionFor(code)}
  {#if section}
    <a class="go" href="/settings/{section}" onclick={link}>
      {t("settings.open", { section: t(`settings.section.${section}`) })}
    </a>
  {/if}
{/snippet}

<div class="page">
  <Pane title={t("nav.notetypes")} area="list" fill>
    {#if noteTypes.loadError}
      <p class="error" role="alert">{t("notetypes.err.load")}</p>
    {:else}
      <ul class="types" bind:this={list} aria-label={t("nav.notetypes")}>
        <li>
          <a
            href="/notetypes/{THEME}"
            onclick={link}
            data-key={THEME}
            class="type theme"
            class:on={showTheme}
            aria-current={showTheme ? "page" : undefined}
          >
            <span class="glyph new" aria-hidden="true">◐</span>
            <span class="tname">{t("cardtheme.title")}</span>
            <span class="tstate muted">{themeLabel}</span>
          </a>
        </li>
        <li class="divider" aria-hidden="true"></li>
        {#each types as type, i (type.key)}
          {@const m = mark(noteTypes.status?.[type.key])}
          {#if type.stem_type && !types[i - 1]?.stem_type}
            <li class="group" aria-hidden="true">{t("generate.kind.stem")}</li>
          {/if}
          <li>
            <a
              href="/notetypes/{type.key}"
              onclick={link}
              data-key={type.key}
              class="type"
              class:on={type === info}
              class:sub={!!type.stem_type}
              aria-current={type === info ? "page" : undefined}
            >
              <span class="glyph {m.tone}" aria-hidden="true">{m.glyph}</span>
              <span class="tname">{name(type)}</span>
              <span class="tstate {m.tone}">{m.text}</span>
            </a>
          </li>
        {/each}
      </ul>

      <div class="foot" aria-live="polite">
        {#if noteTypes.statusError}
          <p class="error" role="alert">
            {setupErrorText(noteTypes.statusError)}
            {@render goFix(noteTypes.statusError.code)}
          </p>
        {:else if noteTypes.status}
          <p class="note">
            {noteTypes.pending.length
              ? t("notetypes.summary.todo", { n: noteTypes.pending.length })
              : t("notetypes.summary.ok")}
          </p>
        {:else if noteTypes.checking}
          <p class="note">{t("notetypes.checking")}</p>
        {/if}
        {#if noteTypes.setupError?.key === "all"}
          <p class="error" role="alert">
            {setupErrorText(noteTypes.setupError)}
            {@render goFix(noteTypes.setupError.code)}
          </p>
        {/if}
        <div class="actions">
          {#if noteTypes.pending.length > 1}
            <button class="primary" onclick={() => noteTypes.setUpAll()} disabled={busy}>
              {noteTypes.busy === "all"
                ? t("notetypes.working")
                : t("notetypes.updateAll", { n: noteTypes.pending.length })}
            </button>
          {/if}
          <button class="secondary" onclick={() => noteTypes.check()} disabled={busy}>
            {noteTypes.checking ? t("notetypes.checking") : t("notetypes.recheck")}
          </button>
        </div>
      </div>
    {/if}
  </Pane>

  <Pane title={showTheme ? t("cardtheme.title") : info ? fullName(info) : t("nav.notetypes")} area="detail" fill>
    <div class="body">
      {#if showTheme}
        <CardThemePicker />
      {:else if info}
        <dl class="ident">
          <div>
            <dt>{t("notetypes.ankiName")}</dt>
            <dd class="mono">{info.name}</dd>
          </div>
          <div>
            <dt>{t("notetypes.deck")}</dt>
            <dd class="mono">{info.deck}</dd>
          </div>
        </dl>

        <section class="state" aria-busy={noteTypes.busy === info.key || noteTypes.checking}>
          {#if status}
            {@const m = mark(status)}
            <p class="state-line {m.tone}">
              <span class="glyph" aria-hidden="true">{m.glyph}</span>
              {t(`notetypes.state.${status.state === "synced" && !status.deck_exists ? "deck" : status.state}`)}
            </p>
            {#if changes.length}
              <ul class="changes">
                {#each changes as change (change)}
                  <li>{change}</li>
                {/each}
              </ul>
            {/if}
            {#if needsSetUp(status)}
              <div class="row">
                <button class="primary" onclick={() => noteTypes.setUp(info.key)} disabled={busy}>
                  {noteTypes.busy === info.key
                    ? t("notetypes.working")
                    : t(status.state === "missing" ? "notetypes.create" : "notetypes.update")}
                </button>
                <span class="note">
                  {status.state === "missing"
                    ? t("notetypes.createNote", { deck: info.deck })
                    : t("notetypes.safe")}
                </span>
              </div>
            {:else if result && result !== "unchanged"}
              <p class="note">{t(`notetypes.result.${result}`)}</p>
            {/if}
          {:else if noteTypes.checking}
            <p class="note">{t("notetypes.checking")}</p>
          {:else if noteTypes.statusError}
            <p class="note">{t("notetypes.unknown")}</p>
          {/if}
          {#if noteTypes.setupError && noteTypes.setupError.key === info.key}
            <p class="error" role="alert">
              {setupErrorText(noteTypes.setupError)}
              {@render goFix(noteTypes.setupError.code)}
            </p>
          {/if}
        </section>

        <section class="sample" aria-labelledby="sample-title">
          <h3 id="sample-title" class="label">{t("notetypes.sample")}</h3>
          {#if sample === "failed"}
            <p class="error" role="alert">{t("notetypes.err.sample")}</p>
          {:else if shownSample}
            <!-- Not keyed: the frame stays from type to type (MathJax, once
                 started, too), showing the last sample until the next comes. -->
            <CardPreview note={shownSample} />
            <p class="note">{t("notetypes.sampleNote")}</p>
          {:else}
            <p class="note">{t("notetypes.sampleLoading")}</p>
          {/if}
        </section>

        <!-- Anki's internals: folded away unless an update would add a field.
             The card templates are the preview's tabs. -->
        {#key info.key}
          <details class="fields" open={!!status?.missing_fields.length}>
            <summary>{t("notetypes.fields", { n: info.fields.length })}</summary>
            <ul class="chips mono">
              {#each info.fields as field (field)}
                {@const added = status?.missing_fields.includes(field)}
                <li class:added title={added ? t("notetypes.addedField") : undefined}>{field}</li>
              {/each}
            </ul>
            <p class="note">{t("notetypes.ankiEdit")}</p>
          </details>
        {/key}
      {:else if !noteTypes.loadError}
        <p class="note">{t("notetypes.loading")}</p>
      {/if}
    </div>
  </Pane>
</div>

<style>
  .page {
    display: grid;
    gap: var(--gap);
    height: 100%;
    padding: 2px 10px 10px;
    grid-template-columns: 280px minmax(0, 1fr);
    grid-template-rows: minmax(0, 1fr);
    grid-template-areas: "list detail";
  }

  .mono {
    font-family: var(--mono);
    font-size: 13px;
  }

  .label {
    margin: 0 0 8px;
    font-size: 13px;
    font-weight: 400;
    color: var(--muted);
  }

  .note {
    margin: 0;
    font-size: 14px;
    color: var(--muted);
  }

  .error {
    margin: 0;
    font-size: 14px;
    color: var(--err);
  }

  .go {
    margin-left: 4px;
    white-space: nowrap;
  }

  .primary:disabled,
  .secondary:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  /* List */
  .types {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    margin: 0 -8px;
    padding: 0 8px;
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  /* "Card theme" stays whole; the palette names give way. */
  @container app (min-width: 1001px) {
    .type.theme {
      grid-template-columns: 18px auto minmax(0, 1fr);
    }

    .type.theme .tstate {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      text-align: right;
    }
  }

  .divider {
    margin: 6px 8px;
    border-top: 1px solid var(--border);
  }

  .group {
    margin: 10px 8px 2px;
    font-family: var(--mono);
    font-size: 12px;
    color: var(--muted);
  }

  .type {
    display: grid;
    grid-template-columns: 18px minmax(0, 1fr) auto;
    align-items: center;
    gap: 8px;
    min-height: 40px;
    padding: 6px 8px;
    border-radius: 6px;
    color: inherit;
    text-decoration: none;
  }

  .type.sub .tname {
    padding-left: 10px;
  }

  .type:hover {
    background: var(--outer);
  }

  .type.on {
    background: var(--sel);
  }

  .glyph {
    display: grid;
    place-items: center;
    font-family: var(--mono);
    font-size: 12px;
  }

  .tname {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .tstate {
    font-family: var(--mono);
    font-size: 12px;
  }

  .muted {
    color: var(--muted);
  }

  .ok {
    color: var(--ok);
  }

  .warn {
    color: var(--warn);
  }

  .new {
    color: var(--accent);
  }

  .tstate.ok {
    color: var(--muted);
  }

  .foot {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--border);
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  /* Detail: the pane title overlaps the border, so scroll inside it. */
  .body {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    margin: -4px -8px 0;
    padding: 4px 8px 0;
  }

  /* What the type is called in Anki and where its notes go, each labelled:
   * two bare mono strings read as one. */
  .ident {
    display: grid;
    grid-template-columns: max-content minmax(0, 1fr);
    gap: 2px 14px;
    margin: 0 0 16px;
  }

  .ident div {
    display: contents;
  }

  .ident dt {
    font-size: 13px;
    color: var(--muted);
    align-self: center;
  }

  .ident dd {
    margin: 0;
    overflow-wrap: anywhere;
  }

  .state {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin-bottom: 20px;
  }

  .state:empty {
    display: none;
  }

  .state-line {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 0;
    font-weight: 600;
  }

  .state-line.ok {
    color: var(--fg);
  }

  .state-line.ok .glyph {
    color: var(--ok);
  }

  .changes {
    margin: 0;
    padding-left: 20px;
    font-size: 14px;
  }

  .row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 14px;
  }

  .sample {
    display: flex;
    flex-direction: column;
    gap: 8px;
    min-width: 0;
    max-width: 560px;
  }

  .sample .label {
    margin: 0;
  }

  .fields {
    max-width: 560px;
    margin: 20px 0 8px;
    padding-top: 12px;
    border-top: 1px solid var(--border);
  }

  .fields summary {
    width: fit-content;
    font-size: 14px;
    color: var(--muted);
    cursor: pointer;
  }

  .fields summary:hover {
    color: var(--fg);
  }

  .fields[open] summary {
    margin-bottom: 10px;
  }

  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin: 0 0 12px;
    padding: 0;
    list-style: none;
  }

  .chips li {
    padding: 2px 8px;
    border: 1px solid var(--border);
    border-radius: 6px;
    font-size: 13px;
    overflow-wrap: anywhere;
  }

  .chips li.added {
    border-color: var(--warn);
    color: var(--warn);
  }

  @container app (max-width: 1000px) {
    .page {
      grid-template-columns: 220px minmax(0, 1fr);
    }

    .tstate {
      display: none;
    }
  }

  /* Phone: the types become a scrolling strip above the selected one. */
  @container app (max-width: 600px) {
    .page {
      padding: 0 8px 8px;
      gap: 8px;
      grid-template-columns: minmax(0, 1fr);
      grid-template-rows: auto minmax(0, 1fr);
      grid-template-areas:
        "list"
        "detail";
    }

    .types {
      flex-direction: row;
      overflow-x: auto;
      gap: 4px;
      margin: 0;
      padding: 0 0 2px;
    }

    .group,
    .divider {
      display: none;
    }

    .types li {
      flex: none;
    }

    .type {
      grid-template-columns: auto auto;
      min-height: 36px;
      padding: 6px 10px;
      border: 1px solid var(--border);
      white-space: nowrap;
    }

    .type.on {
      border-color: var(--accent);
    }

    .type.sub .tname {
      padding-left: 0;
    }

    .foot {
      flex-direction: row;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
      margin-top: 8px;
      padding-top: 8px;
    }

    .foot .note {
      flex: 1 1 auto;
    }

    .actions .secondary,
    .actions .primary {
      min-height: 36px;
      padding-block: 4px;
    }
  }
</style>
