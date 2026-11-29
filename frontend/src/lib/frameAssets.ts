/**
 * Everything the card preview frame shows is fetched here, by the app page,
 * and handed over inline.
 *
 * The frame is sandboxed without same-origin, so the browser sends its own
 * requests without the app's cookies. Behind a login gateway (a reverse proxy
 * or NAS portal) those requests get a 401 or a redirect, and the card shows
 * without its picture, fonts or formulas. Requests from this page carry the
 * cookies, so the frame never has to make one.
 */

/**
 * Fetched files by key, least recently used dropped first once their text
 * passes `limit` characters (a `data:` URI is ASCII: a byte each). A draft's
 * media URL changes with each revision, so without a limit a long session
 * keeps every picture it ever showed. The newest file stays even if it alone
 * is over the limit; a failure isn't kept.
 */
export class AssetCache {
  #files = new Map<string, { text: Promise<string>; size: number }>();
  #size = 0;

  constructor(readonly limit: number) {}

  /** Characters held by the files that have arrived. */
  get size(): number {
    return this.#size;
  }

  get(key: string, make: () => Promise<string>): Promise<string> {
    const hit = this.#files.get(key);
    if (hit) {
      this.#files.delete(key); // most recently used goes last
      this.#files.set(key, hit);
      return hit.text;
    }
    const entry = { text: make(), size: 0 };
    this.#files.set(key, entry);
    entry.text.then(
      (text) => {
        if (this.#files.get(key) !== entry) return;
        entry.size = text.length;
        this.#size += entry.size;
        this.#trim(key);
      },
      () => {
        if (this.#files.get(key) === entry) this.#files.delete(key); // may work next time
      },
    );
    return entry.text;
  }

  #trim(keep: string) {
    for (const [key, entry] of this.#files) {
      if (this.#size <= this.limit) return;
      if (key === keep) continue;
      this.#files.delete(key);
      this.#size -= entry.size;
    }
  }
}

/** Generous for a session's fonts and pictures, far below "hundreds of MB". */
const cache = new AssetCache(64 * 1024 * 1024);

function toDataUri(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(blob);
  });
}

/**
 * A same-origin file as a `data:` URI (its own URL when it can't be fetched).
 * A failure isn't kept: the next card asks again.
 */
export async function dataUri(url: string): Promise<string> {
  try {
    return await cache.get(`data:${url}`, async () => {
      const response = await fetch(url, { credentials: "same-origin" });
      if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
      return await toDataUri(await response.blob());
    });
  } catch {
    return url;
  }
}

/** The page's own paths only: `/api/...`, not other sites or protocols. */
const APP_PATH = /^\/(?!\/)/;

async function replaceAsync(
  text: string,
  pattern: RegExp,
  make: (url: string) => Promise<string>,
  group: number,
): Promise<string> {
  const matches = [...text.matchAll(pattern)];
  const uris = await Promise.all(matches.map((m) => make(m[group]!)));
  let at = 0;
  let out = "";
  matches.forEach((m, i) => {
    const start = m.index + m[0].indexOf(m[group]!);
    out += text.slice(at, start) + uris[i];
    at = start + m[group]!.length;
  });
  return out + text.slice(at);
}

/** Card CSS with its app-served fonts and images inlined. */
export function inlineCss(css: string): Promise<string> {
  return replaceAsync(
    css,
    /url\(\s*(["']?)(\/[^"')\s]+)\1\s*\)/g,
    (url) => (APP_PATH.test(url) ? dataUri(url) : Promise.resolve(url)),
    2,
  );
}

/** Card HTML with its app-served `<img>` sources inlined. */
export function inlineImages(html: string): Promise<string> {
  return replaceAsync(
    html,
    /<img\b[^>]*?\bsrc=(["'])(\/[^"']+)\1/gi,
    (url) => (APP_PATH.test(url) ? dataUri(url) : Promise.resolve(url)),
    2,
  );
}

/** The MathJax script's text, to put in the frame's own page. */
export function mathjaxSource(url: string): Promise<string> {
  return cache.get(`script:${url}`, async () => {
    const response = await fetch(url, { credentials: "same-origin" });
    if (!response.ok) throw new Error(`MathJax: HTTP ${response.status}`);
    // A script can't hold the end tag of the element that carries it.
    return (await response.text()).replaceAll("</script", "<\\/script");
  });
}
