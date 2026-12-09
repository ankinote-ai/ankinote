<!--
  Where a photo of a page comes from (Generate → Sentence and Text): on a
  phone, the camera (straight to the back camera, not the photo library) or
  a picture already on it, such as a screenshot; a computer has no camera to
  open, so only the picture. Icons only: they sit at the start of the bar
  whose end is the main button.
-->
<script lang="ts">
  import { t } from "../lib/i18n.svelte";

  let {
    canRead,
    compact = false,
    ontake,
  }: {
    /** The main model may read pictures (not listed without vision). */
    canRead: boolean;
    /** Inside a composer box (STEM): tighter icon buttons than the main submit bar. */
    compact?: boolean;
    /** A photo was taken or a picture chosen. */
    ontake: (file: File) => void;
  } = $props();

  let camera = $state<HTMLInputElement>();
  let library = $state<HTMLInputElement>();

  /** Any touch input (phone, or tablet with a keyboard) has a camera to take the photo with. */
  const touch = typeof matchMedia === "function" && matchMedia("(any-pointer: coarse)").matches;

  function onPicked(event: Event & { currentTarget: HTMLInputElement }) {
    const file = event.currentTarget.files?.[0];
    event.currentTarget.value = "";
    if (file) ontake(file);
  }
</script>

<div class="pick" class:compact>
  {#if touch}
    <button
      type="button"
      class="secondary icon"
      disabled={!canRead}
      aria-label={t("photo.take")}
      title={t("photo.take")}
      onclick={() => camera?.click()}
    >
      <svg viewBox="0 0 16 16" width="18" height="18" aria-hidden="true">
        <path
          d="M2 5.5A1.5 1.5 0 0 1 3.5 4h1.6l1-1.5h3.8l1 1.5h1.6A1.5 1.5 0 0 1 14 5.5v6a1.5 1.5 0 0 1-1.5 1.5h-9A1.5 1.5 0 0 1 2 11.5z"
          fill="none"
          stroke="currentColor"
          stroke-width="1.3"
        />
        <circle cx="8" cy="8.4" r="2.4" fill="none" stroke="currentColor" stroke-width="1.3" />
      </svg>
    </button>
  {/if}
  <button
    type="button"
    class="secondary icon"
    disabled={!canRead}
    aria-label={t("photo.choose")}
    title={t("photo.choose")}
    onclick={() => library?.click()}
  >
    <svg viewBox="0 0 16 16" width="18" height="18" aria-hidden="true">
      <rect x="2" y="2.5" width="12" height="11" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.3" />
      <circle cx="5.6" cy="6" r="1.2" fill="currentColor" />
      <path d="M2.6 12.2 6.4 8.6l2.4 2.2 1.8-1.6 2.8 2.8" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linejoin="round" />
    </svg>
  </button>
  <!-- capture: straight to the back camera on a phone. -->
  <input bind:this={camera} type="file" accept="image/*" capture="environment" hidden onchange={onPicked} />
  <input bind:this={library} type="file" accept="image/*" hidden onchange={onPicked} />
</div>

<style>
  /* As tall as the button beside it, so the bar reads as one line. */
  .pick {
    display: flex;
    align-self: stretch;
    gap: 8px;
  }

  .icon {
    display: grid;
    place-items: center;
    width: 48px;
    min-height: 44px;
    padding: 0;
  }

  .pick.compact {
    align-self: auto;
    gap: 6px;
  }

  .pick.compact .icon {
    width: 36px;
    min-height: 36px;
    border-radius: 6px;
    background: var(--tile);
  }

  @media (any-pointer: coarse) {
    .pick.compact .icon {
      width: 42px;
      min-height: 40px;
    }
  }

  .secondary:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }
</style>
