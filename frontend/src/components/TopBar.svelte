<script lang="ts">
  import { api } from "../lib/api";
  import { t, type MessageKey } from "../lib/i18n.svelte";
  import { link, router } from "../lib/router.svelte";
  import { palettes, theme, type Mode } from "../lib/theme.svelte";
  import { update } from "../lib/update.svelte";
  import AnkiBadge from "./AnkiBadge.svelte";
  import LanguageMenu from "./LanguageMenu.svelte";

  const workspaces: { n: number; path: string; key: MessageKey }[] = [
    { n: 1, path: "/", key: "nav.generate" },
    { n: 2, path: "/notetypes", key: "nav.notetypes" },
    { n: 3, path: "/settings", key: "nav.settings" },
  ];
  const modes: Mode[] = ["system", "light", "dark"];

  /** Whether this page reaches the AnkiNote server; checked on load and whenever the page comes back into view. */
  let online = $state(true);
  function check() {
    api.health().then(
      () => (online = true),
      () => (online = false),
    );
  }
  check();

  const paletteName = $derived(palettes.find((p) => p.id === theme.palette)?.name ?? "");
  const modeTitle = $derived(t("bar.modeTitle", { mode: t(`bar.mode.${theme.mode}`) }));

  /** A workspace's own page or one under it (/settings/anki). */
  function here(path: string): boolean {
    return router.path === path || (path !== "/" && router.path.startsWith(`${path}/`));
  }

  function onKey(event: KeyboardEvent) {
    const target = event.target as HTMLElement;
    if (event.ctrlKey || event.metaKey || event.altKey) return;
    if (target.closest("input, textarea, select, [contenteditable]")) return;
    const ws = workspaces.find((w) => String(w.n) === event.key);
    if (ws && !here(ws.path)) router.go(ws.path);
  }
</script>

<svelte:window onkeydown={onKey} onfocus={check} />

<header class="bar">
  <span class="logo">
    <!-- The mark (scripts/brand.py): the card's front and back as two tiles. -->
    <svg viewBox="0 0 32 32" width="22" height="22" aria-hidden="true">
      <rect x="3.25" y="5.25" width="10.5" height="21.5" rx="2.75" fill="none" stroke="var(--fg)" stroke-width="2.5" />
      <rect x="6" y="10" width="5" height="2.5" rx="1.25" fill="var(--fg)" />
      <rect x="18" y="4" width="12" height="24" rx="3.5" fill="var(--accent)" />
    </svg>
    <span class="brand">AnkiNote</span>
  </span>
  <nav class="ws">
    {#each workspaces as ws (ws.path)}
      <a
        href={ws.path}
        onclick={link}
        class:on={here(ws.path)}
        class:gearless={ws.path === "/settings"}
        aria-current={here(ws.path) ? "page" : undefined}
      >
        <span class="n">{ws.n}</span><span class="label">{t(ws.key)}</span>
      </a>
    {/each}
  </nav>
  <div class="right">
    {#if update.marked && update.status?.latest}
      {@const label = t(update.status.major ? "bar.updateMajor" : "bar.update", {
        version: update.status.latest,
      })}
      <a class="chip update" href="/settings/about" onclick={link} title={label} aria-label={label}>
        <span aria-hidden="true">↑</span> {update.status.latest}
      </a>
    {/if}
    <!-- Said only when it fails: the page comes from that server, so "connected" told nothing. -->
    {#if !online}
      <span class="status" role="alert" title={t("bar.offlineTitle")}>
        <span aria-hidden="true">●</span>
        {t("bar.offline")}
      </span>
    {:else}
      <AnkiBadge />
    {/if}
    <!-- The switches wrap as one, never one by one. -->
    <span class="switches">
      <!-- Three of the palette's own colours say it's a colour scheme before the name does. -->
      <!-- On a phone the dots alone, an icon like its neighbours (the name is in its label). -->
      <button
        class="chip palette"
        onclick={() => theme.cyclePalette()}
        title={t("bar.palette", { name: paletteName })}
        aria-label={t("bar.palette", { name: paletteName })}
      >
        <span class="dots" aria-hidden="true">
          {#each ["accent", "accent2", "ok"] as role (role)}<span style="background: var(--{role})"></span>{/each}
        </span>
        <span class="palette-name" aria-hidden="true">{paletteName}</span>
      </button>
      <!-- Light or dark as the usual sun / moon / half-moon, the name in its tooltip. -->
      <button
        class="chip mode"
        title={modeTitle}
        aria-label={modeTitle}
        onclick={() => (theme.mode = modes[(modes.indexOf(theme.mode) + 1) % modes.length]!)}
      >
        <svg viewBox="0 0 16 16" width="18" height="18" aria-hidden="true">
          {#if theme.mode === "light"}
            <circle cx="8" cy="8" r="3" fill="currentColor" />
            <g stroke="currentColor" stroke-width="1.5" stroke-linecap="round">
              <path d="M8 1.5v1.5M8 13v1.5M1.5 8H3M13 8h1.5M3.4 3.4l1 1M11.6 11.6l1 1M3.4 12.6l1-1M11.6 4.4l1-1" />
            </g>
          {:else if theme.mode === "dark"}
            <path d="M13.5 10A6 6 0 0 1 6 2.5a6 6 0 1 0 7.5 7.5Z" fill="currentColor" />
          {:else}
            <circle cx="8" cy="8" r="5.75" fill="none" stroke="currentColor" stroke-width="1.5" />
            <path d="M8 2.25a5.75 5.75 0 0 1 0 11.5Z" fill="currentColor" />
          {/if}
        </svg>
      </button>
      <LanguageMenu />
    </span>
    <!-- A phone's Settings: the gear, at the end like the switches, its label in the tooltip. -->
    <a
      class="chip gear"
      href="/settings"
      onclick={link}
      class:on={here("/settings")}
      aria-current={here("/settings") ? "page" : undefined}
      title={t("nav.settings")}
      aria-label={t("nav.settings")}
    >
      <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
        <g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="3" />
          <path
            d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"
          />
        </g>
      </svg>
    </a>
  </div>
</header>

<style>
  .bar {
    display: flex;
    align-items: center;
    gap: 8px 16px;
    padding: 10px 14px;
    min-width: 0;
    font-family: var(--mono);
    font-size: 14px;
    color: var(--muted);
  }

  .logo {
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }

  .logo svg {
    flex: none;
  }

  .brand {
    font-size: 15px;
    font-weight: 500;
    color: var(--fg);
  }

  .ws {
    display: flex;
    gap: 6px;
  }

  .ws a {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    min-height: 36px;
    padding: 6px 12px;
    border-radius: 6px;
    font-size: 15px;
    color: var(--muted);
    text-decoration: none;
    white-space: nowrap;
  }

  .ws a:hover {
    color: var(--fg);
  }

  .ws a.on {
    background: var(--accent);
    color: var(--on-accent);
  }

  .right {
    display: flex;
    align-items: center;
    gap: 6px 12px;
    margin-left: auto;
    min-width: 0;
  }

  .switches {
    display: flex;
    align-items: center;
    gap: inherit;
  }

  .status {
    color: var(--err);
    white-space: nowrap;
  }

  .chip {
    min-height: 36px;
    padding: 4px 12px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: none;
    font-family: var(--mono);
    font-size: 14px;
    white-space: nowrap;
    cursor: pointer;
  }

  .chip:hover {
    border-color: var(--accent);
  }

  .palette {
    display: inline-flex;
    align-items: center;
    gap: 8px;
  }

  .dots {
    display: inline-flex;
  }

  .dots span {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    box-shadow: 0 0 0 1.5px var(--outer);
  }

  .dots span + span {
    margin-left: -3px;
  }

  .mode {
    display: inline-grid;
    place-items: center;
    min-width: 36px;
    padding: 4px;
  }

  .gear {
    display: none;
    place-items: center;
    min-width: 36px;
    padding: 4px;
    color: var(--muted);
  }

  .gear:hover {
    color: var(--fg);
  }

  .gear.on {
    border-color: var(--accent);
    background: var(--accent);
    color: var(--on-accent);
  }

  /* A new release: the one chip that is a link, in the accent colour. */
  .update {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    border-color: var(--accent);
    color: var(--accent);
    text-decoration: none;
  }

  @container app (max-width: 1000px) {
    .brand {
      display: none;
    }
  }

  /* Phone: one row. Settings is the gear at the end; palette and mode are
     set once, so they live in Settings → Appearance only. Language stays:
     someone who can't read the interface finds the globe. The mark goes too:
     with it "Generate / Note types" wrapped on a 375px phone. */
  @container app (max-width: 600px) {
    .bar {
      flex-wrap: wrap;
      padding: 8px 10px;
      gap: 8px;
    }

    .ws {
      gap: 2px;
    }

    .ws a {
      padding: 6px 10px;
    }

    .logo,
    .ws .n,
    .ws a.gearless,
    .palette,
    .mode {
      display: none;
    }

    .gear {
      display: inline-grid;
    }

    /* The Anki line is an icon here (AnkiBadge), so it shares the row. */
    .right {
      flex-wrap: wrap;
      justify-content: flex-end;
      gap: 6px;
    }

    /* The server alert takes a line of its own, the switches stay together below it. */
    .status {
      flex-basis: 100%;
      text-align: right;
    }
  }
</style>
