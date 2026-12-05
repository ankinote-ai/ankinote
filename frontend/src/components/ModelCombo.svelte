<script lang="ts">
  import { t } from "../lib/i18n.svelte";
  import { filterModels } from "../lib/modelCombo";

  /**
   * A model id field with the provider's models in a menu of our own: the
   * browser's datalist popup can't take the palette (it came up white next
   * to this one) and hides every model not matching what's typed. Opening
   * shows them all; typing narrows them; any id may still be typed.
   */
  let {
    id,
    value = $bindable(),
    options,
    recommended = "",
    loading = false,
    onfetch,
  }: {
    id: string;
    value: string;
    options: string[];
    recommended?: string;
    loading?: boolean;
    /** The refresh button: load the models, true when there's a list to show. */
    onfetch?: () => Promise<boolean>;
  } = $props();

  let open = $state(false);
  /** Typed since the menu opened: narrow the list to it. */
  let typed = $state(false);
  let active = $state(-1);
  let root = $state<HTMLElement>();
  let input = $state<HTMLInputElement>();
  /** Refresh pressed while the same list was already loading: open it when it arrives. */
  let wanted = $state(false);

  const shown = $derived(typed ? filterModels(options, value) : options);
  const listId = $derived(`${id}-menu`);

  function show() {
    if (!options.length) return;
    typed = false;
    active = options.indexOf(value.trim());
    open = true;
  }

  function pick(option: string) {
    value = option;
    open = false;
    input?.focus();
  }

  function move(step: number) {
    if (!open) return show();
    if (!shown.length) return;
    active = (active + step + shown.length) % shown.length;
    document.getElementById(`${id}-opt-${active}`)?.scrollIntoView({ block: "nearest" });
  }

  function onkeydown(event: KeyboardEvent) {
    if (event.key === "ArrowDown") move(1);
    else if (event.key === "ArrowUp") move(-1);
    else if (event.key === "Enter" && open && shown[active] !== undefined) pick(shown[active]!);
    else if (event.key === "Escape" && open) open = false;
    else return;
    event.preventDefault();
  }

  function oninput() {
    typed = true;
    active = -1;
    open = options.length > 0;
  }

  async function refresh() {
    if (!onfetch) return;
    // Clicking here right after typing a key blurs the key field, whose change
    // starts the same request: open the menu when that one comes back.
    if (loading) {
      wanted = true;
      return;
    }
    if (await onfetch()) show();
  }

  $effect(() => {
    if (wanted && !loading) {
      wanted = false;
      show();
    }
  });

  /** Focus left the field, its arrow and its menu. */
  function onfocusout(event: FocusEvent) {
    if (!root?.contains(event.relatedTarget as Node | null)) open = false;
  }

  function closeOutside(event: MouseEvent) {
    if (open && root && !root.contains(event.target as Node)) open = false;
  }
</script>

<svelte:window onclick={closeOutside} />

<div class="combo" bind:this={root} {onfocusout}>
  <div class="well">
    <input
      bind:this={input}
      {id}
      class="input mono"
      bind:value
      role="combobox"
      aria-expanded={open}
      aria-controls={listId}
      aria-autocomplete="list"
      aria-activedescendant={open && active >= 0 ? `${id}-opt-${active}` : undefined}
      autocomplete="off"
      spellcheck="false"
      autocapitalize="off"
      onclick={() => (open ? (open = false) : show())}
      {onkeydown}
      {oninput}
    />
    {#if options.length}
      <button
        type="button"
        class="arrow"
        tabindex="-1"
        aria-label={t("model.showModels")}
        onclick={() => (open ? (open = false) : show())}
      >
        <svg viewBox="0 0 12 12" width="12" height="12" aria-hidden="true">
          <path d="M2.5 4.5 6 8l3.5-3.5" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </button>
    {/if}
  </div>
  {#if onfetch}
    <button
      type="button"
      class="secondary fetch"
      class:spinning={loading}
      aria-busy={loading}
      onclick={refresh}
      title={t("model.fetchModels")}
      aria-label={t("model.fetchModels")}
    >
      <svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true">
        <path
          d="M20 12a8 8 0 1 1-2.34-5.66M20 4v4.5h-4.5"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
        />
      </svg>
    </button>
  {/if}
  {#if open && shown.length}
    <ul class="menu" id={listId} role="listbox" aria-label={t("model.model")}>
      {#each shown as option, i (option)}
        <!-- Pressing keeps focus in the field; the field's keys move through the list. -->
        <li
          id="{id}-opt-{i}"
          role="option"
          tabindex="-1"
          aria-selected={option === value.trim()}
          class:active={i === active}
          onmousedown={(e) => e.preventDefault()}
          onclick={() => pick(option)}
          onkeydown={(e) => e.key === "Enter" && pick(option)}
        >
          <span>{option}</span>
          {#if option === recommended}<span class="tag">{t("model.recommendedTag")}</span>{/if}
        </li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .combo {
    position: relative;
    display: flex;
    gap: 6px;
  }

  .well {
    position: relative;
    flex: 1;
    min-width: 0;
  }

  .well .input {
    width: 100%;
    padding-right: 36px;
  }

  .arrow {
    position: absolute;
    top: 0;
    right: 0;
    bottom: 0;
    display: grid;
    place-items: center;
    width: 36px;
    padding: 0;
    border: 0;
    background: none;
    color: var(--muted);
    cursor: pointer;
  }

  .arrow:hover {
    color: var(--fg);
  }

  .fetch {
    flex: none;
    width: 44px;
    padding: 0;
  }

  .fetch.spinning svg {
    animation: spin 0.9s linear infinite;
  }

  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }

  .menu {
    position: absolute;
    top: calc(100% + 4px);
    left: 0;
    right: 0;
    z-index: 10;
    max-height: 280px;
    overflow-y: auto;
    margin: 0;
    padding: 4px;
    list-style: none;
    background: var(--tile);
    border: 1px solid var(--border);
    border-radius: 8px;
  }

  .menu li {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    min-height: 40px;
    padding: 8px 10px;
    border-radius: 6px;
    font-family: var(--mono);
    font-size: 14px;
    overflow-wrap: anywhere;
    cursor: pointer;
  }

  .menu li:hover,
  .menu li.active {
    background: var(--sel);
  }

  .menu [aria-selected="true"] {
    color: var(--accent);
  }

  .tag {
    flex: none;
    font-family: var(--sans);
    font-size: 12px;
    color: var(--muted);
  }
</style>
