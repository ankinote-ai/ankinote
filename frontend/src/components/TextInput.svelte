<!--
  The text input's box on the Generate page. Before reading: a box to paste
  or type the text in; text pasted into the empty box goes to the reader at
  once. While reading: the start of the text, with Edit text and New text,
  so the input pane stays short and the queue keeps its room.
-->
<script lang="ts">
  import { tick } from "svelte";

  import { t } from "../lib/i18n.svelte";
  import { picker } from "../lib/picker.svelte";

  let { onread }: { onread: () => void } = $props();

  let field = $state<HTMLTextAreaElement>();

  export function focus() {
    field?.focus();
  }

  async function edit() {
    picker.edit();
    await tick();
    field?.focus();
  }

  async function clear() {
    picker.clear();
    await tick();
    field?.focus();
  }

  /** Text pasted into the empty box goes to the reader right away. */
  function onPaste() {
    if (picker.text.trim()) return;
    void tick().then(() => {
      if (picker.text.trim()) onread();
    });
  }
</script>

{#if picker.reading}
  <div class="summary">
    <p>{picker.text.trim()}</p>
    <div class="actions">
      <button type="button" class="secondary small" onclick={edit}>{t("reading.edit")}</button>
      <button type="button" class="secondary small" onclick={clear}>{t("reading.clear")}</button>
    </div>
  </div>
{:else}
  <label class="box">
    <span class="mark" aria-hidden="true">&gt;</span>
    <textarea
      bind:this={field}
      bind:value={picker.text}
      onkeydown={(event) => {
        if (event.key === "Enter" && (event.ctrlKey || event.metaKey) && !event.isComposing) {
          event.preventDefault();
          onread();
        }
      }}
      onpaste={onPaste}
      placeholder={t("reading.placeholder")}
      aria-label={t("generate.input")}
      spellcheck="false"
    ></textarea>
  </label>
{/if}

<style>
  .box {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }

  .box:focus-within {
    border-color: var(--accent);
  }

  .mark {
    font-family: var(--mono);
    color: var(--accent);
    line-height: 1.6;
  }

  textarea {
    flex: 1;
    min-width: 0;
    min-height: 120px;
    max-height: 30vh;
    padding: 0;
    border: 0;
    background: none;
    outline: none;
    resize: vertical;
    font: inherit;
    line-height: 1.6;
  }

  textarea::placeholder {
    color: var(--muted);
  }

  .summary {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }

  .summary p {
    display: -webkit-box;
    -webkit-line-clamp: 3;
    line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
    margin: 0;
    line-height: 1.5;
    color: var(--muted);
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .small {
    min-height: 36px;
    padding: 0 12px;
    font-size: 14px;
  }

  @container app (max-width: 1000px) {
    textarea {
      min-height: 72px;
    }
  }
</style>
