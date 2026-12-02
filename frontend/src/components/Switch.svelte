<script lang="ts">
  import type { Snippet } from "svelte";

  /** An on/off switch with its label: a checkbox announced as a switch. */
  let {
    checked,
    onchange,
    disabled = false,
    children,
  }: { checked: boolean; onchange: (on: boolean) => void; disabled?: boolean; children: Snippet } = $props();
</script>

<label class="switch" class:disabled>
  <input type="checkbox" role="switch" {checked} {disabled} onchange={(e) => onchange(e.currentTarget.checked)} />
  <span class="track" aria-hidden="true"></span>
  {@render children()}
</label>

<style>
  .switch {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    min-height: 36px;
    cursor: pointer;
  }

  .switch.disabled {
    cursor: default;
  }

  /* The checkbox stays focusable and announced; the track is what shows. */
  input {
    position: absolute;
    opacity: 0;
    width: 1px;
    height: 1px;
    margin: 0;
  }

  .track {
    position: relative;
    flex: none;
    width: 32px;
    height: 18px;
    border: 1px solid var(--muted);
    border-radius: 9px;
    background: var(--outer);
    transition: background 0.15s, border-color 0.15s;
  }

  .track::after {
    content: "";
    position: absolute;
    top: 2px;
    left: 2px;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    background: var(--muted);
    transition: transform 0.15s, background 0.15s;
  }

  input:checked + .track {
    border-color: var(--accent);
    background: var(--accent);
  }

  input:checked + .track::after {
    background: var(--on-accent);
    transform: translateX(14px);
  }

  input:focus-visible + .track {
    outline: 2px solid var(--accent);
    outline-offset: 2px;
  }

  input:disabled + .track {
    opacity: 0.5;
  }

  @media (prefers-reduced-motion: reduce) {
    .track,
    .track::after {
      transition: none;
    }
  }
</style>
