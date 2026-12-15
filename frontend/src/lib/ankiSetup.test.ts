import { beforeEach, describe, expect, it, vi } from "vitest";

import type { AnkiStatus, Direction, NoteTypeItem, SyncView } from "./api";

const api = vi.hoisted(() => ({
  anki: vi.fn(),
  ankiDesktop: vi.fn(),
  setAnkiBackend: vi.fn(),
  ankiLogin: vi.fn(),
  ankiFullSync: vi.fn(),
  noteTypes: vi.fn(),
  prepareNoteTypes: vi.fn(),
}));

vi.mock("./api", async (original) => ({
  ...(await original<typeof import("./api")>()),
  api,
}));

const { AnkiSetup } = await import("./ankiSetup.svelte");

const sync = (over: Partial<SyncView> = {}): SyncView => ({
  state: "idle",
  initialized: true,
  full_sync_required: false,
  directions: ["upload", "download"],
  error: null,
  last_success: null,
  result: null,
  ...over,
});

const status = (over: Partial<AnkiStatus> = {}): AnkiStatus => ({
  backend: "collection",
  choice: "collection",
  chosen: true,
  builtin_available: true,
  connect_url: "http://localhost:8765",
  collection_path: "/data/collection.anki2",
  open: true,
  open_error: null,
  account: "me@example.com",
  account_managed: false,
  sync: sync(),
  busy: false,
  writable: true,
  local_cards: null,
  deck_root: "AnkiNote",
  ...over,
});

/** Anki wants a full sync, and these are the ways it allows. */
const pending = (directions: Direction[]) =>
  status({
    writable: false,
    sync: sync({
      state: "needs_full_sync_choice",
      initialized: false,
      full_sync_required: true,
      directions,
      error: "full_sync_required",
    }),
  });

const synced: NoteTypeItem[] = [];

async function loggedInWith(after: AnkiStatus) {
  api.anki.mockResolvedValue(status({ chosen: false, account: null, sync: sync({ state: "not_logged_in" }) }));
  api.ankiLogin.mockResolvedValue(after);
  const setup = new AnkiSetup();
  await setup.load();
  setup.email = "me@example.com";
  setup.password = "secret";
  await setup.login();
  setup.dispose();
  return setup;
}

beforeEach(() => {
  vi.resetAllMocks();
  api.ankiDesktop.mockResolvedValue({ url: "http://localhost:8765", version: null, error: "unreachable" });
  api.setAnkiBackend.mockResolvedValue(status({ sync: sync({ state: "not_logged_in" }) }));
  api.noteTypes.mockResolvedValue(synced);
  api.prepareNoteTypes.mockResolvedValue(synced);
});

describe("first AnkiWeb login on built-in Anki", () => {
  it.each<Direction>(["download", "upload"])(
    "takes the only way Anki allows (%s) without asking: nothing is replaced",
    async (direction) => {
      api.ankiFullSync.mockResolvedValue(status());
      await loggedInWith(pending([direction]));
      expect(api.ankiFullSync).toHaveBeenCalledExactlyOnceWith(direction);
    },
  );

  it("asks when both sides have cards, since one replaces the other", async () => {
    const setup = await loggedInWith(pending(["upload", "download"]));
    expect(api.ankiFullSync).not.toHaveBeenCalled();
    expect(setup.sync?.state).toBe("needs_full_sync_choice");
  });

  it("tries the only way once; a failure leaves the button", async () => {
    api.ankiFullSync.mockResolvedValue(
      status({
        writable: false,
        sync: sync({ state: "error", initialized: false, full_sync_required: true, directions: ["download"], error: "backup" }),
      }),
    );
    await loggedInWith(pending(["download"]));
    expect(api.ankiFullSync).toHaveBeenCalledOnce();
  });
});

describe("the top bar follows this step", () => {
  it("hears every status the step gets, so it never lags behind a login", async () => {
    const { onAnkiStatus } = await import("./ankiStatusFeed");
    const heard: (AnkiStatus | null)[] = [];
    const stop = onAnkiStatus((s) => heard.push(s));
    const after = status({ sync: sync({ state: "error", error: "driver", detail: "clock is off" }) });
    const setup = await loggedInWith(after);
    stop();
    expect(heard).toContainEqual(after);
    expect(heard.at(-1)).toEqual(setup.status);
  });
});
