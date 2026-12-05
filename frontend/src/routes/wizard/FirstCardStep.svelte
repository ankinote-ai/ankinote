<script lang="ts">
  import { onMount } from "svelte";
  import CardPreview from "../../components/CardPreview.svelte";
  import StepNav from "../../components/StepNav.svelte";
  import type { FirstCard } from "../../lib/firstCard.svelte";
  import { t, tCode } from "../../lib/i18n.svelte";
  import { LANG_TAG } from "../../lib/languages";
  import { gapText, syncText } from "../../lib/messages";

  let {
    card,
    onback,
    onnext,
    onanki,
  }: {
    /** Owned by the wizard, so leaving this step doesn't lose the card. */
    card: FirstCard;
    onback: () => void;
    onnext: () => void;
    /** Go to Connect Anki, coming back here afterwards. */
    onanki: () => void;
  } = $props();

  // The target language may have changed since the card was last shown.
  onMount(() => {
    // A save error sent the user to fix Anki; back here, it no longer applies.
    if (card.failure?.during === "save") card.failure = null;
    void card.load();
  });

  const note = $derived(card.note);

  const errorText = $derived.by(() => {
    const f = card.failure;
    if (!f) return "";
    return tCode(f.during === "generate" ? "first.gen" : "first.save", f.code, { detail: f.detail });
  });

  function submit(event: SubmitEvent) {
    event.preventDefault();
    void card.generate();
  }
</script>

<p class="intro">{t("first.intro")}</p>

<div class="wrap">
  <div class="layout">
    <div class="side ask-area">
      <!-- The word and its button on one line, like a search box. -->
      <form class="ask" onsubmit={submit}>
        <label class="label" for="first-word">{t("first.word")}</label>
        <div class="row">
          <input
            id="first-word"
            class="input"
            bind:value={card.word}
            lang={card.target ? LANG_TAG[card.target] : undefined}
            maxlength="100"
            autocomplete="off"
            spellcheck="false"
            disabled={card.generating}
          />
          <button
            class={card.notes.length ? "secondary" : "primary"}
            type="submit"
            disabled={!card.word.trim() || card.generating || card.saving}
          >
            {card.notes.length ? t("first.again") : t("first.generate")}
          </button>
        </div>
      </form>

      {#if card.generating}
        <div class="working" role="status">
          <p class="mono">{t("first.generating", { word: card.word.trim(), s: card.elapsed })}</p>
          <p class="note">{t("first.patience")}</p>
        </div>
      {/if}

      {#if errorText}
        <div class="failed">
          <p class="error" role="alert">{errorText}</p>
          {#if card.failure?.during === "save" && (card.failure.code === "write_blocked" || card.failure.code === "not_open")}
            <button class="secondary" onclick={onanki}>{t("first.toAnki")}</button>
          {/if}
        </div>
      {/if}

      {#if note && !card.generating}
        {#if card.notes.length > 1}
          <div class="pos" role="radiogroup" aria-label={t("first.pos")}>
            {#each card.notes as n, i (n.id)}
              <button role="radio" aria-checked={card.selected === i} class:on={card.selected === i} onclick={() => (card.selected = i)}>
                {n.variant}
              </button>
            {/each}
          </div>
        {/if}

        {#if note.gaps.length}
          <ul class="gaps">
            {#each note.gaps as gap, i (i)}
              <li>{gapText(gap)}</li>
            {/each}
          </ul>
        {/if}
      {/if}
    </div>

    <div class="main">
      {#if note && !card.generating}
        <CardPreview {note} />
      {:else}
        <div class="placeholder" aria-hidden="true">
          <span class="mono">{card.generating ? "…" : t("first.previewEmpty")}</span>
        </div>
      {/if}
    </div>

    <div class="side save-area">
      {#if note && !card.generating}
        {#if card.saved}
          <div class="saved" role="status">
            <p><span class="ok" aria-hidden="true">✓</span> {t("first.saved", { word: note.headword, deck: card.saved.deck })}</p>
            <p class="note">{syncText(card.saved)}</p>
          </div>
        {:else}
          <p class="note where">{t("first.where", { deck: note.deck })}</p>
        {/if}
      {/if}
    </div>
  </div>
</div>

<!-- Until the card is saved, the footer's main button saves it: the one
     thing left to do sits where the step's next action always is. -->
<StepNav
  {onback}
  onnext={card.saved ? onnext : () => void card.save()}
  last
  nextLabel={card.saved ? undefined : t("first.save")}
  nextDisabled={!card.saved && (!note || card.generating)}
  busy={card.saving}
  hint={card.saved ? "" : note && !card.generating ? t("first.hint") : t("first.hintEmpty")}
/>

<style>
  .intro {
    margin: 0 0 20px;
  }

  .wrap {
    container: step / inline-size;
  }

  /* Narrow: word, preview, then save, so the card is seen before saving. */
  /* The preview column is as wide as the card will be (CardPreview caps it
     at 560px), so the empty frame shows the card's real size. */
  .layout {
    display: grid;
    gap: 20px;
    max-width: 880px;
    grid-template-areas: "ask" "main" "save";
  }

  @container step (min-width: 760px) {
    .layout {
      grid-template-columns: 300px minmax(0, 560px);
      grid-template-rows: auto 1fr;
      grid-template-areas: "ask main" "save main";
      align-items: start;
    }
  }

  .ask-area {
    grid-area: ask;
  }

  .save-area {
    grid-area: save;
  }

  .save-area:empty {
    display: none;
  }

  .side {
    display: flex;
    flex-direction: column;
    gap: 16px;
    min-width: 0;
  }

  .ask .label {
    display: block;
    margin-bottom: 6px;
    font-size: 13px;
    color: var(--muted);
  }

  .row {
    display: flex;
    gap: 8px;
  }

  .row .input {
    flex: 1;
    min-width: 0;
  }

  .row button {
    flex: none;
  }

  .mono {
    font-family: var(--mono);
    font-size: 13px;
  }

  .working p,
  .saved p,
  .where {
    margin: 0;
  }

  .working .mono {
    color: var(--warn);
  }

  .working .note,
  .saved .note {
    margin-top: 4px;
  }

  .failed {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }

  .pos {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
  }

  .pos button {
    min-height: 36px;
    padding: 0 12px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--outer);
    font-family: var(--mono);
    font-size: 13px;
    cursor: pointer;
  }

  .pos button.on {
    border-color: var(--accent);
    background: var(--sel);
  }

  .gaps {
    margin: 0;
    padding: 10px 12px 10px 28px;
    border: 1px solid var(--border);
    border-left: 3px solid var(--warn);
    border-radius: 6px;
    background: var(--outer);
    font-size: 14px;
  }

  .gaps li + li {
    margin-top: 4px;
  }

  .saved {
    padding: 12px;
    border: 1px solid var(--ok);
    border-radius: 8px;
    background: var(--outer);
  }

  .ok {
    color: var(--ok);
    font-family: var(--mono);
  }

  .main {
    grid-area: main;
    min-width: 0;
  }

  .placeholder {
    display: grid;
    place-items: center;
    max-width: 560px;
    min-height: 280px;
    border: 1px dashed var(--border);
    border-radius: 8px;
    color: var(--muted);
    text-align: center;
    padding: 16px;
  }

  .error {
    margin: 0;
    color: var(--err);
  }
</style>
