<script lang="ts">
  import { tick } from "svelte";

  import { api, failureOf, type AnkiStatus, type DeckRootSaved } from "../lib/api";
  import { t, tCode } from "../lib/i18n.svelte";

  /**
   * Settings → Anki: the deck the cards go into, one level only. Built-in
   * Anki renames the old deck with everything under it, or, once the learner
   * agrees, merges it into a deck that already has the name; Anki Desktop
   * can't rename, so the learner is asked to rename it in Anki.
   */
  let {
    status,
    builtin,
    onsaved,
  }: { status: AnkiStatus; builtin: boolean; onsaved: (root: string) => void } = $props();

  // Starts from the saved name; edits are the learner's until saved.
  // svelte-ignore state_referenced_locally
  let name = $state(status.deck_root);
  let saving = $state(false);
  let failure = $state<{ code: string; detail: string } | null>(null);
  let done = $state<(DeckRootSaved & { old: string; merged: boolean }) | null>(null);
  /** A deck already has the name: how many cards it holds, until the learner answers. */
  let taken = $state<{ name: string; cards: number } | null>(null);
  let cancelButton = $state<HTMLButtonElement>();

  const current = $derived(status.deck_root);
  const trimmed = $derived(name.trim());
  const nested = $derived(trimmed.includes("::"));
  const canSave = $derived(!saving && !taken && !!trimmed && !nested && trimmed !== current);

  async function put(merge: boolean) {
    saving = true;
    failure = null;
    done = null;
    const old = current;
    try {
      const saved = await api.setDeckRoot(trimmed, merge);
      name = saved.deck_root;
      taken = null;
      done = { ...saved, old, merged: merge };
      onsaved(saved.deck_root);
    } catch (error) {
      const f = failureOf(error);
      if (f.code === "taken" && !merge) {
        taken = { name: trimmed, cards: Number(f.detail) || 0 };
        // The safe answer is the one under the keyboard.
        await tick();
        cancelButton?.focus();
      } else {
        taken = null;
        failure = f;
      }
    } finally {
      saving = false;
    }
  }

  function save(event: SubmitEvent) {
    event.preventDefault();
    if (canSave) void put(false);
  }

  function cancel() {
    taken = null;
  }

  const takenText = $derived.by(() => {
    if (!taken) return "";
    const count = taken.cards === 0 ? "empty" : taken.cards === 1 ? "one" : "many";
    return t(`anki.deck.taken.${count}`, { name: taken.name, cards: taken.cards, old: current });
  });

  const failureText = $derived(
    failure
      ? tCode(["anki.deck.err", "anki.err"], failure.code, {
          name: trimmed,
          url: status.connect_url,
          path: status.collection_path,
          detail: failure.detail,
        })
      : "",
  );
</script>

<section class="deck-root" aria-labelledby="deck-root-title">
  <h2 id="deck-root-title" class="label">{t("anki.deck.title")}</h2>
  <form onsubmit={save}>
    <div class="row">
      <input
        class="input mono"
        aria-labelledby="deck-root-title"
        aria-invalid={nested}
        autocapitalize="off"
        spellcheck="false"
        bind:value={name}
        oninput={() => {
          failure = null;
          done = null;
          taken = null;
        }}
      />
      <button class="secondary" type="submit" disabled={!canSave}>
        {saving && !taken ? t("anki.deck.saving") : t("anki.deck.save")}
      </button>
    </div>
  </form>
  {#if nested}
    <p class="error" role="alert">{t("anki.deck.err.nested")}</p>
  {/if}

  {#if taken}
    <!-- Merging can't be undone from here, so it is asked, next to the name that caused it. -->
    <div
      class="confirm"
      role="alertdialog"
      aria-labelledby="deck-taken-text"
      aria-describedby="deck-taken-note"
      tabindex="-1"
      onkeydown={(event) => event.key === "Escape" && cancel()}
    >
      <p id="deck-taken-text" class="confirm-text">{takenText}</p>
      <p id="deck-taken-note" class="note">{t("anki.deck.merge.note", { old: current, name: taken.name })}</p>
      <div class="confirm-actions">
        <button class="secondary" bind:this={cancelButton} onclick={cancel} disabled={saving}>
          {t("anki.deck.cancel")}
        </button>
        <button class="secondary" onclick={() => put(true)} disabled={saving}>
          {saving ? t("anki.deck.saving") : t("anki.deck.merge", { name: taken.name })}
        </button>
      </div>
    </div>
  {:else}
    <p class="note">{t("anki.deck.note", { root: current })}</p>
    <!-- What saving a new name does, only once there is one to save. -->
    {#if canSave}
      <p class="note">{builtin ? t("anki.deck.builtin") : t("anki.deck.desktop")}</p>
    {/if}
  {/if}

  {#if failure}
    <p class="error" role="alert">{failureText}</p>
  {:else if done?.rename_in_anki}
    <p class="warn-box" role="status">
      {t("anki.deck.rename", { old: done.rename_in_anki, new: done.deck_root })}
    </p>
  {:else if done}
    <p class="sync ok" role="status">
      <span class="glyph" aria-hidden="true">✓</span>
      {done.merged
        ? t("anki.deck.merged", { old: done.old, new: done.deck_root })
        : done.moved
          ? t("anki.deck.moved", { old: done.old, new: done.deck_root })
          : t("anki.deck.saved", { new: done.deck_root })}
    </p>
  {/if}
</section>

<style>
  .deck-root {
    max-width: 760px;
    margin-top: 20px;
  }

  .label {
    margin: 0 0 6px;
    font-size: 13px;
    font-weight: 400;
    color: var(--muted);
  }

  form {
    margin: 0 0 8px;
  }

  .row {
    display: flex;
    gap: 8px;
    max-width: 420px;
  }

  .row .input {
    flex: 1;
    min-width: 0;
  }

  button:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  .note {
    margin: 0 0 6px;
  }

  /* The warning's own frame, so the question reads as one thing to answer. */
  .confirm {
    max-width: 620px;
    margin: 0 0 8px;
    padding: 12px 14px;
    border: 1px solid var(--warn);
    border-radius: 8px;
    background: var(--outer);
  }

  .confirm:focus {
    outline: none;
  }

  .confirm-text {
    margin: 0 0 6px;
  }

  .confirm-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 10px;
  }

  .sync {
    display: flex;
    gap: 8px;
    margin: 8px 0 0;
  }

  .glyph {
    font-family: var(--mono);
    min-width: 1em;
    color: var(--ok);
  }

  .warn-box {
    margin: 8px 0 0;
    padding: 10px 14px;
    border: 1px solid var(--warn);
    border-radius: 8px;
    background: var(--outer);
  }

  .error {
    margin: 0 0 8px;
    color: var(--err);
  }
</style>
