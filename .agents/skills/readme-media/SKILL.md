---
name: readme-media
description: Recapture the README screenshots and demo GIF in docs/img from the web UI. Use when the UI changed and the README images are out of date.
---

# README media

`docs/img` holds the README images; the READMEs reference them by
filename, so replacing the files is enough. [`scripts/capture.py`](scripts/capture.py)
produces every one of them; this file covers what the script can't do.

Card images come in two sets, by reader. Every README but one shows the
plain names (an English speaker learning Spanish, English interface);
`README.zh-CN.md` shows `*-zh` files (a Chinese speaker learning English,
Chinese interface), captured with `--reader zh` (`word stem reading phone
gif`; the `device-*-zh` AnkiMobile shots, `stem-diagrams-zh` and
`stem-follow-up-zh` aren't captured). Each reader's STEM problem is in their own language, so
the card answers in it. The card targets set the reader's languages and
interface first. Themes and wizard are shared.

The capture is routine work for a smaller model. In a session on a larger
one, get the key file first (step 1 needs the user), then hand the rest to a
subagent on a smaller model with this file and the targets to redo. It
checks and copies the images, cleans up, and reports which files changed.

| File | What it shows |
| --- | --- |
| `demo-hero.gif` | Generate: type a word, Ctrl+Enter, card front, Back, scroll, Front (960×600) |
| `showcase-word.png`, `showcase-stem.png` | The `.preview` block on the Back side, whole card. Out of the READMEs since 2026-12-05, kept for older releases' PyPI pages (README.md loads images from `main`) |
| `from-text.png` | Generate → From text: marked words and the sorted list beside them (1440×860) |
| `phone-text.png` | Generate on a phone (390×844 @3×): From text with its list, one screen from the top of the preview. Out of the READMEs, kept like `showcase-*` |
| `device-word-night.png` | `device`: the word card's back in night mode, alone at 390 px wide @2× (780×1310; `device-stem.png` is cropped to the same height), framed like the AnkiMobile shots |
| `device-stem.png`, `device-*-zh.png` | Not captured: the user's AnkiMobile screenshots (status bar and answer buttons cropped, 780 px wide; full colour for the word card's picture, 256 colours for STEM). The What You Get row pairs a word card with a STEM card at the same width, so keep them about as tall |
| `stem-diagrams.png` | Not captured: six diagrams from a card-text-check diagram run (`render_diagrams.py`, the default `gemini-3.1-flash-lite-image`), one subject each, laid out 3×2 on white (1600×606). Redraw only after a diagram prompt change, and keep the model named in the six captions current |
| `stem-follow-up.png` | Generate on a phone (390×844 @3×), card back, below the app bar: the solution card, the rewrite input + type + button boxed in Rosé Pine Dawn love `#b4637a`, the rewritten card; three 520 px panels, 256 colours |
| `stem-follow-up-zh.png` | Not captured: the user's phone screenshots of the same rewrite in the Chinese UI, laid out like `stem-follow-up.png` (`compose_panels` in the script) |
| `themes-light.png`, `themes-dark.png` | Settings → Appearance, the Palette fieldset |
| `wizard-api.png`, `wizard-anki-account.png` | Wizard steps 1–2, 1280×1150 and 1280×1000; step 2 with Anki Desktop found, not yet connected |

## Run an isolated server

Never point the capture at the user's own config or their compose stacks.

1. A real generation needs a Gemini key with billing (for the pictures).
   The repo's `.env` has one as `GEMINI_API_KEY`, but reading `.env` may be
   denied: ask the user to copy it into a scratch key file with a `!`
   command (`grep … | cut -d= -f2- > <key file>`), which keeps the key out of
   the conversation.
2. `make web-build`, then `uv build --wheel -o <scratch>/wheel` and run the
   server from that wheel in a scratch directory:
   `uv run --no-project --isolated --with <wheel> ankinote-web --port 8931`,
   with `XDG_CONFIG_HOME` and `XDG_DATA_HOME` pointing at fresh scratch
   directories (in a small script if the shell refuses `XDG_*` on the
   command line). Not `uv run ankinote-web` from the checkout: `config.py`'s
   `load_dotenv()` walks up from its own file and finds the repo's `.env`
   (from a worktree too), whose `ANKI_BACKEND` and paths then leak into the
   shots. Port 8765 is AnkiConnect's. A fresh config opens the wizard in
   English, which the script's selectors assume; `/api/anki` should report
   `"chosen": false`.
3. `GEMINI_KEY_FILE=<key file> uv run --with playwright --with pillow python
   .agents/skills/readme-media/scripts/capture.py --out <scratch dir>`.
   Run `wizard` first (it tests the key and saves it with Next); pass target
   names to redo only some images. For the README shots, set the text model
   the user names in the scratch `settings.json`: the active profile under
   `text_providers` gets `model` (with its LiteLLM prefix, `gemini/…`) and
   an empty `preset`, or the preset puts its own back. Restart the server, which
   reads settings only at start.
   Chinese text needs a proportional CJK font that the app's stack names
   (Noto Sans SC): without one, Chromium falls back to whatever is
   installed, here a monospace font with wide gaps. If `fc-list :lang=zh`
   lacks it, put the font file in scratch and run the capture with
   `FONTCONFIG_FILE` pointing at a config that includes
   `/etc/fonts/fonts.conf` plus that directory.
4. `anki` (step 2) needs AnkiConnect answering at the server's
   `ANKI_CONNECT_URL` (default `localhost:8765`). Unless the user's own Anki
   is there, run `uv run python .agents/skills/readme-media/scripts/fake_desktop.py
   <scratch dir>` in the background first: a throwaway collection behind the
   test suite's AnkiConnect fake. Any saved key gets past step 1, so `anki`
   alone needs no real key.

## Check before copying

Look at every output; the script can't judge content. Redo a target if a
generated card is weak (no picture, odd example) or a layout is cut off.
If a selector times out, the UI changed: read the current labels in
`frontend/src/lib/locales/en.json` (the STEM chip that was "Example" is now
"Problem") and update the script with the fix. When the UI moved enough
that a shot frames the wrong thing, change the script, not just the image.

Copy the files into `docs/img` under the same names. If the content changed
meaningfully, update the alt text in all six READMEs. `README.md` loads the
images from `raw.githubusercontent.com/.../main`, so they appear only after a
push.

## Clean up

Stop the server (and `fake_desktop.py`) by its background task or PID: `pkill -f ankinote-web`
also matches your own shell command, which kills it before the next step
runs, and the user's containers run `ankinote-web` too. Then delete the key
file and the scratch `settings.json` (it now holds the key).
