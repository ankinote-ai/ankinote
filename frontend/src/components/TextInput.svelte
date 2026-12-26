<!--
  The text input's box on the Generate page. Before reading: a box to paste
  or type the text in; text pasted into the empty box goes to the reader at
  once. While reading: the start of the text, with Edit text and New text
  (a click on it shows the text in the big pane, as a row of the list does
  its card),
  so the input pane stays short and the queue keeps its room. A photo of a
  page (from `PhotoPick` beside Mark words, or a picture pasted or dropped)
  is read into the text and goes to the reader; it stays in view in both.
-->
<script lang="ts">
  import { tick } from "svelte";

  import PhotoView from "./PhotoView.svelte";
  import { session } from "../lib/generate.svelte";
  import { t } from "../lib/i18n.svelte";
  import { textPhoto } from "../lib/photo.svelte";
  import { picker } from "../lib/picker.svelte";
  import { composing } from "../lib/keys";
  import { pictureIn } from "../lib/picture";

  let {
    shown,
    onshow,
    onread,
    onclear,
    enterSends,
  }: {
    /** The big pane shows the text (not a card from the list). */
    shown: boolean;
    /** The text's box was clicked: show the text in the big pane. */
    onshow: () => void;
    onread: () => void;
    /** New text: the big pane goes back to waiting for it. */
    onclear: () => void;
    /** Enter goes to the reader and Shift+Enter is a new line (not on a phone, where Enter is a new line). */
    enterSends: boolean;
  } = $props();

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
    textPhoto.clear();
    onclear();
    await tick();
    field?.focus();
  }

  /** The photo's text replaces the text, and goes to the reader (`PhotoPick` beside Mark words). */
  export async function take(file: File) {
    if (!(await textPhoto.take(file))) return;
    picker.clear();
    picker.text = textPhoto.text;
    onread();
  }

  /** A picture pasted or dropped is read like a photo. */
  function pictureFrom(event: Event, files: FileList | undefined | null): boolean {
    const file = pictureIn(files);
    if (!file || session.vision === "no") return false;
    event.preventDefault();
    void take(file);
    return true;
  }

  /** Text pasted into the empty box goes to the reader right away. */
  function onPaste(event: ClipboardEvent) {
    if (pictureFrom(event, event.clipboardData?.files)) return;
    if (picker.text.trim()) return;
    void tick().then(() => {
      if (picker.text.trim()) onread();
    });
  }
</script>

{#snippet photo()}
  <PhotoView photo={textPhoto} canRead={session.vision !== "no"} target={session.target} mode="text" />
{/snippet}

{#if picker.reading}
  <div class="summary" class:on={shown}>
    <button type="button" class="open" aria-current={shown ? "true" : undefined} onclick={onshow}>
      <span>{picker.text.trim()}</span>
    </button>
    <div class="actions">
      <button type="button" class="secondary small" onclick={edit}>{t("reading.edit")}</button>
      <button type="button" class="secondary small" onclick={clear}>{t("reading.clear")}</button>
    </div>
  </div>
  {#if textPhoto.picture || textPhoto.state}{@render photo()}{/if}
{:else if textPhoto.active && !textPhoto.read}
  <!-- A photo being read, or one that couldn't be: in the box's place until removed or replaced. -->
  {@render photo()}
{:else}
  <label
    class="box"
    ondragover={(event) => {
      if (event.dataTransfer?.types.includes("Files")) event.preventDefault();
    }}
    ondrop={(event) => pictureFrom(event, event.dataTransfer?.files)}
  >
    <span class="mark" aria-hidden="true">&gt;</span>
    <textarea
      bind:this={field}
      bind:value={picker.text}
      onkeydown={(event) => {
        const send = event.ctrlKey || event.metaKey || (enterSends && !event.shiftKey);
        if (event.key === "Enter" && send && !composing(event)) {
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
  {@render photo()}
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
    min-height: 200px;
    max-height: 50vh;
    padding: 0;
    border: 0;
    background: none;
    outline: none;
    resize: vertical;
    font: inherit;
    line-height: 1.6;
  }

  textarea::placeholder {
    color: var(--placeholder);
  }

  .summary {
    position: relative;
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }

  .summary:hover {
    border-color: var(--muted);
  }

  /* Shown in the big pane: the accent edge of a chosen segment. */
  .summary.on {
    border-color: var(--accent);
  }

  .open {
    padding: 0;
    border: 0;
    background: none;
    font: inherit;
    text-align: left;
    cursor: pointer;
  }

  /* The whole box is the button; Edit text and New text sit above it. */
  .open::after {
    content: "";
    position: absolute;
    inset: 0;
    border-radius: 7px;
  }

  .open:focus-visible {
    outline: none;
  }

  .open:focus-visible::after {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }

  .open span {
    display: -webkit-box;
    -webkit-line-clamp: 3;
    line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
    line-height: 1.5;
    color: var(--muted);
  }

  .on .open span {
    color: var(--fg);
  }

  .actions {
    position: relative;
    z-index: 1;
    align-self: flex-start;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .small {
    min-height: 36px;
    padding: 0 12px;
    font-size: 14px;
  }

  @container app (max-width: 600px) {
    textarea {
      min-height: 120px;
    }
  }
</style>
