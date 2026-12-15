import type { SortedItem, SortRequest } from "./picks";
import type { ChosenSense, ListedSense } from "./senses";

export type Health = { status: "ok"; version: string; python: string; platform: string };

export type InstallMethod = "docker" | "uv_tool" | "uvx" | "pip" | "unknown";

/** GET /api/update: the latest release PyPI reported and how to upgrade. */
export type UpdateStatus = {
  enabled: boolean;
  current: string;
  latest: string | null;
  available: boolean;
  /** The new release raises the major version: read its notes first. */
  major: boolean;
  install: InstallMethod;
  /** The detected install path's command, or every one when it's unknown. */
  commands: { install: InstallMethod; command: string }[];
  notes_url: string | null;
};

export type Route = "text" | "image" | "speech";
export const ROUTES: Route[] = ["text", "image", "speech"];

export type Provider = {
  id: string;
  label: string;
  /** The wizard's pick, unless another preset claims the interface language. */
  recommended: boolean;
  /** Interface languages where this preset is the pick instead. */
  recommended_locales: string[];
  models: Partial<Record<Route, string>>;
  base_url: string;
  key_url: string;
};

export type RouteView = {
  profile: string;
  provider: string;
  model: string;
  base_url: string;
  key_hint: string;
  follows_preset: boolean;
  /** False: the route is switched off and this is what it keeps. */
  enabled: boolean;
  /** Text route: can the model read a picture? "unknown" is allowed to try. */
  vision: "" | "yes" | "no" | "unknown";
};

export type Settings = {
  needs_setup: boolean;
  ui_language: string;
  defaults: { native_language: string; target_language: string; generate_image: boolean };
  anki_backend: string;
  anki_collection_path: string;
  models: Record<Route, RouteView | null>;
  /** For the saved target: a text model that makes its cards worse → the one to suggest. */
  better_text_models: Record<string, string>;
};

/** One route as sent to the server. `api_key: null` keeps the saved key. */
export type RouteIn = {
  provider: string;
  model: string;
  base_url: string;
  api_key: string | null;
  /** False: switched off, kept for switching back on. */
  enabled?: boolean;
};
export type RoutesIn = { text: RouteIn; image: RouteIn | null; speech: RouteIn | null };

export type FailureCode =
  | ""
  | "auth"
  | "api_disabled"
  | "key_restricted"
  | "billing"
  | "model_not_found"
  | "quota"
  | "timeout"
  | "unreachable"
  | "cannot_list"
  | "error";

export type RouteCheck = {
  status: "ok" | "failed" | "unverified" | "off";
  model: string;
  checked: "generated" | "listed" | "";
  code: FailureCode;
  detail: string;
};

export type ModelList = { models: string[]; code: FailureCode; detail: string };

export type AnkiBackend = "collection" | "connect";
export type Direction = "upload" | "download";

export type SyncView = {
  state:
    | "not_logged_in"
    | "initializing"
    | "idle"
    | "syncing"
    | "pending"
    | "needs_full_sync_choice"
    | "error";
  initialized: boolean;
  full_sync_required: boolean;
  directions: Direction[];
  /** network, credentials, media, backup, full_sync_required, state_store, driver… */
  error: string | null;
  /** Anki's own reason for a `driver` error, with credentials masked. */
  detail?: string | null;
  last_success: string | null;
  result: { collection_ok: boolean; media_ok: boolean } | null;
};

/** Whether AnkiConnect answers at `url`; detecting doesn't choose it. */
export type DesktopProbe = {
  url: string;
  /** AnkiConnect's API version; null when it didn't answer. */
  version: number | null;
  /** unreachable, not_ankiconnect, ankiconnect */
  error: string | null;
};

export type AnkiStatus = {
  /** The backend in use now. */
  backend: AnkiBackend;
  /** What the step preselects: the backend chosen, else Anki Desktop. */
  choice: AnkiBackend;
  /** The user saved a choice, or the deployment set one (headless Docker). */
  chosen: boolean;
  builtin_available: boolean;
  connect_url: string;
  collection_path: string;
  /** Whether the built-in collection is open. */
  open: boolean;
  open_error: { code: string; detail: string } | null;
  account: string | null;
  account_managed: boolean;
  sync: SyncView | null;
  /** A full upload or download is running. */
  busy: boolean;
  writable: boolean;
  /** Cards in ankinote's collection, only while a full-sync choice is pending. */
  local_cards: number | null;
  /** The top-level deck cards go into (`<root>::Words` and the rest). */
  deck_root: string;
};

/** A new top-level deck name, saved. */
export type DeckRootSaved = {
  deck_root: string;
  /** Built-in Anki renamed the old deck, and everything under it. */
  moved: boolean;
  /** Anki Desktop: the old deck the learner should rename in Anki, if any. */
  rename_in_anki: string | null;
};

/** How one of ankinote's note types stands in Anki. */
export type NoteTypeItem = {
  key: string;
  name: string;
  deck: string;
  state: "synced" | "update" | "missing";
  deck_exists: boolean;
  /** What setting it up would add or change. */
  missing_fields: string[];
  missing_templates: string[];
  /** Templates Anki has under another language's name; updating renames them. */
  renamed_templates: string[];
  css_differs: boolean;
  /** Only from setting it up. */
  result?: "created" | "updated" | "unchanged";
};

/** One of ankinote's note types as this release defines it; no Anki needed. */
/** The palettes cards use in Anki's day and night modes. */
export type CardTheme = { light: string; dark: string };

export type CardThemeSaved = CardTheme & {
  /** Keys of the note types restyled in Anki. */
  restyled: string[];
  /** Why Anki couldn't be restyled; the theme is saved either way. */
  anki: { code: string; detail: string } | null;
};

export type NoteTypeInfo = {
  key: string;
  kind: Kind;
  stem_type: StemType | null;
  /** The Anki note type's name. */
  name: string;
  deck: string;
  fields: string[];
  templates: string[];
};

export type Languages = {
  native: string;
  target: string;
  natives: string[];
  /** `monolingual`: also offered as the card language (cards explain it in itself). */
  /** `reading`: its words can be picked from a text (Generate → Text). */
  /** `better_text_models`: a text model that makes its cards worse → the one to suggest. */
  targets: {
    id: string;
    beta: boolean;
    monolingual: boolean;
    reading: boolean;
    better_text_models: Record<string, string>;
  }[];
  /** The saved text model, for `better_text_models`. */
  text_model: string;
  /** Each native language → the targets it can learn; the only pairs offered. */
  pairs: Record<string, string[]>;
};
/** What a line of input becomes. */
export type Kind = "word" | "phrase" | "sentence" | "stem";
export const KINDS: Kind[] = ["word", "phrase", "sentence", "stem"];

/** The four STEM note types; generating can also let the model choose. */
export type StemType = "concept" | "formula" | "procedure" | "example";
export const STEM_TYPES: StemType[] = ["concept", "formula", "procedure", "example"];
/** How hard the model thinks on a STEM card; "default" is the provider's own. */
export type Thinking = "off" | "low" | "medium" | "high" | "default";
export const THINKING: Thinking[] = ["off", "low", "medium", "high", "default"];

/** A formula MathJax couldn't typeset: its TeX and MathJax's message. */
export type MathError = { tex: string; message: string };

/** Media a card goes without: no model for it, or the model failed. */
export type MediaGap = { kind: "audio" | "image"; reason: "not_set_up" | "failed"; detail: string };

/**
 * A problem the model saw in a line. The notes were made from the line as
 * typed, except `corrected`: a misspelled word or phrase, made as
 * `correction`. On a knowledge line, `word_card` / `phrase_card`: it only
 * asks about a word or phrase to learn, which that card teaches better.
 * `note` is in the card's native language.
 */
export type InputIssue = {
  kind:
    | "several"
    | "typo"
    | "corrected"
    | "wrong_language"
    | "fragment"
    | "context_mismatch"
    | "word_card"
    | "phrase_card";
  note: string;
  /**
   * typo: the whole line fixed; corrected: what the notes were made from;
   * wrong_language: the line in the target language; word_card /
   * phrase_card: the word or phrase to make that card for.
   */
  correction: string | null;
  /** several: each item as its own line. */
  parts: string[];
};

/** One card of a note, both sides rendered from the real Anki templates. */
export type CardSide = { name: string; front: string; back: string };

/** A record in a list field; `id` ties it to the generated one (new rows have none). */
export type FormRow = { id?: number; cells: Record<string, string> };

/** One editable part of a note, with its value and the model's limits. */
export type FormField =
  | { key: string; type: "text" | "area"; required: boolean; value: string }
  | { key: string; type: "lines"; min: number; max: number | null; value: string[] }
  | { key: string; type: "rows"; min: number; max: number | null; columns: string[]; value: FormRow[] };

/** What the edit endpoint takes: lines as a list, rows with their ids. */
export type FormValues = Record<string, string | string[] | FormRow[]>;

/** A generated, unsaved note; `note_id` is set once it's saved. */
export type DraftNote = {
  id: string;
  kind: Kind;
  /** The word, phrase or sentence the note is about; a STEM card's front. */
  headword: string;
  /** A word's part of speech, a STEM card's type; empty otherwise. */
  variant: string;
  note_type: string;
  deck: string;
  gaps: MediaGap[];
  css: string;
  cards: CardSide[];
  /** The parts that can be edited before saving. */
  form: FormField[];
  note_id: number | null;
  /** An edit or rewrite can be undone. */
  can_undo: boolean;
};

export type SavedNote = { note_id: number; deck: string; sync: SyncView | null };

/**
 * Notes the server kept unsaved across a reload or restart: what one
 * generate request made, with what it asked for, to make the row again.
 */
export type KeptRow = {
  kind: Kind;
  text: string;
  context: string | null;
  as_typed: boolean;
  /** Words and phrases: the senses chosen; empty for the model's own (or before 1.5). */
  senses?: ChosenSense[];
  card_type: StemType | null;
  thinking: Thinking | null;
  picture: { data: string; mime: "image/png" | "image/jpeg" | "image/webp" } | null;
  issues: InputIssue[];
  notes: DraftNote[];
};

/**
 * What a photo of a page holds. `partial`: `…` stands where words couldn't
 * be read; `no_text` and `wrong_language` come with empty text.
 */
export type Transcript = { status: "ok" | "partial" | "no_text" | "wrong_language"; text: string };

/** A 422 from the server about one route's draft (unknown provider, missing key…). */
export class DraftError extends Error {
  constructor(
    readonly code: "key_missing" | "invalid",
    readonly route: Route,
    message: string,
  ) {
    super(message);
  }
}

/** Any other error reply: `code` says what went wrong (see the endpoint). */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    readonly detail: string,
  ) {
    super(`${status} ${code}`);
  }
}

/** Why a request failed: the server's error code and detail, or "server" when it gave none. */
export type ApiFailure = { code: string; detail: string };

export function failureOf(error: unknown): ApiFailure;
/** The same, marked with what was being done when it failed. */
export function failureOf<D extends string>(error: unknown, during: D): ApiFailure & { during: D };
export function failureOf(error: unknown, during?: string): ApiFailure & { during?: string } {
  const failure = error instanceof ApiError ? { code: error.code, detail: error.detail } : { code: "server", detail: "" };
  return during === undefined ? failure : { ...failure, during };
}

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method,
    headers: { Accept: "application/json", ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!response.ok) {
    const { detail } = await response.json().catch(() => ({ detail: null }));
    if (response.status === 422 && detail && typeof detail === "object" && "route" in detail) {
      throw new DraftError(detail.code, detail.route, detail.message);
    }
    if (detail && typeof detail === "object" && "code" in detail) {
      throw new ApiError(response.status, detail.code, detail.detail ?? "");
    }
    throw new ApiError(response.status, "error", "");
  }
  return (await response.json()) as T;
}

export const api = {
  health: () => request<Health>("GET", "/api/health"),
  update: () => request<UpdateStatus>("GET", "/api/update"),
  settings: () => request<Settings>("GET", "/api/settings"),
  patchSettings: (patch: Partial<Settings["defaults"]> & { ui_language?: string }) =>
    request<Settings>("PATCH", "/api/settings", patch),
  languages: () => request<Languages>("GET", "/api/languages"),
  providers: () => request<Provider[]>("GET", "/api/models/providers"),
  saveModels: (routes: RoutesIn) => request<Settings>("PUT", "/api/models", routes),
  testModels: (routes: RoutesIn) =>
    request<Record<Route, RouteCheck>>("POST", "/api/models/test", routes),
  listModels: (route: Route, target: RouteIn) =>
    request<ModelList>("POST", "/api/models/list", { route, target }),
  anki: () => request<AnkiStatus>("GET", "/api/anki"),
  ankiDesktop: () => request<DesktopProbe>("GET", "/api/anki/desktop"),
  setAnkiBackend: (backend: AnkiBackend) =>
    request<AnkiStatus>("PUT", "/api/anki/backend", { backend }),
  ankiLogin: (email: string, password: string) =>
    request<AnkiStatus>("POST", "/api/anki/login", { email, password }),
  ankiLogout: () => request<AnkiStatus>("POST", "/api/anki/logout"),
  ankiSync: () => request<AnkiStatus>("POST", "/api/anki/sync"),
  ankiFullSync: (direction: Direction) =>
    request<AnkiStatus>("POST", "/api/anki/full-sync", { direction }),
  /** `merge`: Built-in Anki merges into a deck that already has the name (else 409 `taken`, detail its card count). */
  setDeckRoot: (name: string, merge = false) =>
    request<DeckRootSaved>("PUT", "/api/anki/deck-root", { name, merge }),
  noteTypes: () => request<NoteTypeItem[]>("GET", "/api/anki/note-types"),
  prepareNoteTypes: () => request<NoteTypeItem[]>("POST", "/api/anki/note-types"),
  prepareNoteType: (key: string) => request<NoteTypeItem>("POST", `/api/anki/note-types/${key}`),
  noteTypeInfo: () => request<NoteTypeInfo[]>("GET", "/api/note-types"),
  /** A made-up note of this type, rendered like a draft; `theme` previews another card theme. */
  noteTypeSample: (key: string, theme?: CardTheme) =>
    request<DraftNote>(
      "GET",
      `/api/note-types/${key}/sample${theme ? `?${new URLSearchParams(theme)}` : ""}`,
    ),
  cardTheme: () => request<CardTheme & { palettes: string[] }>("GET", "/api/card-theme"),
  /** Saves the theme and restyles the note types Anki has. */
  saveCardTheme: (theme: CardTheme) => request<CardThemeSaved>("PUT", "/api/card-theme", theme),
  generate: (
    kind: Kind,
    text: string,
    options: {
      card_type?: StemType;
      /** STEM: a picture of the question. */
      reference_image?: { data: string; mime: string };
      /** Words and phrases: the sentence the item was met in. */
      context?: string;
      /** Words and phrases: the spelling is meant; don't correct it. */
      as_typed?: boolean;
      /** Words and phrases without a context: the senses the card covers. */
      senses?: ChosenSense[];
      /** STEM: omit for medium (a custom endpoint: its own default). */
      thinking?: Thinking;
      /** STEM: the draft this makes again; once saved, saving updates its note. */
      replaces?: string;
    } = {},
  ) =>
    request<{ notes: DraftNote[]; issues?: InputIssue[] }>("POST", `/api/cards/${kind}`, {
      text,
      ...options,
    }),
  /** A word's or phrase's senses, to choose from before its card is made (`senses.ts`). */
  listSenses: (kind: "word" | "phrase", text: string, as_typed = false) =>
    request<{ lemma: string; senses: ListedSense[] }>("POST", `/api/cards/${kind}/senses`, { text, as_typed }),
  /** The saved target language's text in a photo of a page (`photo.svelte.ts`). */
  transcribe: (picture: { data: string; mime: string }) =>
    request<Transcript>("POST", "/api/reading/transcribe", { picture }),
  /** What to learn from the words marked in a text: one item per card (`picks.ts`). */
  sortMarks: (sentences: SortRequest["sentences"]) =>
    request<{ items: SortedItem[] }>("POST", "/api/reading/sort", { sentences }),
  editDraft: (id: string, values: FormValues) =>
    request<DraftNote>("PUT", `/api/cards/drafts/${id}/fields`, { values }),
  /** STEM: the cards with these edits, without applying them. */
  previewDraft: (id: string, values: FormValues) =>
    request<{ cards: CardSide[] }>("POST", `/api/cards/drafts/${id}/preview`, { values }),
  /** STEM: the model rewrites the card as `instruction` asks, maybe as another type. */
  rewriteDraft: (id: string, instruction: string, card_type?: StemType) =>
    request<DraftNote>("POST", `/api/cards/drafts/${id}/rewrite`, { instruction, card_type }),
  /** STEM: the model fixes only the formulas the preview couldn't typeset. */
  fixLatex: (id: string, errors: MathError[]) =>
    request<DraftNote>("POST", `/api/cards/drafts/${id}/fix-latex`, { errors: errors.slice(0, 20) }),
  undoDraft: (id: string) => request<DraftNote>("POST", `/api/cards/drafts/${id}/undo`),
  saveDraft: (id: string) => request<SavedNote>("POST", `/api/cards/drafts/${id}/save`),
  /** The unsaved notes, oldest first: what the page had before a reload or restart. */
  keptDrafts: () => request<{ rows: KeptRow[] }>("GET", "/api/cards/drafts"),
  /** Drop a draft the page no longer shows; one already gone is fine. */
  discardDraft: (id: string) => request<{ discarded: boolean }>("DELETE", `/api/cards/drafts/${id}`),
};
