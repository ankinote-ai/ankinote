# Configuration, Providers & Languages

All API keys and app settings stay on your machine in `~/.config/ankinote/settings.json` (respecting `XDG_CONFIG_HOME`). Both the Web UI and the `ankinote` CLI share this file.

## AI Providers

| Capability | Built-in Presets & Compatibility |
| --- | --- |
| **Text Generation** | Gemini, OpenAI, Claude, DeepSeek, Alibaba Cloud Bailian, Volcengine Ark, Command Code, Vercel AI Gateway, or any OpenAI-compatible endpoint (via `litellm`) |
| **Image Generation** | Gemini, OpenAI (`gpt-image`), Alibaba Cloud Bailian, Volcengine Ark, Volcengine Agent Plan, Vercel AI Gateway, fal.ai |
| **Text-to-Speech** | Gemini TTS, OpenAI TTS, Alibaba Cloud Bailian, Doubao Speech, Volcengine Agent Plan, Vercel AI Gateway, Google Cloud TTS |

- **One key is enough:** A single Google AI Studio (Gemini) API key covers text, illustrations/knowledge card diagrams (using the low-cost `gemini-3.1-flash-lite-image` model by default), and speech. A text-only key still generates full text cards without media.
- **Tested models & prompt caching:** Every card type is tested on real output from Gemini, OpenAI, DeepSeek, Claude, Alibaba Cloud Bailian, and Volcengine Ark, down to each provider's cheapest model. Prompt caching is enabled on OpenAI, DeepSeek, and Claude to keep input costs down. Any OpenAI-compatible endpoint works via `litellm`, though it is not routinely measured.
- **Volcengine Agent Plan:** one plan key draws pictures (Seedream) and reads audio (Doubao TTS). The plan's text models may only be used from AI coding tools, so card text comes from another provider.
- **Media behavior:** When an image or speech provider is configured, every eligible card receives media automatically. To disable images or audio, turn them off once in **Settings → Models**.

### Alibaba Cloud Bailian

For mainland China, where Gemini, OpenAI and Claude can't be reached: one pay-as-you-go API key from the Bailian console, **China (Beijing)** region, covers text (`qwen3.8-flash`), pictures (`qwen-image-3.0`) and speech (`qwen-audio-3.1-tts-flash`). It is the recommended provider when the interface is in Simplified Chinese. Token Plan and Coding Plan keys (`sk-sp-…`) won't work: their terms limit them to coding and agent tools.

### Volcengine Ark and Doubao Speech

Also for mainland China. A pay-as-you-go API key from the Volcengine Ark console (**China North 2, Beijing**) covers text (`deepseek-v4-1-flash-261017`) and pictures (`doubao-seedream-5-0-flash-260915`); turn both models on under Activation management first. Audio comes from Doubao Speech (`seed-tts-2.0`), a separate product with its own API key from the speech console: choose it on the audio row. Ark's Agent Plan and Coding Plan keys won't work: their terms limit them to AI coding tools.

### Vercel AI Gateway and Command Code

One Vercel AI Gateway key covers text (`deepseek/deepseek-v4.1-flash`), pictures (`bfl/flux-3-image-klein`, about $0.009 each) and audio (`openai/tts-1`; `microsoft/mai-voice-2-flash` costs the same and is told the target locale, so its English is General American, but it has no Japanese voice and uses `openai/tts-1` for Japanese). Vercel gives $5 of free credit a month for pictures and audio; text is paid from its Token Pass. Audio goes through the speech endpoint of Vercel's AI SDK protocol, since the gateway has no OpenAI-style `/audio/speech`.

Command Code's Provider API serves text only (`deepseek/deepseek-v4.1-flash`); each card run sends its own session id, which the API requires.

### Google Cloud TTS

Google Cloud TTS requires its own Google Cloud API key restricted to the **Cloud Text-to-Speech API**, with billing enabled on the project (even when staying within Google's free monthly allowance). A Google AI Studio key only covers the Gemini API and will not work for Google Cloud TTS.

Choose it from the **Audio** row (**Set up** or **Change**) in the Setup Wizard or **Settings → Models**; the step-by-step instructions appear there.

## Supported Languages & Accents

AnkiNote only offers language pairs whose word, phrase, and sentence cards have passed real-model card checks:

| Learning | Explained in |
| --- | --- |
| English (American) | Chinese (Simplified), Chinese (Traditional), Japanese, Korean, Spanish, and simple English (beta, word and phrase cards only) |
| Spanish (Latin American) | English, Chinese (Simplified), Chinese (Traditional), Japanese, Korean |
| French (France) | English, Chinese (Simplified), Chinese (Traditional) |
| German (Germany) | English, Chinese (Simplified), Chinese (Traditional) |
| Japanese | English, Chinese (Simplified), Chinese (Traditional) |
| Korean | English, Chinese (Simplified), Chinese (Traditional) |
| Chinese (Simplified, Mandarin; pinyin on the word or phrase learned) | English, Korean |

More target languages follow once their cards pass review. Picking words **From text** works for English and Spanish only so far.

- **Pronunciation accents:** English cards teach American English, Spanish cards Latin American Spanish, French cards the French of France and German cards the German of Germany. Google Cloud TTS uses a voice of that variety (its US Spanish voices for Latin American Spanish); OpenAI TTS sounds American in English; Bailian speaks in American English voices and a Mexican Spanish one, Doubao Speech in American English and Mexican Spanish voices; Gemini TTS chooses its own accent.

## System Requirements

- **Linux:** `glibc >= 2.35` (Ubuntu 22.04+, Debian 12+, or equivalent)
- **macOS:** macOS 12+
- **Windows:** Supported
- **Python (when installing without Docker):** Managed automatically by [uv](https://docs.astral.sh/uv/getting-started/installation/) (`Python 3.14+` for development)

## Environment Variables

Most settings are managed through the Setup Wizard, **Settings** in the Web UI, or the interactive `ankinote` terminal menu. The environment variables below are optional overrides for headless deployments, reverse proxies, and CLI scripting.

| Variable | Description |
| --- | --- |
| `ANKI_BACKEND` | Override the Anki backend (`ankiconnect` or `collection`). |
| `ANKI_CONNECT_URL` | AnkiConnect endpoint URL (default: `http://localhost:8765`). |
| `ANKI_COLLECTION_PATH` | Path to the built-in `collection.anki2` when using the `collection` backend. |
| `ANKIWEB_USERNAME` | AnkiWeb account email for the built-in `collection` backend. |
| `ANKIWEB_PASSWORD` | AnkiWeb password for the built-in `collection` backend (never written to disk). |
| `ANKINOTE_ALLOWED_HOSTS` | Comma-separated hostnames allowed to access the web app beyond `localhost` and IP addresses (needed behind a reverse proxy or Tailscale MagicDNS; see [Docker Deployment Guide](../deploy/README.md#before-you-open-it-to-other-devices)). |
| `ANKINOTE_UPDATE_CHECK` | Set to `0` to disable automatic PyPI update checks (by default, AnkiNote checks at startup and once a day and shows the upgrade command under **Settings → About**). |
| `ANKINOTE_API_DOCS` | Set to `1` to expose FastAPI interactive docs at `/api/docs`. |

| `GOOGLE_TTS_KEY` | CLI only: Google Cloud TTS key for audio when no speech provider is set up. |

Provider API keys are saved with their provider in `settings.json`, set up in the wizard, **Settings**, or the `ankinote` terminal menu.
