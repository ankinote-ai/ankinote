<!--
  The top bar's line about Anki (lib/ankiBadge.ts), a link to Settings → Anki.
  Rechecked every half minute while the page is in view, every few seconds
  during a sync, and when the window regains focus; "Connect Anki" also
  passes on each status it gets, so a login or sync shows here at once.
-->
<script lang="ts">
  import { api, type AnkiStatus, type DesktopProbe } from "../lib/api";
  import { ago, ankiBadge } from "../lib/ankiBadge";
  import { onAnkiStatus } from "../lib/ankiStatusFeed";
  import { i18n, t } from "../lib/i18n.svelte";
  import { link } from "../lib/router.svelte";

  const QUIET_MS = 30_000;
  const SYNCING_MS = 3_000;

  let status = $state<AnkiStatus | null>(null);
  let desktop = $state<DesktopProbe | null>(null);
  let now = $state(Date.now());

  const badge = $derived(ankiBadge(status, desktop));
  const text = $derived.by(() => {
    if (!badge) return "";
    if (badge.key !== "bar.anki.synced" || badge.since === undefined) return t(badge.key);
    const when = ago(badge.since, now, i18n.locale);
    return when ? t("bar.anki.synced", { when }) : t("bar.anki.justNow");
  });
  /** The narrow bar's icon: where cards go (AnkiWeb's cloud, or Anki Desktop) and how that stands. */
  const icon = $derived.by(() => {
    if (!badge) return null;
    const place = badge.key.startsWith("bar.anki.desktop") ? "desktop" : "cloud";
    if (badge.tone !== "quiet") return { place, mark: "alert" };
    if (badge.key === "bar.anki.syncing") return { place, mark: "busy" };
    return { place, mark: badge.key === "bar.anki.synced" ? "done" : "none" };
  });
  const title = $derived(
    status?.backend === "collection" && status.account
      ? t("bar.anki.account", { account: status.account })
      : t("bar.anki.settings"),
  );

  let timer: ReturnType<typeof setTimeout> | undefined;
  let checking = false;

  async function check() {
    if (checking) return;
    checking = true;
    clearTimeout(timer);
    try {
      status = await api.anki();
      desktop = status.backend === "connect" && status.chosen ? await api.ankiDesktop() : null;
    } catch {
      // The server's own alert covers an unreachable server; keep the last line.
    } finally {
      checking = false;
      now = Date.now();
      const busy = badge?.key === "bar.anki.syncing";
      if (!document.hidden) timer = setTimeout(check, busy ? SYNCING_MS : QUIET_MS);
    }
  }

  $effect(() => {
    void check();
    return () => clearTimeout(timer);
  });

  $effect(() =>
    onAnkiStatus((next) => {
      status = next;
      now = Date.now();
      clearTimeout(timer);
      const busy = badge?.key === "bar.anki.syncing";
      if (!document.hidden) timer = setTimeout(check, busy ? SYNCING_MS : QUIET_MS);
    }),
  );
</script>

<svelte:window onfocus={check} />
<svelte:document onvisibilitychange={() => !document.hidden && check()} />

{#if badge && icon}
  <a
    class="anki {badge.tone}"
    href="/settings/anki"
    onclick={link}
    title={`${text}\n${title}`}
    aria-label={text}
    role={badge.tone === "quiet" ? undefined : "status"}
  >
    <span class="line">
      {#if badge.tone !== "quiet"}<span aria-hidden="true">●</span>{/if}
      {text}
    </span>
    <!-- On a narrower bar the line is this icon; the text stays in the tooltip and on Settings → Anki. -->
    <svg class="icon" viewBox="0 0 24 20" width="24" height="20" aria-hidden="true">
      <g fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">
        {#if icon.place === "cloud"}
          <path d="M6.5 16.5h11a4 4 0 0 0 .6-7.95 6 6 0 0 0-11.5 1.1A3.45 3.45 0 0 0 6.5 16.5Z" />
        {:else}
          <rect x="3" y="3" width="18" height="12" rx="2" />
          <path d="M9 18.5h6" />
        {/if}
        {#if icon.mark === "done"}
          <path d="M9.25 11.5l2 2 3.75-4" />
        {:else if icon.mark === "alert"}
          <path d="M12 7.5v3.5" />
        {/if}
      </g>
      {#if icon.mark === "alert"}
        <circle cx="12" cy="13.6" r="1" fill="currentColor" />
      {:else if icon.mark === "busy"}
        {#each [8.5, 12, 15.5] as cx, i (cx)}
          <circle class="dot" style="animation-delay: {i * 0.2}s" {cx} cy="12" r="1.1" fill="currentColor" />
        {/each}
      {/if}
    </svg>
  </a>
{/if}

<style>
  .anki {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-height: 36px;
    color: var(--muted);
    text-decoration: none;
    white-space: nowrap;
  }

  .anki:hover {
    color: var(--fg);
    text-decoration: underline;
    text-underline-offset: 4px;
  }

  .warn {
    color: var(--warn);
  }

  .err {
    color: var(--err);
  }

  .line {
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }

  .icon {
    display: none;
  }

  /* With the brand name (TopBar): below it the line no longer fits beside the switches (iPad mini upright, 744px). */
  @container app (max-width: 1000px) {
    .line {
      display: none;
    }

    .icon {
      display: block;
    }

    .anki {
      justify-content: center;
      min-width: 36px;
    }
  }

  .dot {
    animation: blink 1.2s ease-in-out infinite;
  }

  @keyframes blink {
    50% {
      opacity: 0.25;
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .dot {
      animation: none;
    }
  }
</style>
