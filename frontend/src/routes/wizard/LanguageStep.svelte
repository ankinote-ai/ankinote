<script lang="ts">
  import { untrack } from "svelte";
  import SaveBar from "../../components/SaveBar.svelte";
  import StepNav from "../../components/StepNav.svelte";
  import { t, tCode, type MessageKey } from "../../lib/i18n.svelte";
  import { LanguageSetup } from "../../lib/languageSetup.svelte";
  import { displayModel } from "../../lib/modelName";
  import {
    ENDONYM,
    LANG_TAG,
    SAMPLE_DEFINITION,
    SAMPLE_MEANING,
    SAMPLE_WORD,
    isMonolingual,
  } from "../../lib/languages";

  /** `settings`: Settings → Languages, where the footer saves instead of moving on. */
  let {
    onback,
    onnext = () => {},
    settings = false,
  }: { onback?: () => void; onnext?: () => void; settings?: boolean } = $props();

  const setup = new LanguageSetup();
  // Settings shows what's saved; only the wizard guesses from the browser.
  void setup.load({ guess: untrack(() => !settings) });
  let justSaved = $state(false);

  const options = $derived(setup.options);
  const picked = $derived(options?.targets.find((o) => o.id === setup.target));
  /** A text model that makes this target's cards worse: name the better one, quietly. */
  const betterModel = $derived(options ? picked?.better_text_models[options.text_model] : undefined);
  const sample = $derived(setup.ready ? SAMPLE_WORD[setup.target!] : undefined);
  // A monolingual card explains the word in itself rather than translating it.
  const meaning = $derived(
    !setup.ready
      ? undefined
      : setup.monolingual
        ? (SAMPLE_DEFINITION[setup.target!] ?? SAMPLE_MEANING[setup.native!])
        : SAMPLE_MEANING[setup.native!],
  );

  /** The language's name in the interface language, unless the endonym already says it. */
  function localName(id: string): string {
    const name = t(`lang.${id}` as MessageKey);
    return name.toLowerCase() === (ENDONYM[id] ?? id).toLowerCase() ? "" : name;
  }

  const hint = $derived.by(() => {
    if (setup.native === null) return t("languages.hint.native");
    if (setup.target === null) return t("languages.hint.target");
    return "";
  });

  const errorText = $derived.by(() => {
    if (!setup.failure) return "";
    return tCode("languages.err", setup.failure, {}, "languages.err.server");
  });

  async function next() {
    if (await setup.save()) onnext();
  }
</script>

<!-- Only when changing them: in the wizard no cards exist yet. -->
{#if settings}<p class="intro">{t("languages.introSettings")}</p>{/if}
{#if setup.retired && setup.saved}
  <p class="note retired" role="status">
    {t("languages.retired", {
      native: t(`lang.${setup.saved.native}` as MessageKey),
      target: t(`lang.${setup.saved.target}` as MessageKey),
    })}
  </p>
{/if}

{#if setup.loadError}
  <p class="error" role="alert">{t("languages.err.load")}</p>
{:else if options}
  <div class="wrap">
    <div class="layout">
      <div class="pickers">
        <fieldset>
          <legend>{t("languages.native")}</legend>
          <div class="grid">
            {#each options.natives as id (id)}
              <label class="opt">
                <input
                  type="radio"
                  name="native"
                  value={id}
                  checked={setup.native === id}
                  onchange={() => setup.pickNative(id)}
                />
                <span class="name"
                  ><span class="radio" aria-hidden="true"></span><span lang={LANG_TAG[id]}>{ENDONYM[id] ?? id}</span></span
                >
                <span class="sub">{localName(id)}</span>
              </label>
            {/each}
          </div>
        </fieldset>

        {#if setup.native !== null}
          <fieldset>
            <legend>{t("languages.target")}</legend>
            <div class="grid">
              {#each setup.targets as option (option.id)}
                {@const inItself = isMonolingual(setup.native, option.id, setup.monolingualTargets)}
                <label class="opt">
                  <input
                    type="radio"
                    name="target"
                    value={option.id}
                    checked={setup.target === option.id}
                    onchange={() => setup.pickTarget(option.id)}
                  />
                  <span class="name"
                    ><span class="radio" aria-hidden="true"></span><span lang={LANG_TAG[option.id]}
                      >{ENDONYM[option.id] ?? option.id}</span
                    ></span
                  >
                  <span class="sub">{inItself ? t("languages.yours") : localName(option.id)}</span>
                  {#if option.beta || inItself}<span class="tag">{t("languages.beta")}</span>{/if}
                </label>
              {/each}
            </div>
            {#if setup.monolingual}
              <p class="note beta-note">{t("languages.monolingualNote", { lang: t(`lang.${setup.target}` as MessageKey) })}</p>
            {/if}
            {#if betterModel}
              <p class="note beta-note">
                {t("languages.betterModel", {
                  lang: t(`lang.${setup.target}` as MessageKey),
                  model: displayModel(betterModel),
                })}
              </p>
            {/if}
          </fieldset>
        {/if}
      </div>

      <!-- After both pickers: it shows the pair, so it reads as their result,
           in the same place at every width. Front and back side by side, like
           the mark; stacked when narrow. -->
      <figure class="preview" aria-live="polite">
        <figcaption>
          {t("languages.preview")}
          {#if sample && meaning}
            <span class="where">
              <span>{ENDONYM[setup.target!]}</span> → <span>{ENDONYM[setup.native!]}</span>
            </span>
          {/if}
        </figcaption>
        {#if sample && meaning}
          <div class="card">
            <div class="side front">
              <p class="word" lang={LANG_TAG[setup.target!]}>{sample.word}</p>
              <p class="sound" lang={LANG_TAG[setup.target!]}>{sample.sound}</p>
            </div>
            <div class="side back">
              <p class="meaning" lang={LANG_TAG[setup.native!]}>{meaning}</p>
            </div>
          </div>
        {:else}
          <p class="note">{t("languages.previewEmpty")}</p>
        {/if}
      </figure>
    </div>
  </div>

  {#if errorText}<p class="error" role="alert">{errorText}</p>{/if}
{/if}

{#if settings}
  {#if setup.saved}
    <SaveBar
      onsave={async () => (justSaved = await setup.save())}
      changed={setup.changed}
      canSave={setup.ready}
      busy={setup.saving}
      saved={justSaved}
      {hint}
    />
  {/if}
{:else}
  <StepNav {onback} {hint} onnext={next} nextDisabled={!setup.ready} busy={setup.saving} />
{/if}

<style>
  .intro {
    margin: 0 0 20px;
  }

  /* Pickers, then the example card, one column as wide as Models'. */
  .wrap {
    container: step / inline-size;
  }

  .layout {
    display: grid;
    gap: 20px;
    max-width: 760px;
  }

  .pickers {
    display: flex;
    flex-direction: column;
    gap: 20px;
    min-width: 0;
  }

  fieldset {
    margin: 0;
    padding: 0;
    border: 0;
    min-width: 0;
  }

  legend {
    padding: 0;
    font-weight: 600;
  }

  fieldset > .note {
    margin: 2px 0 10px;
  }

  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
    gap: 8px;
  }

  /* Name over its translation, so every tile in a row is the same height. */
  .opt {
    position: relative;
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-height: 60px;
    padding: 8px 12px;
    border: 1px solid var(--border);
    border-radius: 6px;
    background: var(--outer);
    cursor: pointer;
  }

  /* The radio stays focusable and announced; the tile is what shows. */
  .opt input {
    position: absolute;
    opacity: 0;
    width: 1px;
    height: 1px;
    margin: 0;
  }

  .opt:hover:not(:has(input:disabled)) {
    border-color: var(--muted);
  }

  /* Chosen: a filled radio and a 2px frame, as in Appearance (--sel matches
     --outer in some light palettes, so the fill alone doesn't show). */
  .opt:has(input:checked) {
    border-color: var(--accent);
    box-shadow: inset 0 0 0 1px var(--accent);
    background: var(--sel);
  }

  .radio {
    width: 14px;
    height: 14px;
    flex: none;
    border: 2px solid var(--muted);
    border-radius: 50%;
  }

  .opt:has(input:checked) .radio {
    border-color: var(--accent);
    background: radial-gradient(var(--accent) 0 3px, transparent 3.5px);
  }

  .opt:has(input:focus-visible) {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }

  .opt:has(input:disabled) {
    cursor: not-allowed;
    opacity: 0.55;
  }

  .name {
    display: flex;
    align-items: center;
    gap: 8px;
    font-weight: 600;
  }

  /* Under the name, not the radio. */
  .sub {
    padding-left: 22px;
    font-size: 13px;
    color: var(--muted);
  }

  .tag {
    position: absolute;
    top: 8px;
    right: 8px;
    padding: 0 6px;
    border: 1px solid var(--warn);
    border-radius: 4px;
    font-family: var(--mono);
    font-size: 12px;
    color: var(--warn);
  }

  .beta-note {
    margin-top: 8px;
  }

  .retired {
    max-width: 62ch;
    margin: 0 0 20px;
  }

  .preview {
    margin: 0;
  }

  /* A third heading after the two pickers', so it looks like one. */
  figcaption {
    margin-bottom: 8px;
    font-weight: 600;
  }

  .card {
    display: grid;
    grid-template-columns: 1fr 1fr;
    max-width: 520px;
    border: 1px solid var(--border);
    border-radius: 8px;
    background: var(--outer);
    text-align: center;
  }

  .card p {
    margin: 0;
  }

  .side {
    display: flex;
    flex-direction: column;
    justify-content: center;
    min-height: 104px;
    padding: 16px 14px;
  }

  .back {
    border-left: 1px solid var(--border);
  }

  .where {
    margin-left: 10px;
    font-weight: 400;
  }

  @container step (max-width: 420px) {
    .card {
      grid-template-columns: 1fr;
    }

    .back {
      border-left: 0;
      border-top: 1px solid var(--border);
      margin: 0 18px;
      padding-inline: 0;
    }
  }

  .word {
    font-size: 32px;
    font-weight: 600;
    line-height: 1.25;
  }

  .sound {
    margin-top: 2px;
    font-family: var(--mono);
    font-size: 14px;
    color: var(--muted);
  }

  .meaning {
    font-size: 18px;
  }

  .where {
    font-family: var(--mono);
    font-size: 12px;
    color: var(--muted);
  }

  .error {
    margin: 16px 0 0;
    color: var(--err);
  }
</style>
