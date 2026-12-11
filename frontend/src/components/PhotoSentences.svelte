<!--
  The sentences read from a photo (Generate → Sentence), in the text box's
  place: tap a sentence to tick it, and Generate makes a card of each ticked
  one. Nothing is ticked unless the photo holds a single usable sentence.
  A sentence that can't be a card says why and can't be ticked; one already
  made says so, so the learner can come back for more from the same photo
  until its cards are saved (then the photo goes).
-->
<script lang="ts">
  import { t } from "../lib/i18n.svelte";
  import type { Photo, PhotoSentence } from "../lib/photo.svelte";

  let { photo }: { photo: Photo } = $props();

  /** Why a sentence can't be ticked, if it can't. */
  function why(sentence: PhotoSentence, i: number): string {
    if (photo.made[i]) return t("photo.made");
    if (sentence.unclear) return t("photo.unclear");
    if (!sentence.fits) return t("reading.sentenceTooLong");
    return "";
  }
</script>

<div class="picks">
  <!-- With one usable sentence it's ticked already: nothing to choose, nothing to say. -->
  {#if photo.sentences.filter((s) => s.usable).length > 1}
    <p class="note">{t("photo.pickHint")}</p>
  {/if}
  <ul>
    {#each photo.sentences as sentence, i (i)}
      {@const reason = why(sentence, i)}
      <li class:off={!!reason}>
        <label>
          <input
            type="checkbox"
            disabled={!!reason}
            checked={!!photo.made[i] || (!reason && !!photo.checked[i])}
            onchange={(e) => (photo.checked[i] = e.currentTarget.checked)}
          />
          <span class="text">
            {sentence.text}
            {#if reason}<span class="why">{reason}</span>{/if}
          </span>
        </label>
      </li>
    {/each}
  </ul>
</div>

<style>
  .picks {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  ul {
    display: flex;
    flex-direction: column;
    max-height: 50vh;
    margin: 0;
    padding: 0;
    overflow-y: auto;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
    list-style: none;
  }

  li + li {
    border-top: 1px solid var(--border);
  }

  label {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    padding: 10px 12px;
    cursor: pointer;
    line-height: 1.5;
  }

  li:not(.off) label:hover {
    background: var(--sel);
  }

  li.off label {
    cursor: default;
  }

  li.off .text {
    color: var(--muted);
  }

  input {
    flex: none;
    width: 18px;
    height: 18px;
    margin: 3px 0 0;
    accent-color: var(--accent);
  }

  .text {
    flex: 1;
    min-width: 0;
    overflow-wrap: anywhere;
  }

  /* The reason sits under the sentence it greys, not in a column of its own. */
  .why {
    display: block;
    font-size: 13px;
  }
</style>
