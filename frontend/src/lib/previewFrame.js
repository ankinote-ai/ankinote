// Runs inside the card preview's sandboxed iframe (inlined with the page's
// CSP nonce; see CardPreview.svelte). The frame is built once: the parent
// sends each card's HTML and CSS by message, so editing a field, picking a
// palette or showing another note updates it in place. Reports the frame's
// height, plays Anki replay buttons, and typesets cards that ask for it the
// way Anki does (\( \) and \[ \]), reporting the formulas that didn't parse.
// It makes no requests of its own (see frameAssets.ts): the parent sends
// MathJax's text the first time a card needs it, and plays the sounds.
(() => {
  const root = document.documentElement;
  const doc = root.dataset.doc;
  const nonce = document.currentScript?.nonce ?? "";
  const qa = document.getElementById("qa");
  const cardCss = document.getElementById("card-css");
  const post = (data) => parent.postMessage({ ...data, doc }, "*");

  new ResizeObserver(() =>
    post({ height: Math.ceil(document.body.getBoundingClientRect().height) }),
  ).observe(document.body);

  document.addEventListener("click", (event) => {
    const button = event.target.closest(".replay-button[data-src]");
    if (!button) return;
    event.preventDefault();
    post({ play: button.dataset.src });
  });

  /** Formulas that failed in the current typeset: their TeX and why. */
  let errors = [];
  let typesetting = Promise.resolve();

  /**
   * A formula whose braces don't balance is never found (MathJax looks for
   * its end outside braces), so it shows as source and reports nothing.
   * Whatever opening delimiter is left in the text is one of those; its
   * `message` is empty and the app words it.
   */
  function unclosed() {
    const found = [];
    const walker = document.createTreeWalker(qa, NodeFilter.SHOW_TEXT);
    for (let node = walker.nextNode(); node; node = walker.nextNode()) {
      if (node.parentElement?.closest("mjx-container")) continue;
      const text = node.nodeValue ?? "";
      const at = text.search(/\\[([]/);
      if (at >= 0) found.push({ tex: text.slice(at, at + 80), message: "" });
    }
    return found;
  }

  /** Settles once MathJax has started, or failed to. */
  let resolveMath;
  const mathReady = new Promise((resolve) => (resolveMath = resolve));
  let mathLoaded = false;
  /** Each card shown; a typeset queued for an earlier one is dropped. */
  let shownCount = 0;

  function show(content) {
    const mine = ++shownCount;
    if (cardCss.textContent !== content.css) cardCss.textContent = content.css;
    document.body.className = content.cls;
    qa.innerHTML = content.html;
    if (!content.math) {
      qa.style.visibility = "";
      return;
    }
    // Until MathJax first starts, the formulas would show as their source.
    if (!mathLoaded) qa.style.visibility = "hidden";
    // MathJax typesets one call at a time.
    typesetting = typesetting
      .then(() => mathReady)
      .then(() => {
        const mj = window.MathJax;
        if (mine !== shownCount || typeof mj?.typesetPromise !== "function") return;
        errors = [];
        mj.typesetClear();
        return mj.typesetPromise([qa]).then(
          () => post({ math: [...errors, ...unclosed()] }),
          (error) => post({ math: [{ tex: "", message: String(error?.message ?? error) }] }),
        );
      })
      .finally(() => {
        if (mine === shownCount) qa.style.visibility = "";
      });
  }

  function loadMathJax(text) {
    if (mathLoaded) return;
    mathLoaded = true;
    configureMathJax();
    const script = document.createElement("script");
    script.nonce = nonce;
    script.textContent = text;
    document.head.append(script);
    // Loaded, MathJax replaces the config with itself and calls pageReady;
    // if it didn't run, the cards still show, formulas as their source.
    if (!window.MathJax?.version) resolveMath();
  }

  addEventListener("message", (event) => {
    if (event.source !== parent) return;
    if (typeof event.data?.ankinoteMathJax === "string") loadMathJax(event.data.ankinoteMathJax);
    const content = event.data?.ankinotePreview;
    if (content) show(content);
  });

  function configureMathJax() {
    // The sandbox has no storage; MathJax's menu settings look for some.
    try {
      void window.localStorage;
    } catch {
      const none = { getItem: () => null, setItem() {}, removeItem() {} };
      Object.defineProperty(window, "localStorage", { value: none });
    }

    window.MathJax = {
      tex: {
        // The full build turns these on: they show a broken formula as its
        // source, or an unknown command in red, and never report either.
        packages: { "[-]": ["noerrors", "noundefined"] },
        inlineMath: [["\\(", "\\)"]],
        displayMath: [["\\[", "\\]"]],
        processEscapes: false,
        processEnvironments: false,
        processRefs: false,
        formatError(jax, error) {
          errors.push({ tex: jax.latex ?? "", message: error.message });
          return jax.formatError(error);
        },
      },
      svg: { fontCache: "local" },
      options: { enableMenu: false },
      startup: {
        typeset: false,
        pageReady: () => {
          resolveMath();
          return Promise.resolve();
        },
      },
    };
  }

  post({ ready: true });
})();
