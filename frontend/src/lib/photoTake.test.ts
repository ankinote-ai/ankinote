import { beforeEach, describe, expect, it, vi } from "vitest";

const api = vi.hoisted(() => ({ transcribe: vi.fn() }));
vi.mock("./api", async (original) => ({ ...(await original<typeof import("./api")>()), api }));
vi.mock("./picture", async (original) => ({
  ...(await original<typeof import("./picture")>()),
  readPicture: vi.fn(async () => ({ data: "eA==", mime: "image/jpeg", url: "data:image/jpeg;base64,eA==" })),
}));

const { Photo } = await import("./photo.svelte");
const FILE = new File(["x"], "page.jpg", { type: "image/jpeg" });

beforeEach(() => api.transcribe.mockReset());

describe("Photo.take", () => {
  it("ticks the only usable sentence, so Generate is all that's left", async () => {
    api.transcribe.mockResolvedValue({ status: "partial", text: "It … rained. We stayed home." });
    const photo = new Photo();

    expect(await photo.take(FILE)).toBe(true);
    expect(photo.checked).toEqual({ 1: true });
    expect(photo.count).toBe(1);
  });

  it("ticks nothing when there is a choice to make", async () => {
    api.transcribe.mockResolvedValue({ status: "ok", text: "It rained. We stayed home." });
    const photo = new Photo();

    await photo.take(FILE);
    expect(photo.count).toBe(0);
  });

  it("keeps the photo and the reason when it can't be read", async () => {
    api.transcribe.mockResolvedValue({ status: "no_text", text: "" });
    const photo = new Photo();

    expect(await photo.take(FILE)).toBe(false);
    expect(photo.active).toBe(true);
    expect(photo.state).toBe("no_text");
  });

  it("drops the answer about a photo already replaced", async () => {
    let answer!: (value: unknown) => void;
    api.transcribe.mockReturnValueOnce(new Promise((resolve) => (answer = resolve)));
    const photo = new Photo();

    const first = photo.take(FILE);
    await vi.waitFor(() => expect(api.transcribe).toHaveBeenCalled());
    photo.clear();
    answer({ status: "ok", text: "Too late." });

    expect(await first).toBe(false);
    expect(photo.active).toBe(false);
  });

  it("only keeps a STEM question's photo: the card model reads it, not the transcriber", async () => {
    const photo = new Photo(false);

    expect(await photo.take(FILE)).toBe(true);
    expect(api.transcribe).not.toHaveBeenCalled();
    expect(photo.picture?.mime).toBe("image/jpeg");
    expect(photo.state).toBeNull();
    expect(photo.active).toBe(true);
  });
});
