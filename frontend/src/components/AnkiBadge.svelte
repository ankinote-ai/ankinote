<!--
  The top bar's line about Anki (lib/ankiBadge.ts), a link to Settings → Anki.
  Rechecked every half minute while the page is in view, every few seconds
  during a sync, and when the window regains focus.
-->
<script lang="ts">
  import { api, type AnkiStatus, type DesktopProbe } from "../lib/api";
  import { ago, ankiBadge } from "../lib/ankiBadge";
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
</script>

<svelte:window onfocus={check} />
<svelte:document onvisibilitychange={() => !document.hidden && check()} />

{#if badge}
  <a class="anki {badge.tone}" href="/settings/anki" onclick={link} {title} role={badge.tone === "quiet" ? undefined : "status"}>
    {#if badge.tone !== "quiet"}<span aria-hidden="true">●</span>{/if}
    {text}
  </a>
{/if}

<style>
  .anki {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-height: 32px;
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
</style>
