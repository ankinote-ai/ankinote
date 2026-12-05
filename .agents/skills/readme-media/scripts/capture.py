"""Capture the README screenshots and demo GIF from a running AnkiNote web app.

Run against an isolated server (see ../SKILL.md):

    uv run --with playwright --with pillow python capture.py --base http://127.0.0.1:8931 --out OUT [--reader zh] [targets...]

Targets (default: all, in this order): wizard anki themes word stem reading phone device gif follow-up.
`wizard` saves and tests the Gemini key from GEMINI_KEY_FILE, which the
other targets need; `word`, `stem`, `device` and `gif` each spend one real generation,
`reading` and `phone` one Sort call each, `follow-up` a generation and a
rewrite. The card targets first set the scratch config to the reader's
languages and interface: by default an English speaker learning Spanish (every
README but the Simplified Chinese one); `--reader zh` a Chinese speaker
learning English in the Chinese interface, for `word stem reading phone gif`
only, saved as the `*-zh` files README.zh-CN.md shows.
`anki` needs AnkiConnect answering (fake_desktop.py) and any saved key.
Files land in OUT under their docs/img names; review them before copying.
"""

import argparse
import asyncio
import json
import os
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from playwright.async_api import Page, async_playwright

FOLLOW_UP_PROBLEM = (
    "How do you solve the Trapping Rain Water problem with two pointers?"
)
# Short enough to show whole in the phone's rewrite input.
FOLLOW_UP = "How would I come up with this myself?"


@dataclass(frozen=True)
class Reader:
    """Who a README set is for: card languages, interface, what the shots show."""

    suffix: str  # appended to each file name: "" or "-zh"
    native: str
    target: str
    ui: str
    word: str
    # A STEM problem in the native language, which the card answers in.
    stem: str
    reading: str
    # Words tapped in `reading`; few enough that the sorted list fits the
    # desktop shot down to the last item.
    marks: tuple[str, ...]
    # The list item the desktop shot points at (its words light up in the
    # text): the phrase the READMEs' From text bullet quotes.
    hover: str
    labels: dict[str, str]


READERS = {
    "es": Reader(
        suffix="",
        native="English",
        target="Spanish",
        ui="en",
        word="colibrí",
        stem=(
            "A ball is launched at 20 m/s at an angle of 30° above the horizontal. "
            "Ignoring air resistance (g = 10 m/s²), find the time of flight and the horizontal range."
        ),
        reading=(
            "Anoche no me apetecía salir, así que me quedé en casa y por fin me puse a leer "
            "la novela que me había prestado mi hermana. La trama era tan apasionante que "
            "perdí la noción del tiempo."
        ),
        # One word of "ponerse a" and "perder la noción del tiempo", which Sort
        # fills in, and plain words.
        marks=("apetecía", "puse", "prestado", "apasionante", "noción"),
        hover="perder la noción",
        labels={
            "word": "Word",
            "text": "From text",
            "words": "Words in the text",
            "sort": "Sort",
            "front": "Front",
            "back": "Back",
            "save": "Save",
            "save_card": "Save to Anki",
            "busy": "Generating",
            "discard": "Discard",
            "problem": "Problem",
        },
    ),
    "zh": Reader(
        suffix="-zh",
        native="Chinese(Simplified)",
        target="English",
        ui="zh-CN",
        word="firefly",
        stem=(
            "以 20 m/s 的初速度、与水平方向成 30° 角斜向上抛出一个小球，"
            "不计空气阻力（g = 10 m/s²），求小球的飞行时间和水平射程。"
        ),
        reading=(
            "I didn't feel like going out last night, so I stayed in and finally got around "
            "to the novel my sister had lent me. The plot was so gripping that I lost track of time."
        ),
        # Both words of "going out", as the hint advises; one word of "got
        # around to" and "lost track of", which Sort fills in.
        marks=("going", "out", "around", "lent", "gripping", "track"),
        hover="lose track of",
        labels={
            "word": "单词",
            "text": "文本取词",
            "words": "文中的词",
            "sort": "整理",
            "front": "正面",
            "back": "背面",
            "save": "保存",
            "save_card": "保存到 Anki",
            "busy": "正在生成",
            "discard": "丢弃",
            "problem": "题目",
        },
    ),
}
R = READERS["es"]  # set from --reader in main()


def done_js() -> str:
    # The card is ready: its Save button is up and nothing is generating.
    save, busy = json.dumps(R.labels["save_card"]), json.dumps(R.labels["busy"])
    return f"() => document.body.innerText.includes({save}) && !document.body.innerText.includes({busy})"


GEN_TIMEOUT = 180_000
GIF_FILTER = (
    "fps=12,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];"
    "[b][p]paletteuse=dither=bayer:bayer_scale=5:diff_mode=rectangle"
)


async def page(
    browser, base, path, *, width=1280, height=800, scale=2, scheme="light"
) -> Page:
    pg = await browser.new_page(
        viewport={"width": width, "height": height},
        device_scale_factor=scale,
        color_scheme=scheme,
        locale=R.ui,
    )
    await pg.goto(base + path)
    await pg.wait_for_timeout(1500)
    return pg


async def discard_sessions(pg: Page):
    # Earlier targets leave ready cards in the session list: discard them so
    # the shot starts empty (and the GIF's done_js() waits for its own card).
    discard = pg.get_by_role("button", name=R.labels["discard"])
    for _ in range(20):
        if not await discard.count():
            break
        await discard.first.click()
        await pg.wait_for_timeout(300)


async def shot_around(pg: Page, locator, out: Path, pad=16):
    await pg.mouse.move(0, 0)
    bb = await locator.bounding_box()
    assert bb, f"nothing to capture for {out.name}"
    await pg.screenshot(
        path=str(out),
        clip={
            "x": bb["x"] - pad,
            "y": bb["y"] - pad,
            "width": bb["width"] + 2 * pad,
            "height": bb["height"] + 2 * pad,
        },
    )


async def wizard(browser, base, out):
    # 1150px tall so step 1 fits down to Next; it is shot before the test, whose
    # results would push the provider picker out of view.
    key = Path(os.environ["GEMINI_KEY_FILE"]).read_text().strip()
    pg = await page(browser, base, "/wizard", height=1150)
    await pg.get_by_label("Gemini API key").fill(key)
    await pg.locator("body").click(position={"x": 5, "y": 700})
    await pg.mouse.move(0, 0)
    await pg.wait_for_timeout(300)
    await pg.screenshot(path=str(out / "wizard-api.png"))
    await pg.get_by_role("button", name="Test connection").click()
    await pg.wait_for_function(
        "() => [...document.querySelectorAll('button')].some(b => b.textContent.trim()==='Next' && !b.disabled)",
        timeout=60_000,
    )
    # The step saves the key on Next, not on the test.
    await pg.get_by_role("button", name="Next", exact=True).click()
    await pg.get_by_role("heading", name="Connect Anki").wait_for(timeout=15_000)
    await pg.close()


async def anki(browser, base, out):
    # Step 2 as a first-time user on the computer Anki runs on sees it:
    # Anki Desktop found, not connected yet.
    pg = await page(browser, base, "/wizard", height=1000)
    await pg.get_by_role("button", name="Next").click()
    await pg.locator(".tag.found").wait_for(timeout=15_000)
    await pg.wait_for_timeout(500)
    await pg.mouse.move(0, 0)
    await pg.screenshot(path=str(out / "wizard-anki-account.png"))
    await pg.close()


async def themes(browser, base, out):
    for scheme in ("light", "dark"):
        pg = await page(browser, base, "/settings/appearance", scheme=scheme)
        palette = pg.locator(
            "fieldset", has=pg.locator("legend", has_text="Palette")
        ).first
        # The legend is screen-reader only now: frame from the grid down to the
        # note under it, not the fieldset, whose box starts above the grid.
        grid, note = palette.locator(".grid"), palette.locator(".note")
        await pg.mouse.move(0, 0)
        g, n = await grid.bounding_box(), await note.bounding_box()
        assert g and n, "palette grid or note not found"
        pad, top = 16, 6  # the heading above sits close: keep it out
        await pg.screenshot(
            path=str(out / f"themes-{scheme}.png"),
            clip={
                "x": g["x"] - pad,
                "y": g["y"] - top,
                "width": g["width"] + 2 * pad,
                "height": n["y"] + n["height"] - g["y"] + pad + top,
            },
        )
        await pg.close()


async def showcase(browser, base, out, kind):
    await set_languages(browser, base)
    # Tall viewport so the whole back of the card renders without scrolling.
    pg = await page(browser, base, "/", height=3200)
    await discard_sessions(pg)
    await pg.get_by_role(
        "radio", name="STEM" if kind == "stem" else R.labels["word"], exact=True
    ).first.click()
    if kind == "stem":
        await pg.wait_for_timeout(500)
        await pg.get_by_role("radio", name=R.labels["problem"], exact=True).click()
    await pg.locator("textarea:visible").first.fill(
        R.stem if kind == "stem" else R.word
    )
    await pg.locator("button.primary[type=submit]:visible").first.click()
    await pg.wait_for_function(done_js(), timeout=GEN_TIMEOUT)
    await pg.wait_for_timeout(3000)
    await pg.get_by_role("radio", name=R.labels["back"], exact=True).click()
    await pg.wait_for_timeout(3000)
    await shot_around(
        pg,
        pg.locator(".preview").first,
        out / f"showcase-{'stem' if kind == 'stem' else 'word'}{R.suffix}.png",
    )
    await pg.close()


async def reading(browser, base, out):
    # From text: the reader with its marks and the sorted list beside it.
    # Wide enough that the list sits next to the text; spends one Sort call.
    await set_languages(browser, base)
    pg = await page(browser, base, "/", width=1440, height=860)
    await discard_sessions(pg)
    await mark_and_sort(pg)
    await pg.wait_for_timeout(800)
    # Light up the phrase's words in the text, as a pointer over it does.
    # The item's text sits in an input, which has_text doesn't read.
    items = pg.locator("section.list li.item")
    values = await items.evaluate_all(
        "els => els.map(e => [...e.querySelectorAll('input')].map(i => i.value).join(' '))"
    )
    hits = [i for i, v in enumerate(values) if R.hover in v]
    assert hits, f"no list item holds {R.hover!r}: {values}"
    await items.nth(hits[0]).hover()
    await pg.wait_for_timeout(300)
    await pg.screenshot(path=str(out / f"from-text{R.suffix}.png"))
    await pg.close()


async def mark_and_sort(pg: Page):
    # From text: paste the passage, tap the marks, wait for the sorted list.
    await pg.get_by_role("radio", name=R.labels["text"], exact=True).click()
    box = pg.locator("textarea:visible").first
    await box.fill(R.reading)
    await box.press("Control+Enter")
    words = pg.get_by_role("group", name=R.labels["words"])
    for word in R.marks:
        await words.get_by_role("button", name=word, exact=True).click()
    await pg.get_by_role("button", name=R.labels["sort"], exact=False).first.click()
    await pg.locator("section.list").wait_for(timeout=GEN_TIMEOUT)


async def phone_page(browser, base) -> Page:
    """Generate on a phone: one column that scrolls, preview above the input."""
    pg = await browser.new_page(
        viewport={"width": 390, "height": 844},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
        color_scheme="light",
        locale=R.ui,
    )
    await pg.goto(base + "/")
    await pg.wait_for_timeout(1500)
    return pg


async def phone_shot(pg: Page, out: Path):
    # One phone screen from the top of the preview pane.
    await pg.locator("[data-area=preview]").evaluate(
        "el => { el.scrollIntoView({block: 'start'}); window.scrollBy(0, -4); }"
    )
    await pg.wait_for_timeout(800)
    await pg.screenshot(path=str(out))


async def phone(browser, base, out):
    # From text: the reader with its marks, the sorted list below it.
    await set_languages(browser, base)
    pg = await phone_page(browser, base)
    await mark_and_sort(pg)
    await phone_shot(pg, out / f"phone-text{R.suffix}.png")
    await pg.close()


async def device(browser, base, out):
    # The word card's back in night mode, alone at a phone's width, framed as
    # the AnkiMobile shots are (780 px wide, no app chrome): the card frame is
    # lifted over the page. Spends one generation.
    # Generated at desktop width (a phone's word input is one line, not the
    # textarea), then narrowed.
    await set_languages(browser, base)
    pg = await page(browser, base, "/", scheme="dark")
    await discard_sessions(pg)
    await pg.get_by_role("radio", name=R.labels["word"], exact=True).first.click()
    await pg.locator("textarea:visible").first.fill(R.word)
    await pg.locator("button.primary[type=submit]:visible").first.click()
    await pg.wait_for_function(done_js(), timeout=GEN_TIMEOUT)
    await pg.wait_for_timeout(3000)
    await pg.get_by_role("radio", name=R.labels["back"], exact=True).click()
    await pg.wait_for_timeout(2000)
    await pg.set_viewport_size({"width": 390, "height": 655})
    await pg.wait_for_timeout(1000)
    await pg.locator(".preview iframe").first.evaluate(
        "el => { el.style.position = 'fixed'; el.style.inset = '0 auto auto 0';"
        " el.style.width = '390px'; el.style.minHeight = '655px'; el.style.border = '0';"
        " el.style.zIndex = '2147483647'; }"
    )
    await pg.wait_for_timeout(1500)
    await pg.screenshot(path=str(out / f"device-word-night{R.suffix}.png"))
    await pg.close()


async def set_languages(browser, base):
    # The reader's interface and card languages; card labels follow the
    # native language, not the interface's.
    pg = await page(browser, base, "/settings/languages")
    resp = await pg.request.patch(base + "/api/settings", data={"ui_language": R.ui})
    assert resp.ok, f"ui_language {R.ui}: {resp.status}"
    await pg.reload()
    await pg.wait_for_timeout(1500)
    for name, value in (("native", R.native), ("target", R.target)):
        await pg.locator(
            "label.opt", has=pg.locator(f"input[name={name}][value='{value}']")
        ).click()
        await pg.wait_for_timeout(300)
    save = pg.get_by_role("button", name=R.labels["save"], exact=True)
    if await save.is_enabled():  # disabled when these are already saved
        await save.click()
        await pg.wait_for_timeout(1000)
    await pg.close()


# Rosé Pine Dawn "love", around the rewrite input, type and button.
BOX_JS = """() => {
  const f = document.querySelector('form.rewrite');
  const rs = [...f.querySelectorAll('input, select, button')].map(e => e.getBoundingClientRect());
  const pad = 8, x0 = Math.min(...rs.map(r => r.left)) - pad, y0 = Math.min(...rs.map(r => r.top)) - pad;
  const x1 = Math.max(...rs.map(r => r.right)) + pad, y1 = Math.max(...rs.map(r => r.bottom)) + pad;
  const d = document.createElement('div');
  d.id = 'rewrite-box';
  Object.assign(d.style, {position: 'fixed', left: x0 + 'px', top: y0 + 'px', width: x1 - x0 + 'px',
    height: y1 - y0 + 'px', border: '4px solid #b4637a', borderRadius: '12px', boxSizing: 'border-box',
    pointerEvents: 'none', zIndex: 9999});
  document.body.appendChild(d);
}"""
BUSY_JS = "() => !/Rewriting|Generating/.test(document.body.innerText)"


async def follow_up(browser, base, out):
    # On a phone: the solution card, the follow-up in the rewrite box, the
    # card it becomes; spends one generation and one rewrite.
    await set_languages(browser, base)
    pg = await phone_page(browser, base)
    await discard_sessions(pg)
    await pg.get_by_role("radio", name="STEM", exact=True).first.click()
    await pg.wait_for_timeout(500)
    # Auto: a "how do you…" question comes back as a Procedure card.
    await pg.locator("textarea:visible").first.fill(FOLLOW_UP_PROBLEM)
    await pg.locator("button.primary[type=submit]:visible").first.click()
    await pg.wait_for_function(done_js(), timeout=GEN_TIMEOUT)
    await pg.wait_for_timeout(3000)
    shots = [out / f"follow-up-{i}.png" for i in (1, 2, 3)]
    await back_shot(pg, shots[0])
    form = pg.locator("form.rewrite")
    ask = form.get_by_label("Rewrite with AI")
    await ask.fill(FOLLOW_UP)
    await ask.evaluate(
        "el => { el.setSelectionRange(0, 0); el.scrollLeft = 0; el.blur(); }"
    )
    await pg.locator("form.rewrite + .actions").evaluate(
        "el => el.scrollIntoView({block: 'end'})"
    )
    await pg.wait_for_timeout(500)
    await pg.evaluate(BOX_JS)
    await work_shot(pg, shots[1])
    await pg.evaluate("() => document.getElementById('rewrite-box').remove()")
    await form.locator("button[type=submit]").click()
    await pg.wait_for_function(f"() => !({BUSY_JS})()", timeout=15_000)
    await pg.wait_for_function(BUSY_JS, timeout=GEN_TIMEOUT)
    await pg.wait_for_timeout(3000)
    await back_shot(pg, shots[2])
    await pg.close()
    compose_panels(shots, out / "stem-follow-up.png")


async def back_shot(pg: Page, out: Path):
    # The card's back (question, summary, steps) from its top.
    await pg.get_by_role("radio", name="Back", exact=True).click()
    await pg.wait_for_timeout(1500)
    await pg.locator(".preview").first.evaluate(
        "el => { el.scrollIntoView({block: 'start'}); window.scrollBy(0, -16); }"
    )
    await pg.wait_for_timeout(800)
    await work_shot(pg, out)


async def work_shot(pg: Page, out: Path):
    # Below the app bar, which stays put above the scrolling work area.
    top = await pg.locator(".work").evaluate("el => el.getBoundingClientRect().top")
    vp = pg.viewport_size
    assert vp
    clip = {"x": 0, "y": top, "width": vp["width"], "height": vp["height"] - top}
    await pg.screenshot(path=str(out), clip=clip)


def compose_panels(shots: list[Path], dest: Path, width=520, gap=64, height=1700):
    """Three phone shots side by side, chevrons between, 256 colours.

    The middle shot keeps its bottom (the rewrite box), the others their top.
    """
    from PIL import Image, ImageDraw

    panels = []
    for i, path in enumerate(shots):
        im = Image.open(path).convert("RGB")
        top = im.height - height if i == 1 else 0
        im = im.crop((0, top, im.width, top + height))
        panels.append(
            im.resize((width, round(height * width / im.width)), Image.LANCZOS)
        )
    h = panels[0].height
    canvas = Image.new("RGBA", (3 * width + 2 * gap, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    for i, panel in enumerate(panels):
        mask = Image.new("L", panel.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(
            (0, 0, width - 1, h - 1), radius=18, fill=255
        )
        x = i * (width + gap)
        canvas.paste(panel, (x, 0), mask)
        draw.rounded_rectangle(
            (x, 0, x + width - 1, h - 1), radius=18, outline=(206, 202, 205), width=2
        )
        if i < 2:
            cx, cy = x + width + gap // 2, h // 2
            draw.line(
                [(cx - 8, cy - 16), (cx + 8, cy), (cx - 8, cy + 16)],
                fill=(180, 99, 122),
                width=5,
            )
    canvas.quantize(256, method=Image.Quantize.FASTOCTREE).save(dest, optimize=True)


async def gif(browser, base, out):
    frames = out / "gif-frames"
    frames.mkdir(parents=True, exist_ok=True)
    log, phase, state = [], ["idle"], {"stop": False}
    await set_languages(browser, base)
    pg = await page(browser, base, "/", scale=1)
    await discard_sessions(pg)
    await pg.mouse.move(1270, 790)

    async def grab():
        i = 0
        while not state["stop"]:
            t = time.monotonic()
            try:
                await pg.screenshot(path=str(frames / f"{i:05d}.png"))
            except Exception:
                await asyncio.sleep(0.05)
                continue
            log.append({"i": i, "t": t, "phase": phase[0]})
            i += 1
            await asyncio.sleep(0.04)

    task = asyncio.create_task(grab())
    await asyncio.sleep(1.2)
    phase[0] = "type"
    box = pg.locator("textarea:visible").first
    await box.click()
    await asyncio.sleep(0.4)
    await box.type(R.word, delay=120)
    await asyncio.sleep(0.8)
    await pg.keyboard.press("Control+Enter")
    phase[0] = "wait"
    await pg.wait_for_function(done_js(), timeout=GEN_TIMEOUT)
    phase[0] = "front"
    await asyncio.sleep(2.0)
    await pg.get_by_role("radio", name=R.labels["back"], exact=True).click()
    phase[0] = "back"
    await asyncio.sleep(1.5)
    await pg.mouse.move(680, 450)
    phase[0] = "scroll"
    for _ in range(45):
        await pg.mouse.wheel(0, 40)
        await asyncio.sleep(0.07)
    await asyncio.sleep(1.5)
    for _ in range(15):
        await pg.mouse.wheel(0, -160)
        await asyncio.sleep(0.05)
    await asyncio.sleep(0.5)
    phase[0] = "end"
    await pg.get_by_role("radio", name=R.labels["front"], exact=True).click()
    await asyncio.sleep(2.0)
    state["stop"] = True
    await task
    await pg.close()

    # Real timing, except the generation wait, squeezed to ~2.5 s.
    wait = [x for x in log if x["phase"] == "wait"]
    squeeze = 2.5 / max(wait[-1]["t"] - wait[0]["t"], 0.1) if wait else 1.0
    lines = []
    for a, b in zip(log, log[1:] + [None]):
        d = (b["t"] - a["t"]) if b else 1.5
        lines.append(
            f"file '{a['i']:05d}.png'\nduration {d * (squeeze if a['phase'] == 'wait' else 1):.4f}\n"
        )
    lines.append(f"file '{log[-1]['i']:05d}.png'\n")
    (frames / "concat.txt").write_text("".join(lines))
    await asyncio.to_thread(
        subprocess.run,
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(frames / "concat.txt"),
            "-vf",
            GIF_FILTER,
            "-loop",
            "0",
            str(out / f"demo-hero{R.suffix}.gif"),
        ],
        check=True,
    )
    (frames / "log.json").write_text(json.dumps(log))


# The targets each reader's set has its own copy of; the rest are shared.
READER_TARGETS = ("word", "stem", "reading", "phone", "gif")
TARGETS = {
    "wizard": wizard,
    "anki": anki,
    "themes": themes,
    "word": lambda b, base, out: showcase(b, base, out, "word"),
    "stem": lambda b, base, out: showcase(b, base, out, "stem"),
    "reading": reading,
    "phone": phone,
    "device": device,
    "gif": gif,
    "follow-up": follow_up,
}


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8931")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--reader", choices=READERS, default="es")
    ap.add_argument(
        "targets", nargs="*", help=f"any of {', '.join(TARGETS)} (default: all)"
    )
    args = ap.parse_args()
    args.targets = args.targets or list(
        TARGETS if READERS[args.reader] is READERS["es"] else READER_TARGETS
    )
    if unknown := set(args.targets) - set(TARGETS):
        ap.error(f"unknown targets: {', '.join(sorted(unknown))}")
    global R
    R = READERS[args.reader]
    if R.suffix and (other := set(args.targets) - set(READER_TARGETS)):
        ap.error(
            f"--reader {args.reader} covers only {' '.join(READER_TARGETS)}: not {', '.join(sorted(other))}"
        )
    args.out.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch()
        for name in args.targets:
            print(f"capturing {name}…", flush=True)
            await TARGETS[name](browser, args.base, args.out)
        await browser.close()


asyncio.run(main())
