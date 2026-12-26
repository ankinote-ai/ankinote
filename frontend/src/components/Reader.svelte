<!--
  The text input's reader, in the Generate page's big pane: the pasted text
  set for reading, its words to tap. A tap marks a word the learner doesn't
  know; Sort has the main model turn the marks into what to learn (a word,
  or the phrase it is part of), listed under the text by sentence for the
  learner to check, edit, or leave out, with an optional sentence card per
  sentence. Generate queues the checked ones.

  Keys on the words: ← → move, Space or Enter marks, Ctrl+Enter sorts (or
  generates once the list is up to date).
-->
<script lang="ts">
  import { tick } from "svelte";

  import { session } from "../lib/generate.svelte";
  import { t, tCode } from "../lib/i18n.svelte";
  import { MARK_LIMIT, picker } from "../lib/picker.svelte";
  import { adjacent, wordsOf, type ListItem } from "../lib/picks";
  import Switch from "./Switch.svelte";

  let {
    keys,
    sentenceCards,
    ongenerate,
  }: {
    /** Show keyboard hints (not on a phone). */
    keys: boolean;
    /** Sentence cards can be made (not for a monolingual pair). */
    sentenceCards: boolean;
    ongenerate: () => void;
  } = $props();

  let words = $state<HTMLDivElement>();
  /** The word that has the tab stop. */
  let current = $state(0);

  const l = $derived(picker.layout);
  const marked = $derived(new Set(picker.marks));
  const made = $derived(new Set(picker.made));
  const count = $derived(picker.queue(sentenceCards).length);
  /** Cards from this text still being made or saved, and those in Anki (listed under This session). */
  const working = $derived(session.working(picker.source));
  const saved = $derived(session.savedCount(picker.source));
  const tooMany = $derived(picker.marks.length > MARK_LIMIT);
  /** Sort is the next step: nothing sorted yet, or the marks changed since. */
  const sortFirst = $derived(!picker.items || picker.stale);
  const groups = $derived.by(() => {
    const items = picker.items ?? [];
    const sentences = [...new Set(items.map((item) => item.sentence))].sort((a, b) => a - b);
    return sentences.map((sentence) => ({ sentence, items: items.filter((item) => item.sentence === sentence) }));
  });

  export async function focus() {
    await tick();
    focusTile(current);
  }

  function focusTile(tile: number) {
    if (!l?.tiles.length) return;
    current = Math.min(Math.max(tile, 0), l.tiles.length - 1);
    words?.querySelector<HTMLElement>(`[data-tile="${current}"]`)?.focus();
  }

  /** Whether `tile` continues a stretch of marks from the word before it. */
  function linked(tile: number): boolean {
    return !!l && marked.has(tile) && marked.has(tile - 1) && adjacent(l, tile - 1);
  }

  /** The words of the list item under the pointer or focus, lit up in the text. */
  let lit = $state<number[]>([]);

  type Seg = { text: string; tile: number | null };
  /** The text in order, each stretch of marked words (and what's between them) one run. */
  const segments = $derived.by(() => {
    const out: (Seg | Seg[])[] = [];
    if (!l) return out;
    let run: Seg[] | null = null;
    l.pieces.forEach((piece, i) => {
      const after = l.pieces[i + 1]?.tile;
      if (piece.tile !== null && marked.has(piece.tile)) {
        if (run && linked(piece.tile)) run.push(piece);
        else out.push((run = [piece]));
      } else if (piece.tile === null && run && after != null && linked(after)) {
        run.push(piece);
      } else {
        run = null;
        out.push(piece);
      }
    });
    return out;
  });

  function light(item: ListItem | null) {
    lit = item ? item.tiles : [];
  }

  /** Ctrl+Enter: the next step. */
  function next() {
    if (sortFirst && picker.marks.length) void picker.sort();
    else if (count) ongenerate();
  }

  function mark(tile: number) {
    picker.toggle(tile);
    // Marking moves the word into or out of a band, a new element: keep the
    // focus on it, so the arrow keys go on from there.
    void tick().then(() => focusTile(tile));
  }

  /** Space or Enter marks the word, as on a button (Ctrl+Enter is the next step). */
  function onWordKey(event: KeyboardEvent, tile: number) {
    if ((event.key !== "Enter" && event.key !== " ") || event.ctrlKey || event.metaKey || event.isComposing) return;
    event.preventDefault();
    if (!event.repeat) mark(tile);
  }

  function onWordsKey(event: KeyboardEvent) {
    if (event.key === "Enter" && (event.ctrlKey || event.metaKey) && !event.isComposing) {
      event.preventDefault();
      next();
      return;
    }
    if (!l) return;
    if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
      event.preventDefault();
      focusTile(current + (event.key === "ArrowRight" ? 1 : -1));
    } else if (event.key === "Home" || event.key === "End") {
      event.preventDefault();
      focusTile(event.key === "Home" ? 0 : l.tiles.length - 1);
    }
  }
</script>

{#if l}
  <div class="reader">
  <div class="cols" class:listed={!!picker.items?.length}>
    <div class="read">
    <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
    <div class="page" bind:this={words} role="group" aria-label={t("reading.words")} onkeydown={onWordsKey}>
      {#snippet word(tile: number, text: string)}
        {@const on = marked.has(tile)}
        <!-- Not a <button>: that is laid out as a box, and a line may break
             between a box and the punctuation after it. -->
        <span
          role="button"
          class="w"
          class:on
          class:lit={lit.includes(tile)}
          class:made={!on && made.has(tile)}
          data-tile={tile}
          tabindex={tile === current ? 0 : -1}
          aria-pressed={on}
          title={!on && made.has(tile) ? t("reading.made") : undefined}
          onclick={() => mark(tile)}
          onkeydown={(event) => onWordKey(event, tile)}>{text}</span
        >
      {/snippet}
      {#each segments as seg, i (i)}
        {#if Array.isArray(seg)}<span class="run"
            >{#each seg as part, j (j)}{#if part.tile === null}{part.text}{:else}{@render word(part.tile, part.text)}{/if}{/each}</span
          >{:else if seg.tile === null}{seg.text}{:else}{@render word(seg.tile, seg.text)}{/if}
      {/each}
    </div>

    <p class="how">
      {t("reading.hint")}
      {#if keys}<span class="keys">{t("reading.keys")}</span>{/if}
    </p>
    </div>

    {#if picker.items?.length}
      <section class="list" aria-label={t("reading.list")}>
        <h3>{t("reading.list")}</h3>
        {#each groups as group (group.sentence)}
          {@const fits = picker.sentenceFits(group.sentence)}
          {@const sentenceOn = sentenceCards && fits && !!picker.sentenceCards[group.sentence]}
          <div class="group">
            <div class="row said" class:off={sentenceCards && !sentenceOn}>
              {#if sentenceCards}
                <input
                  type="checkbox"
                  disabled={!fits}
                  checked={sentenceOn}
                  aria-label={t("reading.sentenceCard")}
                  title={fits ? t("reading.sentenceCard") : t("reading.sentenceTooLong")}
                  onchange={(e) => (picker.sentenceCards[group.sentence] = e.currentTarget.checked)}
                />
              {:else}<span></span>{/if}
              <p>{l.sentences[group.sentence]}</p>
              {#if sentenceCards}
                <span class="tag" title={fits ? t("reading.sentenceCard") : t("reading.sentenceTooLong")}>
                  {t("generate.kind.sentence")}
                </span>
              {/if}
            </div>
            <ul>
              {#each group.items as item (item.tiles.join())}
                <li
                  class="row item"
                  class:off={!item.on}
                  onmouseenter={() => light(item)}
                  onmouseleave={() => light(null)}
                  onfocusin={() => light(item)}
                  onfocusout={() => light(null)}
                >
                  <input type="checkbox" bind:checked={item.on} aria-label={t("reading.make", { text: item.text })} />
                  <input
                    class="text"
                    bind:value={item.text}
                    aria-label={t("reading.itemText")}
                    autocomplete="off"
                    spellcheck="false"
                  />
                  <button
                    type="button"
                    class="tag kind"
                    title={t("reading.kindTitle")}
                    onclick={() => (item.kind = item.kind === "word" ? "phrase" : "word")}
                  >
                    {t(`generate.kind.${item.kind}`)}
                  </button>
                  <p class="gloss">
                    {#if item.gloss}<span>{item.gloss}</span>{/if}
                    <mark title={t("reading.from", { words: wordsOf(l, item.tiles) })}>{wordsOf(l, item.tiles)}</mark>
                  </p>
                </li>
              {/each}
            </ul>
          </div>
        {/each}
      </section>
    {/if}
  </div>
  </div>

  <div class="bar">
    {#if picker.failure}
      <p class="error" role="alert">
        {tCode(["reading.err", "generate.err"], picker.failure.code, { detail: picker.failure.detail })}
      </p>
    {:else if tooMany}
      <p class="error" role="alert">{t("reading.err.too_many", { detail: MARK_LIMIT })}</p>
    {:else if picker.sorting}
      <p class="note busy" role="status"><span class="spin" aria-hidden="true"></span>{t("reading.sorting")}</p>
    {:else if picker.stale}
      <p class="note" role="status">{t("reading.stale")}</p>
    {:else if working}
      <p class="note busy" role="status"><span class="spin" aria-hidden="true"></span>{t("reading.working", { n: working })}</p>
    {:else if saved}
      <p class="note" role="status"><span class="ok" aria-hidden="true">✓</span> {t("reading.saved", { n: saved })}</p>
    {/if}
    <span class="auto" title={t("reading.autoSaveHint")}>
      <Switch checked={session.autoSave} onchange={(on) => (session.autoSave = on)}>{t("reading.autoSave")}</Switch>
    </span>
    <div class="buttons">
      {#if picker.marks.length || picker.items}
      <button
        class={sortFirst ? "primary" : "secondary"}
        disabled={!picker.marks.length || !!picker.sorting || tooMany}
        onclick={() => picker.sort()}
      >
        {picker.items ? t("reading.resort", { n: picker.marks.length }) : t("reading.sort", { n: picker.marks.length })}
        {#if keys && sortFirst}<kbd class="hint">Ctrl ↵</kbd>{/if}
      </button>
      {/if}
      {#if picker.items}
        <button class={sortFirst ? "secondary" : "primary"} disabled={!count || !!picker.sorting} onclick={ongenerate}>
          {count > 1 ? t("generate.submitN", { n: count }) : t("generate.submit")}
          {#if keys && !sortFirst}<kbd class="hint">Ctrl ↵</kbd>{/if}
        </button>
      {/if}
    </div>
  </div>
{/if}

<style>
  .reader {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 18px;
    margin: 0 -8px;
    padding: 2px 8px 8px;
    container: reader / inline-size;
  }

  .cols,
  .read {
    display: flex;
    flex-direction: column;
    gap: 18px;
  }

  /* Wide enough: the list sits beside the text, so both stay in view. */
  @container reader (min-width: 900px) {
    .cols.listed {
      display: grid;
      grid-template-columns: minmax(0, 60ch) minmax(300px, 1fr);
      align-items: start;
      gap: 32px;
    }

    .cols.listed .read {
      position: sticky;
      top: 0;
    }

    .cols.listed .list {
      padding-top: 0;
      border-top: 0;
    }
  }

  /* The text set for reading: one comfortable column, like a page. */
  .page {
    max-width: 66ch;
    font-size: 18px;
    line-height: 2.1;
    white-space: pre-wrap;
    overflow-wrap: anywhere;
  }

  .w {
    padding: 3px 1px;
    border-radius: 3px;
    cursor: pointer;
    /* A press marks the word; it doesn't select it. */
    -webkit-user-select: none;
    user-select: none;
    -webkit-tap-highlight-color: transparent;
  }

  .w:hover {
    background: var(--sel);
  }

  /*
   * The one bold thing: a marker pass. A stretch of marked words is one
   * band, tint over a firm underline, even where it wraps; the same band
   * names the source words in the list.
   */
  .run,
  .gloss mark {
    background: color-mix(in srgb, var(--accent) 22%, transparent);
    box-shadow: inset 0 -2px 0 var(--accent);
    border-radius: 3px;
    -webkit-box-decoration-break: clone;
    box-decoration-break: clone;
  }

  .run {
    padding: 3px 1px;
  }

  .run .w {
    padding-inline: 0;
  }

  .run .w:hover,
  .w.lit {
    background: color-mix(in srgb, var(--accent) 30%, transparent);
  }

  .w.made {
    text-decoration: underline dotted var(--ok);
    text-decoration-thickness: 2px;
    text-underline-offset: 5px;
  }

  .w:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 1px;
  }

  .how {
    max-width: 66ch;
    margin: 0;
    font-size: 14px;
    color: var(--muted);
  }

  .keys {
    margin-left: 8px;
    font-family: var(--mono);
    font-size: 12px;
    white-space: nowrap;
  }

  .list {
    max-width: 66ch;
    display: flex;
    flex-direction: column;
    gap: 20px;
    padding-top: 16px;
    border-top: 1px solid var(--border);
  }

  .list h3 {
    margin: 0 0 -8px;
    font-family: var(--mono);
    font-size: 13px;
    font-weight: 500;
    color: var(--muted);
  }

  /* A sentence, then the items met in it hanging off a rule below it. */
  .row {
    display: grid;
    grid-template-columns: 18px minmax(0, 1fr) auto;
    column-gap: 10px;
    align-items: baseline;
  }

  .said p {
    margin: 0;
    font-size: 16px;
    line-height: 1.5;
    display: -webkit-box;
    -webkit-line-clamp: 3;
    line-clamp: 3;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }

  .row.off p:not(.gloss),
  .row.off .text,
  .row.off .gloss {
    opacity: 0.5;
  }

  .row.off .text {
    text-decoration: line-through;
  }

  .group ul {
    display: flex;
    flex-direction: column;
    gap: 2px;
    margin: 8px 0 0 8px;
    padding: 0 0 0 18px;
    border-left: 2px solid var(--border);
    list-style: none;
  }

  .item {
    grid-template-areas:
      "c t k"
      ". g g";
    align-items: center;
    row-gap: 2px;
    padding: 6px 8px 8px;
    margin-left: -8px;
    border-radius: 6px;
  }

  .item:hover,
  .item:focus-within {
    background: var(--outer);
  }

  input[type="checkbox"] {
    width: 18px;
    height: 18px;
    margin: 0;
    accent-color: var(--accent);
    cursor: pointer;
  }

  input[type="checkbox"]:disabled {
    cursor: not-allowed;
    opacity: 0.5;
  }

  /* Reads as text; a field only once pointed at or focused. */
  .text {
    grid-area: t;
    min-width: 0;
    min-height: 36px;
    margin-left: -7px;
    padding: 2px 6px;
    border: 1px solid transparent;
    border-radius: 6px;
    background: none;
    color: var(--fg);
    font-size: 17px;
    font-weight: 500;
  }

  .text:hover {
    border-color: var(--border);
  }

  .text:focus {
    border-color: var(--accent);
    background: var(--tile);
    outline: none;
  }

  .tag {
    padding: 3px 8px;
    border: 1px solid var(--border);
    border-radius: 4px;
    background: none;
    color: var(--muted);
    font-family: var(--mono);
    font-size: 12px;
    line-height: 1.4;
    white-space: nowrap;
  }

  .kind {
    grid-area: k;
    background: var(--tile);
    cursor: pointer;
  }

  .kind:hover {
    color: var(--fg);
    border-color: var(--accent);
  }

  .gloss {
    grid-area: g;
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 4px 12px;
    margin: 0;
    font-size: 15px;
  }

  .gloss mark {
    padding: 0 3px;
    color: var(--fg);
    font-size: 14px;
  }

  .bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px 16px;
    margin-top: 12px;
    padding-top: 12px;
    border-top: 1px solid var(--border);
  }

  .bar p {
    flex: 1 1 240px;
    margin: 0;
  }

  .auto {
    margin-left: auto;
    font-size: 14px;
    color: var(--muted);
  }

  .busy {
    display: flex;
    align-items: center;
    gap: 8px;
    color: var(--warn);
  }

  .ok {
    color: var(--ok);
    font-family: var(--mono);
  }

  .spin {
    width: 10px;
    height: 10px;
    border: 2px solid var(--warn);
    border-right-color: transparent;
    border-radius: 50%;
    animation: spin 0.9s linear infinite;
  }

  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .spin {
      animation: none;
    }
  }

  .buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .primary:disabled,
  .secondary:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  @container app (max-width: 600px) {
    .reader {
      flex: none;
      overflow: visible;
    }

    .page {
      font-size: 17px;
    }

    .how .keys,
    kbd.hint {
      display: none;
    }

    .buttons,
    .buttons button {
      flex: 1;
    }
  }
</style>
