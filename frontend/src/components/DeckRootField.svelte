<script lang="ts">
  import { api, failureOf, type AnkiStatus, type DeckRootSaved } from "../lib/api";
  import { t, tCode } from "../lib/i18n.svelte";

  /**
   * Settings → Anki: the top-level deck the cards go into. One level only.
   * Built-in Anki renames the old deck with everything under it; Anki
   * Desktop can't, so the learner is asked to rename it in Anki.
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
  let done = $state<(DeckRootSaved & { old: string }) | null>(null);

  const current = $derived(status.deck_root);
  const trimmed = $derived(name.trim());
  const nested = $derived(trimmed.includes("::"));
  const canSave = $derived(!saving && !!trimmed && !nested && trimmed !== current);

  async function save(event: SubmitEvent) {
    event.preventDefault();
    if (!canSave) return;
    saving = true;
    failure = null;
    done = null;
    const old = current;
    try {
      const saved = await api.setDeckRoot(trimmed);
      name = saved.deck_root;
      done = { ...saved, old };
      onsaved(saved.deck_root);
    } catch (error) {
      failure = failureOf(error);
    } finally {
      saving = false;
    }
  }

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
        }}
      />
      <button class="secondary" type="submit" disabled={!canSave}>
        {saving ? t("anki.deck.saving") : t("anki.deck.save")}
      </button>
    </div>
  </form>
  {#if nested}
    <p class="error" role="alert">{t("anki.deck.err.nested")}</p>
  {:else if canSave}
    <!-- Older CLIs ignore the setting and keep adding into AINote. -->
    <p class="note">{t("anki.deck.cli")}</p>
  {/if}
  <p class="note">{t("anki.deck.note", { root: current })}</p>
  <p class="note">{builtin ? t("anki.deck.builtin", { root: current }) : t("anki.deck.desktop")}</p>

  {#if failure}
    <p class="error" role="alert">{failureText}</p>
  {:else if done?.rename_in_anki}
    <p class="warn-box" role="status">
      {t("anki.deck.rename", { old: done.rename_in_anki, new: done.deck_root })}
    </p>
  {:else if done}
    <p class="sync ok" role="status">
      <span class="glyph" aria-hidden="true">✓</span>
      {done.moved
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

  .row button:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  .note {
    margin: 0 0 6px;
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
