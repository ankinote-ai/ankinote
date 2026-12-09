<!--
  A photo taken with `PhotoPick`: of a page being read (Generate → Sentence
  and Text), or of a STEM question, which goes with what's typed. It stays
  in view (tap it to see it large) with what became of it. Remove photo goes
  back to typing alone; another photo from `PhotoPick` replaces it. Without
  a main model that reads pictures, says so instead.
-->
<script lang="ts">
  import { t, tCode, type MessageKey } from "../lib/i18n.svelte";
  import { link } from "../lib/router.svelte";
  import type { Photo } from "../lib/photo.svelte";

  let {
    photo,
    canRead,
    target,
    mode,
  }: {
    photo: Photo;
    /**
     * Sentence and Text: where unreadable words end up, greyed sentences or
     * `…` in the reader's text. STEM: the photo goes with the question as it is.
     */
    mode: "sentence" | "text" | "stem";
    /** The main model may read pictures (not listed without vision). */
    canRead: boolean;
    /** The target language (`Language` value), for "no {language} text". */
    target: string;
  } = $props();

  let large = $state<HTMLDialogElement>();

  const status = $derived.by(() => {
    switch (photo.state) {
      case "reading":
        return { text: t("photo.reading"), alert: false };
      case "partial":
        return { text: t(mode === "text" ? "photo.partialText" : "photo.partial"), alert: false };
      case "no_text":
        return { text: t("photo.no_text"), alert: true };
      case "wrong_language":
        return {
          text: t("photo.wrong_language", {
            language: target ? t(`lang.${target}` as MessageKey) : t("photo.target"),
          }),
          alert: true,
        };
      case "failed":
        return {
          text: tCode(["photo.err", "generate.err"], photo.failure?.code ?? "server", {
            detail: photo.failure?.detail ?? "",
          }),
          alert: true,
        };
      default:
        return null;
    }
  });
</script>

{#if photo.picture || photo.state}
  <div class="photo">
    {#if photo.picture}
      <button
        type="button"
        class="thumb"
        class:whole={mode === "stem"}
        aria-label={t("photo.enlarge")}
        title={t("photo.enlarge")}
        onclick={() => large?.showModal()}
      >
        <img src={photo.picture.url} alt={t("photo.alt")} />
      </button>
    {/if}
    <div class="side">
      {#if status}
        <p class="note" class:alert={status.alert} class:busy={photo.state === "reading"} role={status.alert ? "alert" : "status"}>
          {status.text}
        </p>
      {/if}
      <div class="actions">
        <button type="button" class="secondary small" onclick={() => photo.clear()}>
          {t("photo.remove")}
        </button>
      </div>
    </div>
  </div>
{:else if !canRead}
  <p class="note">
    {t(mode === "stem" ? "generate.picture.noVision" : "photo.noVision")}
    <a class="go" href="/settings/models" onclick={link}>
      {t("settings.open", { section: t("settings.section.models") })}
    </a>
  </p>
{/if}

{#if photo.picture}
  <dialog bind:this={large} class="large" onclick={() => large?.close()}>
    <img src={photo.picture.url} alt={t("photo.alt")} />
    <button type="button" class="secondary small" onclick={() => large?.close()}>{t("photo.close")}</button>
  </dialog>
{/if}

<style>
  .small {
    min-height: 36px;
    padding: 0 12px;
    font-size: 14px;
  }


  .photo {
    display: flex;
    gap: 12px;
    align-items: flex-start;
  }

  .thumb {
    flex: none;
    padding: 0;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: #fff;
    cursor: zoom-in;
    overflow: hidden;
  }

  .thumb:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }

  .thumb img {
    display: block;
    width: 72px;
    height: 96px;
    object-fit: cover;
  }

  /* A STEM question is often a wide crop of one problem: show all of it, in
     its own shape, so it can be checked at a glance (a page's top is enough
     for Sentence and Text). */
  .thumb.whole img {
    width: auto;
    height: auto;
    max-width: min(200px, 50vw);
    max-height: 96px;
    object-fit: contain;
  }

  .side {
    display: flex;
    flex: 1;
    min-width: 0;
    flex-direction: column;
    gap: 8px;
  }

  .note.alert {
    color: var(--warn);
  }

  .note.busy::after {
    content: "";
    display: inline-block;
    width: 10px;
    height: 10px;
    margin-left: 8px;
    border: 2px solid var(--muted);
    border-top-color: transparent;
    border-radius: 50%;
    vertical-align: -1px;
    animation: spin 0.8s linear infinite;
  }

  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .note.busy::after {
      animation: none;
    }
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .go {
    color: var(--accent);
    white-space: nowrap;
  }

  .large {
    max-width: min(96vw, 900px);
    max-height: 94vh;
    padding: 8px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
    color: var(--fg);
  }

  .large::backdrop {
    background: rgb(0 0 0 / 0.6);
  }

  .large img {
    display: block;
    max-width: 100%;
    max-height: calc(94vh - 64px);
    margin: 0 auto 8px;
    object-fit: contain;
  }

  .large button {
    display: block;
    margin-left: auto;
  }

</style>
