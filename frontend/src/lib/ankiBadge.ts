/**
 * The top bar's line about Anki: where saved cards go and whether that works.
 *
 * Built-in Anki always says when it last synced with AnkiWeb, since that is
 * where the cards end up; Anki Desktop says something only when Anki isn't
 * answering, since saving cards then fails.
 */
import type { AnkiStatus, DesktopProbe } from "./api";
import type { MessageKey } from "./i18n.svelte";

export type Tone = "quiet" | "warn" | "err";
export type Badge = { tone: Tone; key: MessageKey; since?: number };

/** The line for `status` (and the AnkiConnect probe), or null for none. */
export function ankiBadge(status: AnkiStatus | null, desktop: DesktopProbe | null): Badge | null {
  // Not set up yet: the setup step says what to do.
  if (!status?.chosen) return null;
  if (status.backend === "connect") {
    if (!desktop || desktop.version !== null) return null;
    return desktop.error === "unreachable"
      ? { tone: "warn", key: "bar.anki.desktopOff" }
      : { tone: "err", key: "bar.anki.desktopError" };
  }
  if (!status.open) return { tone: "err", key: "bar.anki.closed" };
  const sync = status.sync;
  if (!sync) return null;
  if (status.busy || sync.state === "syncing" || sync.state === "initializing") {
    return { tone: "quiet", key: "bar.anki.syncing" };
  }
  switch (sync.state) {
    case "not_logged_in":
      return { tone: "warn", key: "bar.anki.loggedOut" };
    case "needs_full_sync_choice":
      return { tone: "warn", key: "bar.anki.fullChoice" };
    case "error":
      if (sync.error === "credentials") return { tone: "err", key: "bar.anki.expired" };
      if (sync.error === "network") return { tone: "warn", key: "bar.anki.unreachable" };
      return { tone: "err", key: "bar.anki.failed" };
  }
  // Idle, or changes waiting for the next sync.
  if (!sync.last_success) return { tone: "quiet", key: "bar.anki.never" };
  return { tone: "quiet", key: "bar.anki.synced", since: Date.parse(sync.last_success) };
}

/** How long ago `since` was, in the largest whole unit; null under a minute. */
export function ago(since: number, now: number, locale: string): string | null {
  const minutes = Math.floor((now - since) / 60_000);
  if (minutes < 1) return null;
  const format = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });
  if (minutes < 60) return format.format(-minutes, "minute");
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return format.format(-hours, "hour");
  return format.format(-Math.floor(hours / 24), "day");
}
