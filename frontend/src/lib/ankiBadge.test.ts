import { describe, expect, it } from "vitest";

import type { AnkiStatus, DesktopProbe, SyncView } from "./api";
import { ago, ankiBadge } from "./ankiBadge";

function sync(over: Partial<SyncView> = {}): SyncView {
  return {
    state: "idle",
    initialized: true,
    full_sync_required: false,
    directions: [],
    error: null,
    last_success: "2026-12-01T10:00:00Z",
    result: null,
    ...over,
  };
}

function status(over: Partial<AnkiStatus> = {}): AnkiStatus {
  return {
    backend: "collection",
    choice: "collection",
    chosen: true,
    builtin_available: true,
    connect_url: "http://127.0.0.1:8765",
    collection_path: "/data/collection.anki2",
    deck_root: "AnkiNote",
    open: true,
    open_error: null,
    account: "me@example.com",
    account_managed: false,
    sync: sync(),
    busy: false,
    writable: true,
    local_cards: null,
    ...over,
  };
}

const answered: DesktopProbe = { url: "http://127.0.0.1:8765", version: 6, error: null };
const silent: DesktopProbe = { url: "http://127.0.0.1:8765", version: null, error: "unreachable" };

describe("ankiBadge", () => {
  it("says nothing before Anki is set up", () => {
    expect(ankiBadge(null, null)).toBeNull();
    expect(ankiBadge(status({ chosen: false }), null)).toBeNull();
  });

  it("always says when built-in Anki last synced", () => {
    expect(ankiBadge(status(), null)).toEqual({
      tone: "quiet",
      key: "bar.anki.synced",
      since: Date.parse("2026-12-01T10:00:00Z"),
    });
    expect(ankiBadge(status({ sync: sync({ state: "pending" }) }), null)?.key).toBe("bar.anki.synced");
    expect(ankiBadge(status({ sync: sync({ last_success: null }) }), null)?.key).toBe("bar.anki.never");
    expect(ankiBadge(status({ busy: true }), null)?.key).toBe("bar.anki.syncing");
  });

  it("flags what needs the learner", () => {
    const at = (over: Partial<SyncView>) => ankiBadge(status({ sync: sync(over) }), null);
    expect(at({ state: "not_logged_in" })).toEqual({ tone: "warn", key: "bar.anki.loggedOut" });
    expect(at({ state: "needs_full_sync_choice" })?.key).toBe("bar.anki.fullChoice");
    expect(at({ state: "error", error: "credentials" })).toEqual({ tone: "err", key: "bar.anki.expired" });
    expect(at({ state: "error", error: "network" })?.tone).toBe("warn");
    expect(at({ state: "error", error: "media" })?.key).toBe("bar.anki.failed");
    expect(ankiBadge(status({ open: false }), null)?.key).toBe("bar.anki.closed");
  });

  it("speaks for Anki Desktop only when it doesn't answer", () => {
    const desktop = status({ backend: "connect", sync: null });
    expect(ankiBadge(desktop, null)).toBeNull();
    expect(ankiBadge(desktop, answered)).toBeNull();
    expect(ankiBadge(desktop, silent)).toEqual({ tone: "warn", key: "bar.anki.desktopOff" });
    expect(ankiBadge(desktop, { ...silent, error: "not_ankiconnect" })?.tone).toBe("err");
  });
});

describe("ago", () => {
  const now = Date.parse("2026-12-01T12:00:00Z");
  const before = (minutes: number) => now - minutes * 60_000;

  it("is null under a minute, then whole minutes, hours, days", () => {
    expect(ago(before(0.5), now, "en")).toBeNull();
    expect(ago(before(3), now, "en")).toBe("3 minutes ago");
    expect(ago(before(125), now, "en")).toBe("2 hours ago");
    expect(ago(before(60 * 24), now, "en")).toBe("yesterday");
    expect(ago(before(3), now, "zh-CN")).toBe("3分钟前");
  });
});
