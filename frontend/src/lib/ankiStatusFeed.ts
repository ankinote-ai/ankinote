/**
 * Anki status as "Connect Anki" learns it (login, sync, logout), passed to
 * the top bar so its line changes at once instead of at its next poll.
 */
import type { AnkiStatus } from "./api";

type Listener = (status: AnkiStatus) => void;

const listeners = new Set<Listener>();

/** Hear each new status; returns the function that stops listening. */
export function onAnkiStatus(listener: Listener): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function publishAnkiStatus(status: AnkiStatus): void {
  for (const listener of listeners) listener(status);
}
