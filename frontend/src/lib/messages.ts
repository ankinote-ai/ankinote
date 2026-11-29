/** Words for server results that several pages show. */
import type { ApiFailure, MediaGap, SavedNote } from "./api";
import { t, tCode, type MessageKey } from "./i18n.svelte";

/** Why a picture or recording is missing from a card. */
export function gapText(gap: MediaGap): string {
  return t(`gap.${gap.kind}.${gap.reason}` as MessageKey, { detail: gap.detail });
}

/** Where a saved note goes next: AnkiWeb sync, or Anki Desktop's own. */
export function syncText(saved: SavedNote): string {
  const sync = saved.sync;
  if (!sync) return t("sync.desktop");
  if (sync.error) return t("sync.error");
  if (sync.state === "idle") return t("sync.done");
  return t("sync.pending");
}

/** Why checking or setting up note types in Anki failed. */
export function setupErrorText(failure: ApiFailure): string {
  return tCode(["notetypes.err", "anki.err"], failure.code, {
    url: failure.detail,
    path: "",
    detail: failure.detail,
  });
}
