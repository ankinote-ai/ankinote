/**
 * State for "Languages": the native language cards explain in and the
 * target language they teach. Shared by the wizard and Settings → Languages.
 */
import { api, ApiError, type Languages } from "./api";
import { browserNative, isMonolingual, pairAllowed } from "./languages";

/** What a fresh install has saved before anyone chose. */
const FACTORY = { native: "Chinese(Simplified)", target: "English" };

export class LanguageSetup {
  options = $state<Languages | null>(null);
  loadError = $state(false);
  native = $state<string | null>(null);
  target = $state<string | null>(null);
  saving = $state(false);
  /** Server error code: same_language, not_target, not_native, or "server". */
  failure = $state("");
  /** The pair in settings.json. */
  saved = $state<{ native: string; target: string } | null>(null);

  /** The targets that can also be the card language (English → English). */
  readonly monolingualTargets = $derived(this.options?.targets.filter((t) => t.monolingual).map((t) => t.id) ?? []);
  readonly pairs = $derived(this.options?.pairs ?? {});
  /** What the chosen native language can learn; nothing until one is chosen. */
  readonly targets = $derived(
    this.native === null ? [] : (this.options?.targets.filter((t) => this.pairs[this.native!]?.includes(t.id)) ?? []),
  );
  readonly ready = $derived(
    this.native !== null && this.target !== null && pairAllowed(this.native, this.target, this.pairs),
  );
  /** The saved pair is no longer offered (German, French, Korean were taken out): choose again. */
  readonly retired = $derived(
    this.saved !== null && this.options !== null && !pairAllowed(this.saved.native, this.saved.target, this.pairs),
  );
  /** Cards explain the target in itself: word and phrase cards only. */
  readonly monolingual = $derived(
    this.native !== null && this.target !== null && isMonolingual(this.native, this.target, this.monolingualTargets),
  );
  readonly changed = $derived(
    this.saved !== null && (this.native !== this.saved.native || this.target !== this.saved.target),
  );

  /** `guess`: a fresh install starts from the browser's language (the wizard). */
  async load({ guess = true } = {}) {
    try {
      this.options = await api.languages();
    } catch {
      this.loadError = true;
      return;
    }
    const { native, target, natives } = this.options;
    this.saved = { native, target };
    this.native = natives.includes(native) ? native : null;
    this.target = target;

    // The factory pair is what nobody chose yet: start from the browser's
    // language instead, so an English reader isn't offered Chinese first.
    const browser = guess ? browserNative() : null;
    if (native === FACTORY.native && target === FACTORY.target && browser && natives.includes(browser)) {
      this.native = browser;
    }
    this.fitTarget();
  }

  pickNative(id: string) {
    this.native = id;
    this.failure = "";
    this.fitTarget();
  }

  /** Keep the target if the native can learn it; else its only target, or none. */
  private fitTarget() {
    if (this.native === null) {
      this.target = null;
      return;
    }
    const targets = this.pairs[this.native] ?? [];
    if (this.target !== null && targets.includes(this.target)) return;
    this.target = targets.length === 1 ? targets[0]! : null;
  }

  pickTarget(id: string) {
    this.target = id;
    this.failure = "";
  }

  async save(): Promise<boolean> {
    if (!this.ready || this.saving) return false;
    this.saving = true;
    this.failure = "";
    try {
      const settings = await api.patchSettings({ native_language: this.native!, target_language: this.target! });
      this.saved = { native: settings.defaults.native_language, target: settings.defaults.target_language };
      return true;
    } catch (error) {
      this.failure = error instanceof ApiError && error.status === 422 ? error.code : "server";
      return false;
    } finally {
      this.saving = false;
    }
  }
}
