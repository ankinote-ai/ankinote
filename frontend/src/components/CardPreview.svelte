<script lang="ts">
  import type { CardSide, DraftNote, MathError } from "../lib/api";
  import { t } from "../lib/i18n.svelte";
  import { theme } from "../lib/theme.svelte";
  import frameScript from "../lib/previewFrame.js?raw";
  import { randomId } from "../lib/randomId";
  import { inlineCss, inlineImages, mathjaxSource } from "../lib/frameAssets";
  import mathjaxUrl from "mathjax/es5/tex-svg-full.js?url";

  let {
    note,
    cards = note.cards,
    back = $bindable(false),
    night,
    onmath,
  }: {
    note: DraftNote;
    /** What to show instead of the note's cards (a live edit). */
    cards?: CardSide[];
    back?: boolean;
    /** Anki's night mode; follows the app's mode when omitted. */
    night?: boolean;
    /** Called after each typeset of a STEM card with what failed. */
    onmath?: (errors: MathError[]) => void;
  } = $props();

  let index = $state(0);
  let height = $state(320);
  /** The iframe's top and bottom border: the app is border-box, so without
   * it the card would be 2px taller than the frame and scroll by that much. */
  const FRAME_BORDER = 2;
  let frame = $state<HTMLIFrameElement>();
  /** The frame document that said it's ready for content. */
  let readyDoc = $state("");

  /** The card CSS and MathJax, fetched here (see frameAssets.ts); null until
   * then. MathJax is fetched the first time a card needs it ("" if it can't
   * be), and kept: the frame keeps it too. */
  let css = $state<string | null>(null);
  let mathText = $state<string | null>(null);
  /** Whether this frame document has been sent MathJax. */
  let mathSent = "";

  /** The template shown: another note may have fewer than the one before. */
  const shown = $derived(Math.max(0, Math.min(index, cards.length - 1)));
  const card = $derived(cards[shown]!);
  const math = $derived(note.kind === "stem");

  // Anki's reviewer draws the replay button itself; this is its look, so the
  // card CSS (which only sizes the icon) previews the way Anki shows it.
  const CHROME = `
    body { margin: 0; }
    body.card { min-height: 0 !important; }
    .replay-button { display: inline-block; cursor: pointer; text-decoration: none; }
    .replay-button svg { width: 40px; height: 40px; }
    .replay-button svg circle { fill: #fff; stroke: #414141; stroke-width: 4px; }
    .replay-button svg path { fill: #414141; }
    .nightMode .replay-button svg circle { fill: #3a3a3a; stroke: #cfcfcf; }
    .nightMode .replay-button svg path { fill: #e8e8e8; }
    .preview-error { color: #c00; font-family: monospace; }
    mjx-container[jax="SVG"] > svg { overflow: visible; }
  `;

  $effect(() => {
    const source = note.css;
    let stale = false;
    void inlineCss(source).then((done) => {
      if (!stale) css = done;
    });
    return () => (stale = true);
  });

  $effect(() => {
    if (!math || mathText !== null) return;
    // Without MathJax the card still shows, formulas as their source.
    mathjaxSource(new URL(mathjaxUrl, location.origin).href).then(
      (text) => (mathText = text),
      () => (mathText = ""),
    );
  });

  /**
   * The frame the card shows in, as Anki would show it. Sandboxed without
   * same-origin, and the CSP lets only this page's own script (and MathJax,
   * which it adds with the same nonce) run: nothing in a field can reach the
   * app. It's built once; the card, its CSS and MathJax come by message, so
   * a new palette or another note doesn't reload it (MathJax alone takes
   * most of a second to start).
   */
  const frameDoc = (() => {
    const nonce = randomId();
    const csp = [
      "default-src 'none'",
      "img-src data:",
      "font-src data:",
      "style-src 'unsafe-inline'",
      `script-src 'nonce-${nonce}'`,
    ].join("; ");
    const srcdoc = `<!doctype html><html data-doc="${nonce}"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="${csp}">
<base href="${location.origin}/"><meta name="viewport" content="width=device-width">
<style>${CHROME}</style><style id="card-css"></style></head>
<body class="card"><div id="qa"></div>
<script nonce="${nonce}">${frameScript}<\/script></body></html>`;
    return { id: nonce, srcdoc };
  })();

  // MathJax goes to the frame once, the first time a card needs it.
  $effect(() => {
    if (!math || !mathText || readyDoc !== frameDoc.id || mathSent === frameDoc.id) return;
    frame?.contentWindow?.postMessage({ ankinoteMathJax: mathText }, "*");
    mathSent = frameDoc.id;
  });

  // Send the card once the frame is ready, and again on every change.
  $effect(() => {
    const mode = (night ?? theme.dark) ? " nightMode night_mode" : "";
    const html = back ? card.back : card.front;
    const cls = `card card${shown + 1}${mode}`;
    // A card asks for typesetting while MathJax is coming; if it can't come,
    // the formulas show as their source.
    const typeset = math && mathText !== "";
    if (css === null || readyDoc !== frameDoc.id) return;
    const style = css;
    let stale = false;
    void inlineImages(html).then((inlined) => {
      if (stale) return;
      const content = { html: inlined, cls, css: style, math: typeset };
      frame?.contentWindow?.postMessage({ ankinotePreview: content }, "*");
    });
    return () => (stale = true);
  });

  function onMessage(event: MessageEvent) {
    if (!frame || event.source !== frame.contentWindow) return;
    const data = event.data as { doc?: string; height?: unknown; ready?: boolean; math?: MathError[]; play?: unknown };
    if (data?.doc !== frameDoc.id) return;
    if (typeof data.play === "string") return play(data.play);
    if (data.ready) readyDoc = data.doc;
    if (typeof data.height === "number" && data.height > 0) height = data.height;
    if (Array.isArray(data.math)) onmath?.(data.math);
  }

  /** Replay buttons play here: the frame can't fetch audio (see frameAssets.ts). */
  function play(src: string) {
    const url = new URL(src, location.origin);
    if (url.origin === location.origin) void new Audio(url.href).play().catch(() => {});
  }
</script>

<svelte:window onmessage={onMessage} />

<div class="preview">
  <div class="controls">
    {#if note.cards.length > 1}
      <div class="segments" role="radiogroup" aria-label={t("preview.template")}>
        {#each note.cards as c, i (c.name)}
          <button role="radio" aria-checked={shown === i} class:on={shown === i} onclick={() => (index = i)}>
            {c.name}
          </button>
        {/each}
      </div>
    {/if}
    <!-- One template has no choice to offer, and its name ("Card 1") says
         nothing: the side alone. -->
    <div class="segments" role="radiogroup" aria-label={t("preview.side")}>
      <button role="radio" aria-checked={!back} class:on={!back} onclick={() => (back = false)}>
        {t("preview.front")}
      </button>
      <button role="radio" aria-checked={back} class:on={back} onclick={() => (back = true)}>
        {t("preview.back")}
      </button>
    </div>
  </div>
  <iframe
    bind:this={frame}
    title={t("preview.frame", { name: card.name })}
    sandbox="allow-scripts"
    srcdoc={frameDoc.srcdoc}
    style:height="{height + FRAME_BORDER}px"
  ></iframe>
</div>

<style>
  /* The card CSS sizes itself from the viewport (vw), so the frame's width
   * decides what it looks like. A frame as wide as the pane is a desktop
   * reviewer at full size; capped at a large phone's width, the card
   * renders as it will where most reviewing happens, with its own rules. */
  .preview {
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-width: 0;
    width: 100%;
    max-width: 560px;
  }

  .controls {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    justify-content: space-between;
  }

  /* A little tighter than elsewhere, so card and side share one row in a
   * phone-wide preview. */
  .segments button {
    padding: 0 10px;
  }

  iframe {
    display: block;
    width: 100%;
    min-height: 200px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }
</style>
