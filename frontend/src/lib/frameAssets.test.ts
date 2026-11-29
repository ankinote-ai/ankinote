import { afterEach, describe, expect, it, vi } from "vitest";

import { AssetCache, dataUri } from "./frameAssets";

class FakeReader {
  result: string | null = null;
  onload: (() => void) | null = null;
  onerror: (() => void) | null = null;
  error = null;
  readAsDataURL() {
    this.result = "data:font/woff2;base64,AAAA";
    queueMicrotask(() => this.onload?.());
  }
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("dataUri", () => {
  it("tries a failed fetch again instead of keeping the failure", async () => {
    vi.stubGlobal("FileReader", FakeReader);
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(new Response("", { status: 401 }))
      .mockResolvedValueOnce(new Response("font"));
    vi.stubGlobal("fetch", fetch);

    // A login gateway's one-off 401: the frame can't load the raw URL either.
    expect(await dataUri("/api/fonts/a.woff2")).toBe("/api/fonts/a.woff2");
    expect(await dataUri("/api/fonts/a.woff2")).toBe("data:font/woff2;base64,AAAA");
    expect(fetch).toHaveBeenCalledTimes(2);
  });

  it("fetches a file once it worked", async () => {
    vi.stubGlobal("FileReader", FakeReader);
    const fetch = vi.fn().mockResolvedValue(new Response("font"));
    vi.stubGlobal("fetch", fetch);

    await dataUri("/api/fonts/b.woff2");
    await dataUri("/api/fonts/b.woff2");

    expect(fetch).toHaveBeenCalledTimes(1);
  });

  it("tries again after a network error", async () => {
    vi.stubGlobal("FileReader", FakeReader);
    const fetch = vi
      .fn()
      .mockRejectedValueOnce(new TypeError("network"))
      .mockResolvedValueOnce(new Response("font"));
    vi.stubGlobal("fetch", fetch);

    expect(await dataUri("/api/fonts/c.woff2")).toBe("/api/fonts/c.woff2");
    expect(await dataUri("/api/fonts/c.woff2")).toBe("data:font/woff2;base64,AAAA");
  });
});

describe("AssetCache", () => {
  const text = (n: number) => () => Promise.resolve("x".repeat(n));

  it("drops the least recently used files once over its limit", async () => {
    const cache = new AssetCache(10);
    await cache.get("a", text(4));
    await cache.get("b", text(4));
    await cache.get("a", text(4)); // a is used again; b is now the oldest
    await cache.get("c", text(4));

    const make = vi.fn(text(4));
    await cache.get("a", make);
    expect(make).not.toHaveBeenCalled();
    await cache.get("b", make);
    expect(make).toHaveBeenCalledTimes(1);
    expect(cache.size).toBeLessThanOrEqual(10);
  });

  it("keeps a file larger than the limit until the next one", async () => {
    const cache = new AssetCache(10);
    expect(await cache.get("big", text(20))).toHaveLength(20);
    const make = vi.fn(text(20));
    await cache.get("big", make);
    expect(make).not.toHaveBeenCalled();

    await cache.get("small", text(2));
    expect(cache.size).toBe(2);
  });

  it("shares a fetch still on its way", async () => {
    const cache = new AssetCache(10);
    const make = vi.fn(text(4));
    await Promise.all([cache.get("a", make), cache.get("a", make)]);
    expect(make).toHaveBeenCalledTimes(1);
  });
});
