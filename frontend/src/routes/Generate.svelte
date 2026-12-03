<script lang="ts">
  import { tick } from "svelte";

  import CardPreview from "../components/CardPreview.svelte";
  import FieldEditor from "../components/FieldEditor.svelte";
  import Pane from "../components/Pane.svelte";
  import Reader from "../components/Reader.svelte";
  import TextInput from "../components/TextInput.svelte";
  import {
    KINDS,
    STEM_TYPES,
    THINKING,
    type InputIssue,
    type MathError,
    type StemType,
  } from "../lib/api";
  import { editErrorText } from "../lib/editText";
  import { session, type Row } from "../lib/generate.svelte";
  import { picker } from "../lib/picker.svelte";
  import { PictureError, pictureIn, readPicture, type Picture } from "../lib/picture";
  import { t, tCode, type MessageKey } from "../lib/i18n.svelte";
  import { gapText, syncText } from "../lib/messages";
  import { link } from "../lib/router.svelte";
  import { sectionFor } from "../lib/settings";

  void session.load();

  let input = $state("");
  let width = $state(1200);
  let field = $state<HTMLTextAreaElement | HTMLInputElement>();
  let queueList = $state<HTMLUListElement>();
  let fileInput = $state<HTMLInputElement>();
  let workEl = $state<HTMLDivElement>();
  let textInput = $state<ReturnType<typeof TextInput>>();
  let reader = $state<ReturnType<typeof Reader>>();
  /** Text input: the big pane shows the text to mark, or a card's preview. */
  let view = $state<"text" | "card">("text");
  /** STEM: the picture of the question, if one is attached. */
  let picture = $state<Picture | null>(null);
  let pictureError = $state("");

  /** Matches the CSS container query: a phone gets a single-line input. */
  const phone = $derived(width <= 600);
  const fromText = $derived(session.fromText);
  const stem = $derived(!fromText && session.kind === "stem");
  /** One line to type in; STEM and a text keep the big box. */
  const compact = $derived(phone && !stem && !fromText);
  /** A single-line input would drop the line breaks of several lines. */
  const oneLine = $derived(compact && !input.includes("\n"));
  const lines = $derived(
    fromText
      ? Number(!!picker.text.trim())
      : stem
        ? input.trim() || picture
          ? 1
          : 0
        : input.split("\n").filter((line) => line.trim()).length,
  );
  const canPicture = $derived(session.vision !== "no");
  const row = $derived(session.selected);
  const note = $derived(row?.note ?? null);
  const editing = $derived(row?.editing ?? null);
  /** A STEM edit: the form and the card side by side, the card following the form. */
  const live = $derived(!!editing?.isLive);
  /** Too narrow for side by side: the form and the card are tabs. */
  const tabbed = $derived(width <= 760);

  const TABS = ["form", "preview"] as const;
  /** The big pane shows the reader: the text input's text, words to mark. */
  const reading = $derived(fromText && picker.reading && view === "text" && !editing);
  /** Tabs between the reader and the cards made from it. */
  const readingTabs = $derived(fromText && picker.reading && !editing && session.rows.length > 0);
  /** The input chips: the card types, and words picked from a text before STEM. */
  const INPUTS = [...KINDS.filter((k) => k !== "stem"), "text", "stem"] as const;

  let instruction = $state("");
  let rewriteType = $state<StemType | "">("");
  let liveTab = $state<"form" | "preview">("form");
  /** The live card starts on its back, where most of what's edited is. */
  let liveBack = $state(true);
  /** Formulas the preview couldn't typeset, for the note shown (by id). */
  let math = $state<{ id: string; errors: MathError[] }>({ id: "", errors: [] });
  let liveMath = $state<MathError[]>([]);

  function typeName(type: string): string {
    return t(`stem.type.${type}` as MessageKey);
  }

  async function submitRewrite() {
    if (!row) return;
    const target = row;
    if (await session.rewrite(target, instruction, rewriteType || undefined)) {
      instruction = "";
      rewriteType = "";
    }
  }

  /** The formulas the shown note's preview reported, if there are any to fix. */
  const fixable = $derived(
    note?.kind === "stem" && !editing && math.id === note.id ? math.errors : [],
  );

  function fixMath() {
    if (row && fixable.length) void session.fixLatex(row, fixable);
  }

  function changeFailureText(r: Row): string {
    const f = r.changeFailure;
    if (!f) return "";
    if (f.during === "undo") return t("undo.err", { detail: f.detail || f.code });
    if (f.code === "blank") return t("rewrite.err.blank");
    if (f.code === "draft_gone") return t("generate.saveErr.draft_gone");
    return tCode("generate.err", f.code, { detail: f.detail });
  }

  function rewriteSeconds(r: Row): number {
    return Math.max(0, Math.round((session.now - r.rewriting) / 1000));
  }

  /** What a row is called: its question, shortened, or "Picture" for a picture alone. */
  function label(r: Row): string {
    const text = r.text.replace(/\s+/g, " ");
    if (!text) return t("generate.picture.label");
    return text.length > 80 ? `${text.slice(0, 80)}…` : text;
  }

  function previewTitle(): string {
    if (!row) return t("generate.preview");
    return t(editing ? "edit.title" : "generate.previewOf", { text: label(row) });
  }

  function submit() {
    let added = false;
    if (fromText) {
      readText();
      return;
    } else if (stem) {
      added = session.addStem(input, picture ?? undefined);
      if (added) {
        input = "";
        picture = null;
        pictureError = "";
      }
    } else {
      added = session.add(input) > 0;
      if (added) input = "";
    }
    if (added && phone) {
      // The page scrolls on a phone: close the keyboard and go back to the
      // top, where the session strip shows the new card's progress.
      field?.blur();
      const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
      workEl?.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
    } else {
      field?.focus();
    }
  }

  /** Text input: put the text in the reader, to mark words in. */
  function readText() {
    if (!picker.read()) return;
    view = "text";
    if (phone) {
      // The reader is the pane above the input: scroll up to it.
      const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
      workEl?.querySelector("[data-area=preview]")?.scrollIntoView({ behavior: reduce ? "auto" : "smooth" });
    }
    void tick().then(() => reader?.focus());
  }

  /** Text input: queue the checked items (and sentence cards) as cards. */
  function generateFromText() {
    const added = session.addPicks(picker.queue(!session.monolingual));
    if (!added) return;
    picker.sent();
    if (phone) {
      const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
      workEl?.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
    } else {
      void reader?.focus();
    }
  }

  async function attach(file: File | null) {
    if (!file) return;
    pictureError = "";
    if (!canPicture) {
      pictureError = t("generate.picture.noVision");
      return;
    }
    try {
      picture = await readPicture(file);
    } catch (error) {
      const code = error instanceof PictureError ? error.code : "read";
      pictureError = t(`generate.picture.err.${code}` as MessageKey);
    }
  }

  /** Ctrl+V with a picture on the clipboard attaches it; text pastes as usual. */
  function onPaste(event: ClipboardEvent) {
    if (oneLine) return pasteLines(event);
    if (!stem) return;
    const file = pictureIn(event.clipboardData?.files);
    if (!file) return;
    event.preventDefault();
    void attach(file);
  }

  /** Several lines pasted on a phone: keep them, and show them in a box. */
  function pasteLines(event: ClipboardEvent) {
    const text = event.clipboardData?.getData("text/plain") ?? "";
    if (!text.includes("\n") || !(field instanceof HTMLInputElement)) return;
    event.preventDefault();
    const start = field.selectionStart ?? input.length;
    const end = field.selectionEnd ?? input.length;
    input = input.slice(0, start) + text.replace(/\r\n?/g, "\n") + input.slice(end);
    void tick().then(() => field?.focus());
  }

  function onDrop(event: DragEvent) {
    if (!stem) return;
    const file = pictureIn(event.dataTransfer?.files);
    if (!file) return;
    event.preventDefault();
    void attach(file);
  }

  function onDragOver(event: DragEvent) {
    if (stem && event.dataTransfer?.types.includes("Files")) event.preventDefault();
  }

  function onPicked(event: Event & { currentTarget: HTMLInputElement }) {
    void attach(event.currentTarget.files?.[0] ?? null);
    event.currentTarget.value = "";
  }

  function failureText(r: Row): string {
    const f = r.failure;
    if (!f) return "";
    return tCode(f.during === "generate" ? "generate.err" : "generate.saveErr", f.code, {
      detail: f.detail,
    });
  }

  function seconds(r: Row): number {
    return Math.max(0, Math.round((session.now - r.startedAt) / 1000));
  }

  /** What the wait is for, from what this row asked for besides the text. */
  function patience(r: Row): MessageKey {
    const { image, audio } = r.asked;
    if (r.kind === "stem") return "generate.patience.stem";
    if (r.kind === "word" && image) return audio ? "generate.patience.word" : "generate.patience.wordImage";
    return audio ? "generate.patience.phrase" : "generate.patience.text";
  }

  function status(r: Row): string {
    if (r.state === "generating") return t("generate.state.generating", { s: seconds(r) });
    if (r.rewriting) return t("generate.state.generating", { s: rewriteSeconds(r) });
    if (r.state === "ready" && r.failure?.during === "save") return t("generate.state.unsaved");
    if (r.flagged) return t("generate.state.flagged");
    if (r.noticed) return t("generate.state.corrected");
    return t(`generate.state.${r.state}` as MessageKey);
  }

  /** What the queue row says under the word: missing media, in short. */
  function shortGaps(r: Row): string {
    const kinds = new Set(r.notes.flatMap((n) => n.gaps.map((g) => g.kind)));
    return [...kinds]
      .map((kind) => t(r.kind === "stem" && kind === "image" ? "generate.short.stemImage" : `generate.short.${kind}`))
      .join(" · ");
  }

  /** What the model saw wrong with the line, in the UI language. */
  function issueTitle(r: Row, issue: InputIssue): string {
    if (issue.kind === "several" && r.kind === "sentence") return t("generate.issue.severalSentences");
    return t(`generate.issue.${issue.kind}` as MessageKey);
  }

  function onFieldKey(event: KeyboardEvent) {
    const send = compact ? !event.shiftKey : event.ctrlKey || event.metaKey;
    if (event.key === "Enter" && send && !event.isComposing) {
      event.preventDefault();
      submit();
    }
  }

  function inTextField(target: EventTarget | null): boolean {
    return target instanceof HTMLElement && !!target.closest("input, textarea, select, [contenteditable]");
  }

  function onKey(event: KeyboardEvent) {
    if (row?.editing) {
      const inEditor = event.target instanceof HTMLElement && !!event.target.closest(".editor");
      if (event.key === "Escape" && !event.isComposing) {
        event.preventDefault();
        session.cancelEdit(row);
        return;
      }
      if (inEditor && (event.ctrlKey || event.metaKey) && event.key === "Enter" && !event.isComposing) {
        event.preventDefault();
        void session.applyEdit(row);
        return;
      }
    }
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "s") {
      event.preventDefault();
      if (row) void session.save(row);
      return;
    }
    if (event.ctrlKey || event.metaKey || event.altKey || inTextField(event.target)) return;
    // The reader's words take their own keys; the card shortcuts wait for the preview.
    if (reading) return;
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      if (!session.rows.length) return;
      event.preventDefault();
      session.step(event.key === "ArrowDown" ? 1 : -1);
      queueList?.querySelector<HTMLElement>(`[data-id="${session.selectedId}"]`)?.focus();
    } else if (event.key === "r" && row) {
      session.regenerate(row);
    } else if (event.key === "Delete" && row && !row.busy) {
      session.remove(row);
    } else if (event.key === "e" && row?.saveable && !row.editing) {
      event.preventDefault();
      session.edit(row);
    } else if (event.key === "u" && row?.note?.can_undo) {
      void session.undo(row);
    } else if (event.key === "f" && fixable.length) {
      fixMath();
    }
  }
</script>

<svelte:window onkeydown={onKey} />

<!-- A failure Settings can fix links to the section that fixes it. -->
{#snippet goFix(code: string | undefined)}
  {@const section = code ? sectionFor(code) : null}
  {#if section}
    <a class="go" href="/settings/{section}" onclick={link}>
      {t("settings.open", { section: t(`settings.section.${section}`) })}
    </a>
  {/if}
{/snippet}

{#snippet mathList(errors: MathError[], fixable: boolean)}
  {#if errors.length}
    <div class="math-errors" role="alert">
      <p>{t("preview.mathErr")}</p>
      <ul>
        {#each errors as error, i (i)}
          <li><code>{error.tex}</code> — {error.message || t("preview.mathUnclosed")}</li>
        {/each}
      </ul>
      {#if fixable && row}
        <div class="fix">
          <button class="secondary small" onclick={() => fixMath()} disabled={row.busy}>
            {t("fix.submit")} <kbd class="hint">F</kbd>
          </button>
          <span class="note">{t("fix.hint")}</span>
        </div>
      {:else if !fixable}
        <p class="note">{t("fix.live")}</p>
      {/if}
    </div>
  {/if}
{/snippet}

<div class="work" class:editing={!!editing} class:live bind:clientWidth={width} bind:this={workEl}>
  <!-- A phone needs the room for the editor, and a live editor the whole
       width; nothing is generated meanwhile. -->
  {#if !(phone && editing) && !live}
  <Pane title={t("generate.input")} area="input">
    <form
      class="ask"
      onsubmit={(event) => {
        event.preventDefault();
        submit();
      }}
    >
      <div class="kinds" role="radiogroup" aria-label={t("generate.kind")}>
        {#each INPUTS as kind (kind)}
          {@const on = kind === "text" ? fromText : !fromText && session.kind === kind}
          <button
            type="button"
            role="radio"
            aria-checked={on}
            class:on
            disabled={(kind === "sentence" && session.monolingual) || (kind === "text" && !session.readingOffered)}
            aria-describedby={(kind === "sentence" && session.monolingual) || (kind === "text" && !session.readingOffered)
              ? "kind-note"
              : undefined}
            onclick={async () => {
              session.fromText = kind === "text";
              if (kind !== "text") session.kind = kind;
              if (kind !== "stem") {
                picture = null;
                pictureError = "";
              }
              await tick();
              if (kind === "text") {
                view = "text";
                if (picker.reading) void reader?.focus();
                else textInput?.focus();
              } else field?.focus();
            }}
          >
            {t(`generate.kind.${kind}`)}
          </button>
        {/each}
      </div>
      {#if session.monolingual}
        <p class="kind-note" id="kind-note">{t("generate.sentenceMonolingual")}</p>
      {:else if !session.readingOffered}
        <p class="kind-note" id="kind-note">{t("generate.textTarget")}</p>
      {/if}

      {#if fromText}
        <TextInput bind:this={textInput} onread={readText} />
      {:else}
      <label class="prompt" class:stem ondragover={onDragOver} ondrop={onDrop}>
        <span class="mark" aria-hidden="true">&gt;</span>
        {#if oneLine}
          <input
            bind:this={field}
            bind:value={input}
            onkeydown={onFieldKey}
            onpaste={onPaste}
            placeholder={session.kind === "stem" ? "" : t(`generate.placeholderPhone.${session.kind}`)}
            aria-label={t("generate.input")}
            autocomplete="off"
            spellcheck="false"
          />
        {:else}
          <textarea
            bind:this={field}
            bind:value={input}
            onkeydown={onFieldKey}
            onpaste={onPaste}
            placeholder={t(`generate.placeholder.${session.kind}`)}
            aria-label={t("generate.input")}
            class:stem
            spellcheck="false"
          ></textarea>
        {/if}
        {#if compact}
          <button class="send" type="submit" disabled={!lines} aria-label={t("generate.submit")}>
            <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true">
              <path d="M2 8h11M9 3.5 13.5 8 9 12.5" fill="none" stroke="currentColor" stroke-width="1.8" />
            </svg>
          </button>
        {/if}
      </label>
      {/if}

      {#if stem}
        <div class="attach">
          {#if picture}
            <div class="thumb">
              <img src={picture.url} alt={t("generate.picture.alt")} />
              <button
                type="button"
                class="x"
                aria-label={t("generate.picture.remove")}
                title={t("generate.picture.remove")}
                onclick={() => (picture = null)}
              >
                ✕
              </button>
            </div>
          {:else}
            <button
              type="button"
              class="secondary small"
              disabled={!canPicture}
              onclick={() => fileInput?.click()}
            >
              {t("generate.picture.add")}
            </button>
          {/if}
          <input
            bind:this={fileInput}
            type="file"
            accept="image/png,image/jpeg,image/webp"
            hidden
            onchange={onPicked}
          />
          {#if !canPicture}
            <span class="note off">
              {t("generate.picture.noVision")}
              <a class="go" href="/settings/models" onclick={link}>
                {t("settings.open", { section: t("settings.section.models") })}
              </a>
            </span>
          {:else if pictureError}
            <span class="note off" role="alert">{pictureError}</span>
          {/if}
        </div>

        <div class="types">
          <div class="chips" role="radiogroup" aria-label={t("generate.stemType")}>
            {#each ["auto", ...STEM_TYPES.filter((type) => type !== "procedure")] as type (type)}
              <button
                type="button"
                role="radio"
                aria-checked={session.stemType === type}
                class:on={session.stemType === type}
                onclick={() => (session.stemType = type as StemType | "auto")}
              >
                {type === "auto" ? t("generate.stemType.auto") : typeName(type)}
              </button>
            {/each}
          </div>
          {#if session.stemType === "auto"}<span class="note">{t("generate.stemTypeHint")}</span>{/if}
        </div>
      {/if}

      <!-- Pictures and audio off is a choice made in Settings → Models: nothing to say here. -->
      {#if stem && session.imageAvailable}
        <p class="note off">{t("generate.diagramHint")}</p>
      {/if}

      {#if stem}
        <div class="opts">
          <label title={t("generate.thinkingHint")}>
            {t("generate.thinking")}
            <select class="input thinking" bind:value={session.thinking}>
              <option value="auto">{t("generate.thinking.auto")}</option>
              {#each THINKING as level (level)}
                <option value={level}>{t(`generate.thinking.${level}`)}</option>
              {/each}
            </select>
          </label>
          <span class="note off">{t("generate.thinkingNote")}</span>
        </div>
      {/if}

      {#if !compact && !(fromText && picker.reading)}
        <div class="row">
          <button class="primary" type="submit" disabled={!lines}>
            {#if fromText}
              {t("reading.read")}
            {:else}
              {lines > 1 ? t("generate.submitN", { n: lines }) : t("generate.submit")}
            {/if}
            {#if !phone}<kbd class="hint">Ctrl ↵</kbd>{/if}
          </button>
          <span class="note">
            {#if fromText}
              {t("reading.readHint")}
            {:else}
              {t(stem ? "generate.stemHint" : "generate.lineHint")}
            {/if}
          </span>
        </div>
      {/if}

    </form>
  </Pane>
  {/if}

  {#if !live}
  <Pane title={t("generate.queue")} area="queue" fill>
    {#if session.rows.length}
      <ul class="queue" bind:this={queueList}>
        {#each session.rows as r (r.id)}
          <li class:removable={r.state === "saved"}>
            <button
              class="qi {r.state}"
              class:on={r.id === session.selectedId}
              class:unsaved={r.state === "ready" && r.failure?.during === "save"}
              class:flagged={r.noticed}
              data-id={r.id}
              aria-current={r.id === session.selectedId ? "true" : undefined}
              onclick={() => {
                session.select(r);
                view = "card";
              }}
            >
              <span class="glyph" aria-hidden="true">
                {#if r.state === "generating" || r.state === "saving"}
                  <span class="spin"></span>
                {:else if r.state === "saved"}✓{:else if r.state === "failed"}✗{:else if r.state === "queued"}○{:else}●{/if}
              </span>
              <span class="qw">{label(r)}</span>
              <span class="qs" class:busy={!!r.rewriting}>{status(r)}</span>
              {#if r.context}<span class="qc" title={r.context}>{r.context}</span>{/if}
              {#if r.state === "ready" || r.state === "saved"}
                {@const gaps = shortGaps(r)}
                {#if gaps}<span class="qn">{gaps}</span>{/if}
              {/if}
            </button>
            <!-- A saved row is in Anki already: one click takes it off the list. -->
            {#if r.state === "saved"}
              <button
                class="qx"
                class:on={r.id === session.selectedId}
                title={t("generate.removeFromList")}
                aria-label={`${t("generate.removeFromList")}: ${label(r)}`}
                onclick={() => session.remove(r)}>×</button
              >
            {/if}
          </li>
        {/each}
      </ul>
      <div class="qfoot">
        <span class="keys">{t("generate.queueKeys")}</span>
        <span class="qacts">
          {#if session.savedCount > 0}
            <button class="secondary small" onclick={() => session.clearSaved()}>
              {t("generate.clearSaved", { n: session.savedCount })}
            </button>
          {/if}
          {#if session.readyCount > 1}
            <button class="secondary small" onclick={() => session.saveAllReady()}>
              {t("generate.saveAll", { n: session.readyCount })}
            </button>
          {/if}
        </span>
      </div>
    {:else}
      <p class="empty">{t("generate.queueEmpty")}</p>
    {/if}
  </Pane>
  {/if}

  <Pane title={reading ? t("reading.title") : previewTitle()} area="preview" fill>
    {#if readingTabs}
      <div class="view segments" role="tablist" aria-label={t("reading.views")}>
        <button role="tab" aria-selected={reading} class:on={reading} onclick={() => (view = "text")}>
          {t("reading.tab")}
        </button>
        <button role="tab" aria-selected={!reading} class:on={!reading} onclick={() => (view = "card")}>
          {t("generate.preview")}
        </button>
      </div>
    {/if}
    {#if reading}
      <Reader bind:this={reader} keys={!phone} sentenceCards={!session.monolingual} ongenerate={generateFromText} />
    {:else}
    <div class="stage" class:split={live}>
      {#if !row}
        <p class="empty">{t("generate.previewEmpty")}</p>
      {:else if row.state === "queued"}
        <p class="note">{t("generate.waiting")}</p>
      {:else if row.state === "generating"}
        <div class="working" role="status">
          <p class="mono">{t("generate.generating", { text: label(row), s: seconds(row) })}</p>
          <p class="note">{t(patience(row))}</p>
        </div>
      {:else if row.state === "failed"}
        <p class="error" role="alert">{failureText(row)} {@render goFix(row.failure?.code)}</p>
      {:else if editing && live}
        {#if tabbed}
          <div class="tabs segments" role="tablist">
            {#each TABS as tab (tab)}
              <button
                role="tab"
                aria-selected={liveTab === tab}
                class:on={liveTab === tab}
                onclick={() => (liveTab = tab)}
              >
                {t(`edit.tab.${tab}`)}
              </button>
            {/each}
          </div>
        {/if}
        <div class="col" hidden={tabbed && liveTab !== "form"}>
          <FieldEditor {editing} />
        </div>
        <div class="col" hidden={tabbed && liveTab !== "preview"}>
          {#if editing.liveFailure}
            <p class="note paused" role="status">
              {t("edit.livePaused", { error: editErrorText(editing.note.form, editing.liveFailure) })}
            </p>
          {/if}
          {@render mathList(liveMath, false)}
          <CardPreview
            note={editing.note}
            cards={editing.live ?? editing.note.cards}
            bind:back={liveBack}
            onmath={(errors) => (liveMath = errors)}
          />
        </div>
      {:else if editing}
        <FieldEditor {editing} />
      {:else if note}
        {#if row.notes.length > 1}
          <div class="pos" role="radiogroup" aria-label={t("generate.pos")}>
            {#each row.notes as n, i (n.id)}
              <button role="radio" aria-checked={row.pick === i} class:on={row.pick === i} onclick={() => (row.pick = i)}>
                {n.variant}
              </button>
            {/each}
          </div>
        {/if}
        {#if row.noticed}
          <div class="issues" role="status">
            <ul>
              {#each row.issues as issue, i (i)}
                <li>
                  <strong>{issueTitle(row, issue)}</strong>
                  {#if issue.note}<span class="why">{issue.note}</span>{/if}
                  {#if issue.parts.length}
                    <ol class="parts">
                      {#each issue.parts as part, j (j)}<li>{part}</li>{/each}
                    </ol>
                  {/if}
                  {#if issue.kind === "corrected"}
                    <span class="made">{t("generate.issue.madeAs", { text: issue.correction ?? "", typed: row.text })}</span>
                    {#if !row.asTyped}
                      <!-- Already asked for as typed: asking again would loop. -->
                      <button class="secondary small" onclick={() => session.replaceLine(row, [row.text], true)}>
                        {t("generate.issue.useTyped", { text: row.text })}
                      </button>
                    {/if}
                  {:else if issue.correction}
                    <button class="secondary small" onclick={() => session.replaceLine(row, [issue.correction!])}>
                      {t("generate.issue.use", { text: issue.correction })}
                    </button>
                  {:else if issue.parts.length}
                    <button class="secondary small" onclick={() => session.replaceLine(row, issue.parts)}>
                      {t("generate.issue.split", { n: issue.parts.length })}
                    </button>
                  {/if}
                </li>
              {/each}
            </ul>
            <p class="keep">
              <span class="note">
                {#if row.flagged}{t("generate.issue.asTyped")}{/if}
              </span>
              <button class="secondary small" onclick={() => session.keepAsIs(row)}>{t("generate.issue.keep")}</button>
            </p>
          </div>
        {/if}
        {#if note.gaps.length}
          <ul class="gaps">
            {#each note.gaps as gap, i (i)}
              <li>{gapText(gap)} {@render goFix(gap.reason)}</li>
            {/each}
          </ul>
        {/if}
        {#if row.rewriting}
          <p class="mono busy" role="status">
            {t(row.fixing ? "fix.working" : "rewrite.working", { s: rewriteSeconds(row) })}
          </p>
        {/if}
        {#if math.id === note.id && !row.rewriting}{@render mathList(math.errors, row.saveable)}{/if}
        <div class="framed" class:dim={!!row.rewriting}>
          <CardPreview {note} onmath={(errors) => (math = { id: note.id, errors })} />
        </div>
      {/if}
    </div>

    {#if row && note?.kind === "stem" && !editing && (row.saveable || row.rewriting)}
      <form
        class="rewrite"
        onsubmit={(event) => {
          event.preventDefault();
          void submitRewrite();
        }}
      >
        <input
          class="input ask-ai"
          bind:value={instruction}
          aria-label={t("rewrite.label")}
          placeholder={t("rewrite.placeholder")}
          maxlength="500"
          disabled={row.busy}
          autocomplete="off"
        />
        <select class="input" bind:value={rewriteType} aria-label={t("rewrite.type")} disabled={row.busy}>
          <option value="">{t("rewrite.sameType")}</option>
          {#each STEM_TYPES.filter((type) => type !== note.variant) as type (type)}
            <option value={type}>{t("rewrite.asType", { type: typeName(type) })}</option>
          {/each}
        </select>
        <button class="secondary" type="submit" disabled={row.busy || (!instruction.trim() && !rewriteType)}>
          {t("rewrite.submit")} <kbd class="hint">↵</kbd>
        </button>
        <span class="note">{t("rewrite.hint")}</span>
      </form>
    {/if}

    {#if row && editing}
      <div class="actions">
        <p class="note" role="status">
          {editing.applying ? t("edit.applying") : t("edit.where", { deck: editing.note.deck })}
        </p>
        <div class="buttons">
          <button class="primary" onclick={() => session.applyEdit(row)} disabled={editing.applying}>
            {editing.applying ? t("edit.applyingShort") : t("edit.apply")}
            <kbd class="hint">Ctrl ↵</kbd>
          </button>
          <button class="secondary" onclick={() => session.cancelEdit(row)} disabled={editing.applying}>
            {t("edit.cancel")} <kbd class="hint">Esc</kbd>
          </button>
        </div>
      </div>
    {:else if row && (row.saveable || row.state === "saving" || row.state === "failed")}
      <div class="actions">
        {#if row.changeFailure}
          <p class="error" role="alert">{changeFailureText(row)} {@render goFix(row.changeFailure.code)}</p>
        {:else if row.failure && row.state !== "failed"}
          <p class="error" role="alert">{failureText(row)} {@render goFix(row.failure.code)}</p>
        {:else if row.state === "saved" && row.saved}
          <p class="note" role="status">
            <span class="ok" aria-hidden="true">✓</span>
            {t("generate.saved", { deck: row.saved.deck })}
            {syncText(row.saved)}
          </p>
        {:else if note}
          <p class="note">{t("generate.where", { deck: note.deck })}</p>
        {/if}
        <div class="buttons">
          {#if row.state !== "failed"}
            <button
              class={row.state === "saved" ? "secondary" : "primary"}
              onclick={() => session.save(row)}
              disabled={!row.saveable || !!row.rewriting || row.undoing}
            >
              {row.state === "saving"
                ? t("generate.saving")
                : row.state === "saved"
                  ? t("generate.saveAgain")
                  : t("generate.save")}
              <kbd class="hint">Ctrl S</kbd>
            </button>
          {/if}
          <button
            class={row.state === "failed" ? "primary" : "secondary"}
            onclick={() => session.regenerate(row)}
            disabled={row.busy}
          >
            {t("generate.regen")} <kbd class="hint">R</kbd>
          </button>
          {#if row.state !== "failed"}
            <button class="secondary" onclick={() => session.edit(row)} disabled={!row.saveable || row.busy}>
              {t("edit.open")} <kbd class="hint">E</kbd>
            </button>
          {/if}
          {#if note?.can_undo}
            <button class="secondary" onclick={() => session.undo(row)} disabled={row.busy}>
              {t("undo")} <kbd class="hint">U</kbd>
            </button>
          {/if}
          <button class="secondary" onclick={() => session.remove(row)} disabled={row.busy}>
            {row.state === "saved" ? t("generate.removeFromList") : t("generate.discard")}
            <kbd class="hint">Del</kbd>
          </button>
        </div>
      </div>
    {/if}
    {/if}
  </Pane>
</div>

<style>
  .work {
    display: grid;
    gap: var(--gap);
    height: 100%;
    padding: 2px 10px 10px;
    grid-template-columns: 360px minmax(0, 1fr);
    grid-template-rows: auto minmax(0, 1fr);
    grid-template-areas:
      "input preview"
      "queue preview";
  }

  .ask {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .kinds {
    display: flex;
    flex-wrap: wrap;
    gap: 2px;
    padding: 3px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }

  /* Widths follow the labels, so a longer one ("文本取词") stays on one line. */
  .kinds button {
    flex: 1 1 auto;
    min-height: 36px;
    white-space: nowrap;
    padding: 0 6px;
    border: 0;
    border-radius: 6px;
    background: none;
    color: var(--muted);
    cursor: pointer;
  }

  .kinds button:hover:not(:disabled) {
    color: var(--fg);
  }

  .kinds button:disabled {
    cursor: not-allowed;
    opacity: 0.5;
  }

  .kind-note {
    margin: -4px 0 0;
    font-size: 13px;
    color: var(--muted);
  }

  .kinds button.on {
    background: var(--sel);
    color: var(--fg);
  }

  .prompt {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }

  .prompt:focus-within {
    border-color: var(--accent);
  }

  .mark {
    font-family: var(--mono);
    color: var(--accent);
    line-height: 1.6;
  }

  textarea,
  .prompt input {
    flex: 1;
    min-width: 0;
    padding: 0;
    border: 0;
    background: none;
    outline: none;
    font-family: var(--mono);
    line-height: 1.6;
  }

  textarea {
    min-height: 84px;
    max-height: 30vh;
    resize: vertical;
  }

  textarea.stem {
    min-height: 200px;
    max-height: 50vh;
  }

  .prompt.stem {
    align-items: flex-start;
  }

  .attach {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 12px;
  }

  .thumb {
    position: relative;
    display: inline-block;
  }

  .thumb img {
    display: block;
    max-width: 200px;
    max-height: 120px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: #fff;
  }

  .thumb .x {
    position: absolute;
    top: -8px;
    right: -8px;
    display: grid;
    place-items: center;
    width: 24px;
    height: 24px;
    padding: 0;
    border: 1px solid var(--border);
    border-radius: 50%;
    background: var(--outer);
    color: var(--fg);
    font-size: 11px;
    cursor: pointer;
  }

  textarea::placeholder,
  .prompt input::placeholder {
    color: var(--muted);
  }

  .send {
    display: grid;
    place-items: center;
    width: 44px;
    height: 44px;
    margin: -10px -8px -10px 0;
    border: 0;
    border-radius: 8px;
    background: var(--accent);
    color: var(--on-accent);
    cursor: pointer;
  }

  .send:disabled {
    background: var(--border);
    color: var(--muted);
    cursor: not-allowed;
  }

  .prompt:has(.send) {
    align-items: center;
  }

  .opts {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 0 16px;
  }

  .opts label {
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 36px;
    color: var(--muted);
    cursor: pointer;
  }

  .opts .thinking {
    width: auto;
    min-height: 36px;
    padding: 5px 10px;
    color: var(--fg);
  }

  .note.off {
    margin: 0;
  }

  .row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }

  .row .note {
    margin: 0;
  }

  .primary:disabled,
  .secondary:disabled {
    opacity: 0.55;
    cursor: not-allowed;
  }

  /* Queue */
  .queue {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    margin: 0 -8px;
    padding: 0 8px;
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .qi {
    display: grid;
    grid-template-columns: 18px minmax(0, 1fr) auto;
    grid-template-areas:
      "g w s"
      ". c c"
      ". n n";
    align-items: center;
    gap: 0 8px;
    width: 100%;
    min-height: 36px;
    padding: 6px 8px;
    border: 0;
    border-radius: 6px;
    background: none;
    text-align: left;
    cursor: pointer;
  }

  .qi:hover {
    background: var(--outer);
  }

  .qi.on {
    background: var(--sel);
  }

  .glyph {
    grid-area: g;
    display: grid;
    place-items: center;
    font-family: var(--mono);
    font-size: 12px;
    color: var(--muted);
  }

  .qi.ready .glyph {
    color: var(--accent);
  }

  .qi.saved .glyph {
    color: var(--ok);
  }

  .qi.failed .glyph,
  .qi.unsaved .glyph {
    color: var(--err);
  }

  .qw {
    grid-area: w;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .qs {
    grid-area: s;
    font-family: var(--mono);
    font-size: 12px;
    color: var(--muted);
  }

  .qi.generating .qs,
  .qi.saving .qs {
    color: var(--warn);
  }

  .qi.failed .qs,
  .qi.unsaved .qs {
    color: var(--err);
  }

  .qc {
    grid-area: c;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 13px;
    color: var(--muted);
  }

  .qn {
    grid-area: n;
    font-size: 13px;
    color: var(--muted);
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

  .qfoot {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    margin-top: 10px;
  }

  .qacts {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  /* A saved row's remove button: over its status, shown on hover or focus
     (always on touch screens, where the ✓ still says it's saved). */
  .queue li.removable {
    position: relative;
  }

  .qx {
    position: absolute;
    top: 4px;
    right: 4px;
    display: none;
    place-items: center;
    width: 28px;
    height: 28px;
    padding: 0;
    border: 0;
    border-radius: 6px;
    background: var(--outer);
    color: var(--muted);
    font-size: 16px;
    line-height: 1;
    cursor: pointer;
  }

  .qx.on {
    background: var(--sel);
  }

  .qx:hover {
    color: var(--err);
  }

  .queue li.removable:hover .qx,
  .qx:focus-visible {
    display: grid;
  }

  .queue li.removable:hover .qs,
  .queue li.removable:has(.qx:focus-visible) .qs {
    visibility: hidden;
  }

  @media (hover: none) {
    .qx {
      display: grid;
    }

    .queue li.removable .qs {
      visibility: hidden;
    }
  }

  .keys {
    font-family: var(--mono);
    font-size: 12px;
    color: var(--muted);
  }

  .small {
    min-height: 36px;
    padding: 0 12px;
    font-size: 14px;
  }

  /* Preview */
  .stage {
    flex: 1;
    min-height: 0;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 12px;
    margin: 0 -8px;
    padding: 2px 8px 8px;
  }

  .stage p {
    margin: 0;
  }

  .mono {
    font-family: var(--mono);
    font-size: 13px;
  }

  .working .mono {
    color: var(--warn);
  }

  .working .note {
    margin-top: 4px;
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

  /* Problems with the line: same frame as missing media, with actions. */
  .issues {
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-left: 3px solid var(--warn);
    border-radius: 6px;
    background: var(--outer);
    font-size: 14px;
  }

  .issues > ul {
    margin: 0;
    padding: 0;
    list-style: none;
  }

  .issues > ul > li {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: 4px 8px;
  }

  .issues > ul > li + li {
    margin-top: 8px;
  }

  .issues .why {
    color: var(--muted);
  }

  .issues .made {
    flex-basis: 100%;
  }

  .issues .parts {
    flex-basis: 100%;
    margin: 2px 0;
    padding-left: 22px;
    font-family: var(--mono);
    font-size: 13px;
  }

  .issues .keep {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 6px 12px;
    margin: 10px 0 0;
  }

  .qi.flagged .qs {
    color: var(--warn);
  }

  .actions {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px 16px;
    padding-top: 12px;
    margin-top: 4px;
    border-top: 1px solid var(--border);
  }

  .actions p {
    flex: 1 1 260px;
    margin: 0;
  }

  .buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-left: auto;
  }

  .ok {
    color: var(--ok);
    font-family: var(--mono);
  }

  .error {
    color: var(--err);
  }

  /* STEM */
  .types {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .chips {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }

  .chips button {
    min-height: 36px;
    padding: 0 10px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--outer);
    color: var(--muted);
    font-size: 14px;
    cursor: pointer;
  }

  .chips button:hover {
    color: var(--fg);
  }

  .chips button.on {
    border-color: var(--accent);
    background: var(--sel);
    color: var(--fg);
  }

  .busy,
  .qs.busy {
    color: var(--warn);
  }

  .dim {
    opacity: 0.5;
    transition: opacity 0.2s;
  }

  .math-errors {
    padding: 10px 12px;
    border: 1px solid var(--border);
    border-left: 3px solid var(--err);
    border-radius: 6px;
    background: var(--outer);
    font-size: 14px;
  }

  .math-errors p {
    margin: 0;
  }

  .math-errors ul {
    margin: 6px 0 0;
    padding-left: 18px;
  }

  .math-errors code {
    font-family: var(--mono);
    font-size: 13px;
    overflow-wrap: anywhere;
  }

  .go {
    color: var(--accent);
    white-space: nowrap;
  }

  .math-errors > .note {
    margin-top: 8px;
  }

  .fix {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px 12px;
    margin-top: 10px;
  }

  .rewrite {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    padding-top: 12px;
    margin-top: 4px;
    border-top: 1px solid var(--border);
  }

  .rewrite .ask-ai {
    flex: 1 1 240px;
    width: auto;
  }

  .rewrite select {
    width: auto;
  }

  .rewrite .note {
    flex-basis: 100%;
  }

  .rewrite + .actions {
    margin-top: 0;
    border-top: 0;
  }

  /* A live edit: the form and the card side by side, each scrolling. */
  .work.live {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: minmax(0, 1fr);
    grid-template-areas: "preview";
  }

  .stage.split {
    display: grid;
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    grid-template-rows: minmax(0, 1fr);
    gap: 16px;
    overflow: hidden;
  }

  .stage.split:has(.tabs) {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: auto minmax(0, 1fr);
  }

  .col {
    display: flex;
    flex-direction: column;
    gap: 10px;
    min-height: 0;
    overflow-y: auto;
    margin: 0 -4px;
    padding: 2px 4px 8px;
  }

  .col[hidden] {
    display: none;
  }

  .paused {
    color: var(--warn);
  }

  .view {
    align-self: flex-start;
    margin: -4px 0 12px;
  }

  .segments {
    display: inline-flex;
    justify-self: start;
    gap: 4px;
    padding: 3px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }

  .segments button {
    min-height: 36px;
    padding: 0 14px;
    border: 0;
    border-radius: 6px;
    background: none;
    cursor: pointer;
  }

  .segments button.on {
    background: var(--sel);
  }

  @media (prefers-reduced-motion: reduce) {
    .spin {
      animation: none;
    }
  }

  @container app (max-width: 1000px) {
    .work {
      grid-template-columns: 250px minmax(0, 1fr);
      grid-template-areas:
        "input input"
        "queue preview";
    }

    textarea {
      min-height: 60px;
    }
  }

  @container app (max-width: 600px) {
    .work {
      padding: 0 8px 8px;
      gap: 8px;
      grid-template-columns: minmax(0, 1fr);
      /* The page scrolls as a whole and the preview is as tall as the card,
       * so it reads top to bottom: card, Save, then the input for the next
       * one. Squeezed into one screen, the card got ~250px and scrolled
       * inside itself. Panes have min-height: 0, so "auto" rows would still
       * shrink to the screen; max-content rows don't. */
      grid-template-rows: repeat(3, max-content);
      grid-template-areas: "queue" "preview" "input";
      overflow-y: auto;
    }

    .stage,
    .stage.split,
    .col {
      flex: none;
      overflow: visible;
    }

    .stage.split:has(.tabs) {
      grid-template-rows: auto auto;
    }

    textarea.stem {
      min-height: 120px;
    }

    .queue {
      flex-direction: row;
      overflow-x: auto;
      overflow-y: hidden;
      gap: 6px;
    }

    .queue li {
      flex: none;
    }

    .qi {
      grid-template-columns: auto auto;
      grid-template-areas: "g w";
      min-height: 36px;
      border: 1px solid var(--border);
    }

    .qi.on {
      border-color: var(--accent);
    }

    .qs,
    .qc,
    .qn,
    .qfoot .keys {
      display: none;
    }

    .qfoot:not(:has(button)) {
      display: none;
    }

    .work.editing {
      grid-template-rows: repeat(2, max-content);
      grid-template-areas: "queue" "preview";
    }

    .hint {
      display: none;
    }

    .buttons {
      width: 100%;
    }

    .buttons button {
      flex: 1;
    }
  }
</style>
