<script lang="ts">
  import { tick } from "svelte";

  import CardPreview from "../components/CardPreview.svelte";
  import FieldEditor from "../components/FieldEditor.svelte";
  import Pane from "../components/Pane.svelte";
  import PhotoPick from "../components/PhotoPick.svelte";
  import PhotoView from "../components/PhotoView.svelte";
  import PhotoSentences from "../components/PhotoSentences.svelte";
  import Reader from "../components/Reader.svelte";
  import SenseChooser from "../components/SenseChooser.svelte";
  import TextInput from "../components/TextInput.svelte";
  import {
    KINDS,
    STEM_TYPES,
    THINKING,
    type InputIssue,
    type MathError,
    type SavedNote,
    type StemType,
  } from "../lib/api";
  import { editErrorText } from "../lib/editText";
  import { refusedPhoto, session, type Row } from "../lib/generate.svelte";
  import { Drafts } from "../lib/drafts.svelte";
  import { sentencePhoto, stemPhoto } from "../lib/photo.svelte";
  import { picker } from "../lib/picker.svelte";
  import { pictureIn } from "../lib/picture";
  import { t, tCode, type MessageKey } from "../lib/i18n.svelte";
  import { composing } from "../lib/keys";
  import { gapText, syncText } from "../lib/messages";
  import { link } from "../lib/router.svelte";
  import { sectionFor } from "../lib/settings";

  void session.load();

  const drafts = new Drafts();
  /** What is typed in the input for the chosen kind (STEM keeps its own). */
  const input = $derived(drafts.get(session.kind));
  let width = $state(1200);
  let field = $state<HTMLTextAreaElement | HTMLInputElement>();
  let queueList = $state<HTMLUListElement>();
  let workEl = $state<HTMLDivElement>();
  let textInput = $state<ReturnType<typeof TextInput>>();
  let reader = $state<ReturnType<typeof Reader>>();
  /** Text input: the big pane shows the text to mark, or a card's preview. */
  let view = $state<"text" | "card">("text");

  /**
   * A touch screen first (phone, tablet; not a laptop that also has one):
   * focusing a text box there opens the keyboard over half the page.
   */
  const touchFirst = typeof matchMedia === "function" && matchMedia("(pointer: coarse)").matches;

  /** Matches the CSS container query: a phone gets a single-line input. */
  const phone = $derived(width <= 600);
  const fromText = $derived(session.fromText);
  const stem = $derived(!fromText && session.kind === "stem");
  const sentenceInput = $derived(!fromText && session.kind === "sentence");
  /** Sentence from a photo: it takes the text box's place, and Generate makes the ticked sentences. */
  const fromPhoto = $derived(sentenceInput && sentencePhoto.active);
  /**
   * A word, phrase or sentence: one at a time, one card per Enter. Lists of
   * them are the CLI's (`batch --file words.txt`); here a line break can't
   * be typed, and a pasted one becomes a space (a sentence copied from a
   * PDF breaks mid-line).
   */
  const single = $derived(!stem && !fromText);
  /** One line to type in; a sentence, STEM and a text keep a box that wraps. */
  const compact = $derived(phone && single && session.kind !== "sentence");
  /**
   * Enter generates, as in a chat box. A STEM question may run to several
   * lines: Shift+Enter is a new line, and on a phone Enter is one (as in
   * phone chat apps) and the button generates. Ctrl+Enter generates
   * everywhere.
   */
  const enterSends = $derived(!stem || !phone);
  const lines = $derived(
    fromText
      ? Number(!!picker.text.trim())
      : stem
        ? input.trim() || stemPhoto.picture
          ? 1
          : 0
        : fromPhoto
          ? sentencePhoto.count
          : Number(!!input.trim()),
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
  // With no card to show (the list emptied), the reader comes back.
  const reading = $derived(fromText && picker.reading && (view === "text" || !row) && !editing);
  /** Text input with no text in the reader, and no card asked for from the list. */
  const waitingText = $derived(fromText && !picker.reading && (view === "text" || !row));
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

  /** A phone scrolls the whole page, top bar included (App.svelte): back to its top. */
  function toTop() {
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
  }

  function submit() {
    let added = false;
    if (fromText) {
      readText();
      return;
    } else if (stem) {
      added = session.addStem(input, stemPhoto.picture ?? undefined);
      if (added) {
        drafts.stem = "";
        stemPhoto.clear();
      }
    } else if (fromPhoto) {
      // What was typed stays for when the photo is removed; the photo goes
      // once the cards made from it are saved.
      added = session.add(sentencePhoto.takeChecked().join("\n"), sentencePhoto.source) > 0;
    } else {
      added = session.add(input) > 0;
      if (added) drafts.language = "";
    }
    if (added && phone) {
      // The page scrolls on a phone: close the keyboard and go back to the
      // top, where the session strip shows the new card's progress.
      field?.blur();
      toTop();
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
    const added = session.addPicks(picker.queue(!session.monolingual), picker.source);
    if (!added) return;
    picker.sent();
    if (phone) {
      toTop();
    } else {
      void reader?.focus();
    }
  }

  /** Sentence: read the photo; its sentences take the text box's place, to tick. */
  function takeSentences(file: File) {
    void sentencePhoto.take(file);
  }

  /** STEM: the photo goes with the question, beside what's typed. */
  function takeStem(file: File) {
    void stemPhoto.take(file);
  }

  /**
   * A STEM photo the model turned down: back to the input with its question
   * and the reason, to say which question or retake it.
   */
  async function backToPhoto(r: Row) {
    const back = session.takeBack(r);
    if (!back) return;
    session.fromText = false;
    session.kind = "stem";
    drafts.stem = back.text;
    stemPhoto.refused(back.picture, back.failure);
    await tick();
    // The reason sits by the photo: a keyboard would cover it.
    if (!touchFirst) field?.focus();
    if (phone) {
      const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
      field?.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" });
    }
  }

  /** A picture pasted or dropped: STEM attaches it, Sentence reads it. True if there was one. */
  function pictureFrom(event: Event, files: FileList | undefined | null): boolean {
    if (!stem && !sentenceInput) return false;
    const file = pictureIn(files);
    if (!file) return false;
    event.preventDefault();
    if (!canPicture) return true;
    if (stem) takeStem(file);
    else takeSentences(file);
    return true;
  }

  /** Ctrl+V with a picture on the clipboard attaches it; text pastes as usual. */
  function onPaste(event: ClipboardEvent) {
    if (pictureFrom(event, event.clipboardData?.files)) return;
    if (single) pasteOneLine(event);
  }

  /** One item at a time: a pasted line break becomes a space. */
  function pasteOneLine(event: ClipboardEvent) {
    const text = event.clipboardData?.getData("text/plain") ?? "";
    if (!/[\r\n]/.test(text) || !field) return;
    event.preventDefault();
    const joined = text.trim().replace(/\s*[\r\n]+\s*/g, " ");
    const start = field.selectionStart ?? input.length;
    const end = field.selectionEnd ?? input.length;
    drafts.set(session.kind, input.slice(0, start) + joined + input.slice(end));
    void tick().then(() => field?.setSelectionRange(start + joined.length, start + joined.length));
  }

  function onDrop(event: DragEvent) {
    pictureFrom(event, event.dataTransfer?.files);
  }

  function onDragOver(event: DragEvent) {
    if ((stem || sentenceInput) && event.dataTransfer?.types.includes("Files")) event.preventDefault();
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
    if (r.state === "listing") return t("generate.state.listing", { s: seconds(r) });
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
    if (event.key !== "Enter" || composing(event)) return;
    const send = event.ctrlKey || event.metaKey || (enterSends && !event.shiftKey);
    // One item at a time: Shift+Enter makes no second line either.
    if (send || single) event.preventDefault();
    if (send) submit();
  }

  function inTextField(target: EventTarget | null): boolean {
    return target instanceof HTMLElement && !!target.closest("input, textarea, select, [contenteditable]");
  }

  /** "Discard all" asks once more when cards made and not saved would go; a few seconds, then it forgets. */
  let sure = $state(false);
  let sureTimer: ReturnType<typeof setTimeout> | undefined;
  function discardAll() {
    clearTimeout(sureTimer);
    if (session.unsavedCount && !sure) {
      sure = true;
      sureTimer = setTimeout(() => (sure = false), 4000);
      return;
    }
    sure = false;
    session.discardAll();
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
    } else if (event.key === "Delete" && row?.cancellable) {
      session.cancel(row);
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

<!-- Where a saved row went: the one shown (STEM stays), or the one that just left the list. -->
{#snippet savedLine(r: Row, saved: SavedNote)}
  <p class="note" role="status">
    <span class="ok" aria-hidden="true">✓</span>
    {t("generate.saved", { text: label(r), deck: saved.deck })}
    {syncText(saved)}
  </p>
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

<!-- A card's other actions. On a phone they are icons beside Save, so Save
     and its alternatives stay one row in every language; the name is the
     button's label and tooltip. Saved: "Remove from list" is an ✕, not the
     bin, since the note stays in Anki. -->
{#snippet action(name: string, key: string, icon: "discard" | "remove" | "regen" | "edit" | "undo", onclick: () => void, disabled: boolean)}
  {#if phone}
    <button class="secondary icon" {onclick} {disabled} aria-label={name} title={name}>
      <svg viewBox="0 0 24 24" width="20" height="20" aria-hidden="true">
        <g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">
          {#if icon === "discard"}
            <path d="M4 6.5h16M9.5 6.5V4.5h5v2M6 6.5l1 13a1.5 1.5 0 0 0 1.5 1.5h7a1.5 1.5 0 0 0 1.5-1.5l1-13M10 10.5v6.5M14 10.5v6.5" />
          {:else if icon === "remove"}
            <path d="M6.5 6.5l11 11M17.5 6.5l-11 11" />
          {:else if icon === "regen"}
            <path d="M20 4.5V10h-5.5M19.5 14.5a8 8 0 1 1-1.9-8.3L20 10" />
          {:else if icon === "edit"}
            <path d="M15.5 4.5a2.1 2.1 0 0 1 3 3L8 18l-4 1 1-4Z" />
          {:else}
            <path d="M4 4.5V10h5.5M4.5 14.5a8 8 0 1 0 1.9-8.3L4 10" />
          {/if}
        </g>
      </svg>
    </button>
  {:else}
    <button class="secondary" {onclick} {disabled}>{name} <kbd class="hint">{key}</kbd></button>
  {/if}
{/snippet}

<!-- What follows the card: Rewrite with AI, then the actions. In the card's
     column, right under it, and stuck to the pane's foot when the card is
     longer than the pane; a live edit has both columns above it. -->
{#snippet cardFoot()}
  <div class="foot" class:wide={live}>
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
          {@render savedLine(row, row.saved)}
        {:else if session.lastSaved}
          {@render savedLine(session.lastSaved.row, session.lastSaved.saved)}
        {:else if note}
          <p class="note">{t("generate.where", { deck: note.deck })}</p>
        {/if}
        <div class="buttons">
          <!-- The way on comes first (Save, or Regenerate for a failed row); Discard
               beside it, since whether to keep a card is decided looking at it. -->
          {#if row.state === "failed" && refusedPhoto(row)}
            <!-- The same photo would be turned down again: back to it, to say which question or retake it. -->
            <button class="primary" onclick={() => backToPhoto(row)}>{t("generate.backToPhoto")}</button>
            <button class="secondary" onclick={() => session.remove(row)} disabled={row.busy}>
              {t("generate.discard")} <kbd class="hint">Del</kbd>
            </button>
          {:else if row.state === "failed"}
            <button class="primary" onclick={() => session.regenerate(row)} disabled={row.busy}>
              {t("generate.regen")} <kbd class="hint">R</kbd>
            </button>
            <button class="secondary" onclick={() => session.remove(row)} disabled={row.busy}>
              {t("generate.discard")} <kbd class="hint">Del</kbd>
            </button>
          {:else}
            <!-- A saved word, phrase or sentence is done: changed (Edit), it's saved again. -->
            {#if row.state !== "saved" || row.kind === "stem"}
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
            {@render action(
              row.state === "saved" ? t("generate.removeFromList") : t("generate.discard"),
              "Del",
              row.state === "saved" ? "remove" : "discard",
              () => session.remove(row),
              row.busy,
            )}
            {#if row.remakeable}
              {@render action(t("generate.regen"), "R", "regen", () => session.regenerate(row), row.busy)}
            {/if}
            {@render action(t("edit.open"), "E", "edit", () => session.edit(row), !row.saveable || row.busy)}
          {/if}
          {#if note?.can_undo}
            {@render action(t("undo"), "U", "undo", () => session.undo(row), row.busy)}
          {/if}
        </div>
      </div>
    {:else if row && row.state === "choosing"}
      <div class="actions">
        <div class="buttons">
          <button class="primary" onclick={() => session.choose(row)} disabled={!row.choices?.some((c) => c.on)}>
            {t("senses.make")}
          </button>
          {#if row.notes.length}
            <button class="secondary" onclick={() => session.keepCard(row)}>{t("senses.keep")}</button>
          {:else}
            <button class="secondary" onclick={() => session.cancel(row)}>
              {t("edit.cancel")} <kbd class="hint">Del</kbd>
            </button>
          {/if}
        </div>
      </div>
    {:else if row && row.cancellable}
      <div class="actions">
        <div class="buttons">
          <button class="secondary" onclick={() => session.cancel(row)}>
            {t("edit.cancel")} <kbd class="hint">Del</kbd>
          </button>
        </div>
      </div>
    {/if}
  </div>
{/snippet}

{#snippet queueRow(r: Row)}
  <li>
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
        {#if r.state === "generating" || r.state === "listing" || r.state === "saving"}
          <span class="spin"></span>
        {:else if r.state === "saved"}✓{:else if r.state === "failed"}✗{:else if r.state === "queued"}○{:else if r.state === "choosing"}◇{:else}●{/if}
      </span>
      <span class="qw">{label(r)}</span>
      {#if r.state === "saved" && r.saved}
        <!-- A saved row: where it went, under the word, which says more than "Saved" again. -->
        <span class="qc">{r.saved.deck}</span>
      {:else}
        <span class="qs" class:busy={!!r.rewriting}>{status(r)}</span>
        {#if r.context}<span class="qc" title={r.context}>{r.context}</span>{/if}
      {/if}
      {#if r.state === "ready"}
        {@const gaps = shortGaps(r)}
        {#if gaps}<span class="qn">{gaps}</span>{/if}
      {/if}
    </button>
  </li>
{/snippet}

{#snippet queueBody()}
  {#if session.rows.length}
    <ul class="queue" bind:this={queueList}>
      {#each session.waitingRows as r (r.id)}{@render queueRow(r)}{/each}
      {#if session.savedRows.length}
        <!-- The saved rows, in Anki: one line, folded, so the list stays about what still waits. -->
        <li class="fold" class:alone={!session.waitingRows.length}>
          <button
            type="button"
            class="fold-toggle"
            aria-expanded={session.savedOpen}
            onclick={() => (session.savedOpen = !session.savedOpen)}
          >
            <span class="caret" aria-hidden="true">{session.savedOpen ? "▾" : "▸"}</span>
            <span class="ok" aria-hidden="true">✓</span>
            <span class="fold-label">{t("generate.savedGroup", { n: session.savedRows.length })}</span>
            <span class="fold-chip" aria-hidden="true">{session.savedRows.length}</span>
          </button>
          <button type="button" class="link fold-clear" onclick={() => session.clearSaved()}>
            {t("generate.clearSaved")}
          </button>
        </li>
        {#if session.savedOpen}
          {#each session.savedRows as r (r.id)}{@render queueRow(r)}{/each}
        {/if}
      {/if}
    </ul>
    <div class="qfoot">
      <span class="keys">{t("generate.queueKeys")}</span>
      {#if session.readyCount > 1 || session.discardable > 1}
        <span class="bulk">
          {#if session.readyCount > 1}
            <button class="secondary small" onclick={() => session.saveAllReady()}>
              {t("generate.saveAll", { n: session.readyCount })}
            </button>
          {/if}
          {#if session.discardable > 1}
            <button class="secondary small" class:sure onclick={discardAll} onblur={() => (sure = false)}>
              {sure ? t("generate.discardAllSure", { n: session.unsavedCount }) : t("generate.discardAll")}
            </button>
          {/if}
        </span>
      {/if}
    </div>
  {:else}
    <p class="empty">{t("generate.queueEmpty")}</p>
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
      <div class="kinds segments" role="radiogroup" aria-label={t("generate.kind")}>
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
              session.putAwaySaved();
              session.fromText = kind === "text";
              if (kind !== "text") session.kind = kind;
              await tick();
              if (kind === "text") view = "text";
              // On a touch screen only Word and Phrase, which are typed, open
              // the keyboard: Sentence, From text and STEM may start from a
              // photo, and the keyboard would cover its buttons.
              if (touchFirst && kind !== "word" && kind !== "phrase") return;
              if (kind === "text") {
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
        <TextInput bind:this={textInput} onread={readText} onclear={() => (view = "text")} enterSends={!phone} />
      {:else if fromPhoto}
        <PhotoView photo={sentencePhoto} canRead={canPicture} target={session.target} mode="sentence" />
        {#if sentencePhoto.read}
          <!-- Enter generates here too, as in the text box it replaces. -->
          <div class="photo-picks" onkeydown={onFieldKey} role="presentation">
            <PhotoSentences photo={sentencePhoto} />
          </div>
        {/if}
      {:else if stem}
        <!-- STEM composer: text, attached photo and its buttons share one box. -->
        <div class="stem-box" ondragover={onDragOver} ondrop={onDrop} role="presentation">
          <label class="stem-field">
            <span class="mark" aria-hidden="true">&gt;</span>
            <textarea
              bind:this={field}
              bind:value={() => input, (v) => drafts.set(session.kind, v)}
              onkeydown={onFieldKey}
              onpaste={onPaste}
              placeholder={stemPhoto.picture ? t("generate.placeholder.stemPhoto") : t("generate.placeholder.stem")}
              enterkeyhint={enterSends ? "send" : undefined}
              aria-label={t("generate.input")}
              class="stem"
              class:with-photo={!!stemPhoto.picture}
              spellcheck="false"
            ></textarea>
          </label>
          {#if stemPhoto.picture || stemPhoto.state || !canPicture}
            <div class="stem-attach">
              <PhotoView photo={stemPhoto} canRead={canPicture} target={session.target} mode="stem" />
            </div>
          {/if}
          <!-- What the question is made of: its photo buttons stay with it. -->
          <div class="stem-bar">
            <PhotoPick canRead={canPicture} compact ontake={takeStem} />
          </div>
        </div>
      {:else}
      <label class="prompt" ondragover={onDragOver} ondrop={onDrop}>
        <span class="mark" aria-hidden="true">&gt;</span>
        {#if compact}
          <input
            bind:this={field}
            bind:value={() => input, (v) => drafts.set(session.kind, v)}
            onkeydown={onFieldKey}
            onpaste={onPaste}
            placeholder={t(`generate.placeholder.${session.kind}`)}
            aria-label={t("generate.input")}
            enterkeyhint="send"
            autocomplete="off"
            spellcheck="false"
          />
        {:else}
          <textarea
            bind:this={field}
            bind:value={() => input, (v) => drafts.set(session.kind, v)}
            onkeydown={onFieldKey}
            onpaste={onPaste}
            placeholder={t(`generate.placeholder.${session.kind}`)}
            enterkeyhint={enterSends ? "send" : undefined}
            aria-label={t("generate.input")}
            class:sentence={session.kind === "sentence"}
            class:one={session.kind !== "sentence"}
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

      {#if sentenceInput && !fromPhoto && !canPicture}
        <PhotoView photo={sentencePhoto} canRead={false} target={session.target} mode="sentence" />
      {/if}

      {#if stem}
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

      {#if !compact && !(fromText && picker.reading)}
        <!-- Every input ends here, the main button last: Sentence and Text
             start the row with their photo buttons, STEM with how deep the
             model thinks (its photo buttons are in its box, with the question). -->
        <div class="row">
          {#if sentenceInput || fromText}
            <PhotoPick
              canRead={canPicture}
              ontake={(file) => (fromText ? void textInput?.take(file) : takeSentences(file))}
            />
          {:else if stem}
            <label class="thinking-pick" title={t("generate.thinkingHint")}>
              {t("generate.thinking")}
              <select class="input thinking" bind:value={session.thinking}>
                <option value="auto">{t("generate.thinking.auto")}</option>
                {#each THINKING as level (level)}
                  <option value={level}>{t(`generate.thinking.${level}`)}</option>
                {/each}
              </select>
            </label>
          {/if}
          <button class="primary go-button" type="submit" disabled={!lines}>
            {#if fromText}
              {t("reading.read")}
            {:else}
              {lines > 1 ? t("generate.submitN", { n: lines }) : t("generate.submit")}
            {/if}
            {#if !phone}<kbd class="hint">↵</kbd>{/if}
          </button>
        </div>
        {#if stem && session.thinking === "high"}
          <p class="note off thinking-note">{t("generate.thinkingNote")}</p>
        {/if}
      {/if}

    </form>
  </Pane>
  {/if}

  <!-- On a phone the session is a strip of chips atop the preview, in its title's place. -->
  {#if !live && !phone}
  <Pane title={t("generate.queue")} area="queue" fill>
    {@render queueBody()}
  </Pane>
  {/if}

  <Pane
    title={reading || waitingText ? t("reading.title") : previewTitle()}
    area="preview"
    fill
    head={phone && !live && session.rows.length ? queueBody : undefined}
  >
    {#if readingTabs}
      <div class="view segments" role="tablist" aria-label={t("reading.views")}>
        <button role="tab" aria-selected={reading} class:on={reading} onclick={() => (view = "text")}>
          {t("reading.tab")}
        </button>
        <button
          role="tab"
          aria-selected={!reading}
          class:on={!reading}
          onclick={() => {
            session.selectPending();
            view = "card";
          }}
        >
          {t("generate.preview")}
          {#if session.pendingCount}
            <span class="pending" title={t("generate.pending", { n: session.pendingCount })}>{session.pendingCount}</span>
          {/if}
        </button>
      </div>
    {/if}
    {#if reading}
      <Reader bind:this={reader} keys={!phone} sentenceCards={!session.monolingual} ongenerate={generateFromText} />
    {:else}
    <div class="stage" class:split={live}>
      {#if waitingText}
        <!-- No text to read yet: where it goes, not the last text's cards (a click on the list shows one). -->
        <p class="empty">{t("reading.empty")}</p>
      {:else if !row}
        {#if session.lastSaved}{@render savedLine(session.lastSaved.row, session.lastSaved.saved)}{/if}
        <p class="empty">{t("generate.previewEmpty")}</p>
      {:else if row.state === "queued"}
        <p class="note">{t("generate.waiting")}</p>
      {:else if row.state === "generating"}
        <div class="working" role="status">
          <p class="mono">{t("generate.generating", { text: label(row), s: seconds(row) })}</p>
          <p class="note">{t(patience(row))}</p>
        </div>
      {:else if row.state === "listing"}
        <div class="working" role="status">
          <p class="mono">{t("generate.listing", { text: label(row), s: seconds(row) })}</p>
        </div>
      {:else if row.state === "choosing"}
        <SenseChooser {row} />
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
        {#if row.notes.length > 1 || row.rechoosable}
          <div class="variants">
            {#if row.notes.length > 1}
              <div class="pos" role="radiogroup" aria-label={t("generate.pos")}>
                {#each row.notes as n, i (n.id)}
                  <button role="radio" aria-checked={row.pick === i} class:on={row.pick === i} onclick={() => (row.pick = i)}>
                    {n.variant}
                  </button>
                {/each}
              </div>
            {/if}
            {#if row.rechoosable}
              <!-- Back to the list of senses: a card for others is made again. -->
              <button class="secondary small" onclick={() => session.changeSenses(row)}>{t("senses.change")}</button>
            {/if}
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
                  {:else if (issue.kind === "word_card" || issue.kind === "phrase_card") && issue.correction}
                    {@const kind = issue.kind === "word_card" ? "word" : "phrase"}
                    <button class="secondary small" onclick={() => session.replaceLine(row, [issue.correction!], false, kind)}>
                      {t(kind === "word" ? "generate.issue.makeWord" : "generate.issue.makePhrase", { text: issue.correction })}
                    </button>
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
      {#if !live && !waitingText}{@render cardFoot()}{/if}
    </div>
    {#if live}{@render cardFoot()}{/if}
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

  /* A long input (sentences read from a photo) scrolls inside its pane. */
  .work > :global([data-area="input"]) {
    overflow-y: auto;
  }


  /* The shared segmented control (app.css), stretched across the pane. */
  .kinds {
    display: flex;
    gap: 2px;
  }

  /* Widths follow the labels, so a longer one ("文本取词") stays on one line. */
  .kinds button {
    flex: 1 1 auto;
    white-space: nowrap;
    padding: 0 6px;
    color: var(--muted);
  }

  .kinds button:hover:not(:disabled) {
    color: var(--fg);
  }

  .kinds button:disabled {
    cursor: not-allowed;
    opacity: 0.5;
    box-shadow: none;
  }

  .kind-note {
    margin: -4px 0 0;
    font-size: 13px;
    color: var(--muted);
  }

  .kinds button.on {
    color: var(--accent);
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
    line-height: 1.6;
  }

  textarea {
    min-height: 84px;
    max-height: 30vh;
    resize: vertical;
  }

  /* A word or phrase is one line: the box says one at a time. It grows with
     pasted lines where the browser can size it to its content. */
  textarea.one {
    min-height: 1.6em;
    field-sizing: content;
    resize: none;
  }

  /* A sentence wraps over several lines: room for two or three of them. */
  textarea.sentence {
    min-height: 140px;
  }

  textarea.stem {
    min-height: 140px;
    max-height: 45vh;
    resize: none;
  }

  /* With a photo, what's typed is a short note on it (which part, what to
     explain): two lines, growing with what's typed. */
  textarea.stem.with-photo {
    min-height: 3.2em;
    field-sizing: content;
  }

  .stem-box {
    display: flex;
    flex-direction: column;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
  }

  .stem-box:focus-within {
    border-color: var(--accent);
  }

  .stem-field {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    padding: 10px 12px 6px;
  }

  .stem-attach {
    padding: 2px 12px 10px;
  }

  .stem-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    padding: 6px 8px;
    border-top: 1px solid color-mix(in srgb, var(--border) 60%, transparent);
  }

  textarea::placeholder,
  .prompt input::placeholder {
    color: var(--placeholder);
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

  .thinking-pick {
    display: flex;
    align-items: center;
    gap: 8px;
    /* An option, like the type chips above it: their size, not the input's. */
    font-size: 14px;
    color: var(--muted);
    white-space: nowrap;
    cursor: pointer;
  }

  .thinking-pick .thinking {
    width: auto;
    min-height: 36px;
    padding: 5px 8px;
    /* 16px like every field: below it iOS zooms the page when it opens. */
    font-size: 16px;
    color: var(--fg);
  }

  /* Under the row it explains, not floating between options. */
  .thinking-note {
    margin-top: -4px;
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

  .row .go-button {
    margin-left: auto;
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

  /* The saved rows' line: under what still waits, set off by a rule. */
  .fold {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-top: 6px;
    padding-top: 6px;
    border-top: 1px solid var(--border);
  }

  .fold.alone {
    margin-top: 0;
    padding-top: 0;
    border-top: 0;
  }

  .fold-toggle {
    flex: 1;
    min-width: 0;
    display: grid;
    grid-template-columns: 18px auto minmax(0, 1fr);
    align-items: center;
    gap: 0 6px;
    min-height: 36px;
    padding: 6px 8px;
    border: 0;
    border-radius: 6px;
    background: none;
    color: var(--muted);
    font-size: 14px;
    text-align: left;
    cursor: pointer;
  }

  .fold-toggle:hover {
    background: var(--outer);
  }

  .caret {
    display: grid;
    place-items: center;
    font-size: 16px;
    line-height: 1;
  }

  .fold-label {
    overflow: hidden;
    white-space: nowrap;
    text-overflow: ellipsis;
  }

  .fold-chip {
    display: none;
  }

  .fold-clear {
    flex: none;
    padding: 0 8px;
    font-size: 14px;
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

  .qi.ready .glyph,
  .qi.choosing .glyph {
    color: var(--accent);
  }

  .qi.saved .glyph {
    color: var(--ok);
  }

  /* Done: in Anki, behind what still waits. */
  .qi.saved .qw {
    color: var(--muted);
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

  .bulk {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .sure {
    border-color: var(--err);
    color: var(--err);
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

  .variants {
    display: flex;
    flex-wrap: wrap;
    gap: 8px 12px;
    align-items: center;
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

  /* Right under the card, as wide as its column (CardPreview's 560px), so
   * Save is where the eye finishes the card; stuck to the pane's foot while
   * a longer card scrolls under it. */
  .foot {
    position: sticky;
    /* Over the stage's 8px bottom padding too, so no card shows below it. */
    bottom: -8px;
    z-index: 1;
    display: flex;
    flex-direction: column;
    max-width: 560px;
    margin-bottom: -8px;
    padding-bottom: 8px;
    background: var(--tile);
  }

  .foot:empty {
    display: none;
  }

  .foot.wide {
    max-width: none;
  }

  .actions {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
    padding-top: 12px;
    border-top: 1px solid var(--border);
  }

  .actions p {
    margin: 0;
  }

  .buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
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

  /* Rows a text's picks left for a look: made with problems, or failed. */
  .pending {
    display: inline-block;
    min-width: 18px;
    margin-left: 6px;
    padding: 0 5px;
    border-radius: 9px;
    background: var(--accent);
    color: var(--on-accent);
    font-size: 12px;
    line-height: 18px;
    text-align: center;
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

    textarea.sentence {
      min-height: 100px;
    }
  }

  @container app (max-width: 600px) {
    .work {
      padding: 0 8px 8px;
      gap: 8px;
      height: auto;
      grid-template-columns: minmax(0, 1fr);
      /* The page scrolls as a whole, top bar included (App.svelte), and the
       * preview is as tall as the card, so it reads top to bottom: the
       * session strip and the card in one pane, Save, then the input for
       * the next one. Squeezed into one screen, the card got ~250px and
       * scrolled inside itself. Panes have min-height: 0, so "auto" rows
       * would still shrink to the screen; max-content rows don't. */
      grid-template-rows: repeat(2, max-content);
      grid-template-areas: "preview" "input";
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
      min-height: 100px;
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

    /* One chip, "✓ 5", that opens to the saved rows' chips; Clear comes with them. */
    .fold,
    .fold.alone {
      flex: none;
      margin: 0;
      padding: 0;
      border: 0;
      gap: 6px;
    }

    .fold-toggle {
      grid-template-columns: auto auto;
      border: 1px solid var(--border);
    }

    .caret,
    .fold-label {
      display: none;
    }

    .fold-chip {
      display: inline;
    }

    .fold-toggle[aria-expanded="false"] + .fold-clear {
      display: none;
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
      grid-template-rows: max-content;
      grid-template-areas: "preview";
    }

    .hint {
      display: none;
    }

    /* The page scrolls here: card, Save, then the input, in that order. */
    .foot {
      position: static;
    }

    .actions,
    .buttons {
      align-self: stretch;
    }

    .buttons {
      width: 100%;
    }

    .buttons button {
      flex: 1;
    }

    .buttons .icon {
      flex: none;
      width: 44px;
      padding: 0;
    }
  }
</style>
