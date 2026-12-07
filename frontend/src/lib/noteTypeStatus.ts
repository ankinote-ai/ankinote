import type { NoteTypeItem } from "./api";

/** Anki has an older version of the type, or lacks it or its deck. */
export function needsSetUp(item: NoteTypeItem): boolean {
  return item.state !== "synced" || !item.deck_exists;
}

/**
 * The type the Note types page opens on when the address names none: the
 * first one Anki needs set up, so an outdated type isn't hidden behind the
 * first tab on a phone; otherwise the first in the list.
 */
export function openingType(keys: string[], status: Record<string, NoteTypeItem> | null): string | undefined {
  const outdated = keys.find((key) => {
    const item = status?.[key];
    return item !== undefined && needsSetUp(item);
  });
  return outdated ?? keys[0];
}
