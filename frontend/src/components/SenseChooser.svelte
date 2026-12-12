<!--
  The senses of a word or phrase typed on its own, in the preview's place
  while its row waits for a choice: a word's by part of speech, the ones a
  card made without asking would cover already checked. The actions (make the card for the
  checked ones, cancel, keep a made card) are the preview's, under it.
-->
<script lang="ts">
  import type { Row } from "../lib/generate.svelte";
  import { t } from "../lib/i18n.svelte";
  import { canToggle, groups, type SenseChoice } from "../lib/senses";

  let { row }: { row: Row } = $props();

  const kind = $derived(row.kind as "word" | "phrase");
  const choices = $derived(row.choices ?? []);
  const shown = $derived(groups(choices));

  function limit(choice: SenseChoice): string {
    if (choice.on || canToggle(choices, kind, choice)) return "";
    return t(kind === "word" ? "senses.limitWord" : "senses.limitPhrase");
  }
</script>

<div class="chooser">
  <p class="intro">{t("senses.intro", { text: row.lemma || row.text })}</p>
  <div class="list">
    {#each shown as group, g (g)}
      <div class="group">
        {#if group.part}
          <p class="part">{group.part}</p>
        {/if}
        <ul>
          {#each group.items as choice (choice.gloss)}
            {@const why = limit(choice)}
            <li class:off={!!why}>
              <label title={why || undefined}>
                <input
                  type="checkbox"
                  checked={choice.on}
                  disabled={!canToggle(choices, kind, choice)}
                  onchange={(e) => (choice.on = e.currentTarget.checked)}
                />
                <span class="gloss">{choice.gloss}</span>
              </label>
            </li>
          {/each}
        </ul>
      </div>
    {/each}
  </div>
</div>

<style>
  .chooser {
    display: flex;
    flex-direction: column;
    gap: 12px;
    max-width: 560px;
  }

  .intro {
    margin: 0;
  }

  .list {
    display: flex;
    flex-direction: column;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }

  .group + .group {
    border-top: 1px solid var(--border);
  }

  /* The part of speech heads its senses, in the machine's voice like the queue's status. */
  .part {
    margin: 0;
    padding: 8px 12px 0;
    font: 13px var(--mono);
    color: var(--muted);
  }

  ul {
    margin: 0;
    padding: 4px 0;
    list-style: none;
  }

  label {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    min-height: 36px;
    padding: 6px 12px;
    cursor: pointer;
    line-height: 1.5;
  }

  li:not(.off) label:hover {
    background: var(--sel);
  }

  li.off label {
    cursor: default;
    color: var(--muted);
  }

  input[type="checkbox"] {
    flex: none;
    width: 18px;
    height: 18px;
    margin: 3px 0 0;
    accent-color: var(--accent);
  }

  .gloss {
    flex: 1;
    min-width: 0;
    overflow-wrap: anywhere;
  }
</style>
