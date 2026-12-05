# AnkiNote

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/brand/mark-dark.svg">
    <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/brand/mark-light.svg" width="96" alt="AnkiNote logo">
  </picture>
</p>

<p align="center">
  <strong>輸入一個單字、句子或 STEM 題目，幾秒鐘生成可直接複習的精美 Anki 卡片。</strong>
</p>

<p align="center">
  <a href="https://pypi.org/project/ankinote-ai/"><img src="https://img.shields.io/pypi/v/ankinote-ai?color=blue&logo=pypi&logoColor=white" alt="PyPI version"></a>
  <a href="https://pypi.org/project/ankinote-ai/"><img src="https://img.shields.io/pypi/pyversions/ankinote-ai?color=blue&logo=python&logoColor=white" alt="Python versions"></a>
  <a href="https://github.com/ankinote-ai/ankinote/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/ankinote-ai?color=blue" alt="License"></a>
  <a href="https://codecov.io/gh/ankinote-ai/ankinote"><img src="https://img.shields.io/codecov/c/github/ankinote-ai/ankinote?logo=codecov&logoColor=white" alt="Codecov"></a>
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <strong>繁體中文</strong> | <a href="README.ja.md">日本語</a> | <a href="README.es.md">Español</a> | <a href="README.fr.md">Français</a>
</p>

---

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/demo-hero.gif" width="860" alt="AnkiNote 示範：輸入單字、生成卡片、翻到背面">
</p>

**讓每一張卡都值得你花的時間。** 製卡只需幾秒，每張卡也對得起後續複習所花的心力。**AnkiNote** 是一款自帶 API Key（BYOK）的 AI Anki 製卡工作台，輸入一個單字、片語、句子或理工科（STEM）題目，即可自動生成包含釋義、道地例句、記憶技巧、配圖與語音的完整卡片，並直接存入你的 Anki。

告別手動排版，告別在 ChatGPT 與 Anki 之間來回複製貼上。貼上一個 Key，本機或家用伺服器皆可執行，在手機、平板與電腦上隨時複習。

---

## ✨ 卡片效果與亮點

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/showcase-word.png" alt="語言卡片：釋義、配圖與例句"><br><sub>語言卡片：釋義、配圖與例句</sub></td>
    <td width="50%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/showcase-stem.png" alt="STEM 卡片：公式與逐步解析"><br><sub>STEM 卡片：公式與逐步解析</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-word-night.png" width="260" alt="AnkiMobile 裡的單字卡"><br><sub>AnkiMobile 裡的單字卡</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/phone-text.png" width="260" alt="手機上的文本取詞"><br><sub>手機上的文本取詞</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-stem.png" width="260" alt="AnkiMobile 裡的 STEM 卡片"><br><sub>AnkiMobile 裡的 STEM 卡片</sub></td>
  </tr>
</table>

- **四種模式，一卡一事** — 涵蓋單字、片語、句子與 STEM 題目。卡片簡短、準確、不爆雷；像 *went* 這樣的不規則變化還會獨立成卡（*go – went – gone*）。
- **依你的母語來寫** — 易混詞與註解針對中文母語者真正容易犯的錯（例如中文一個「借」同時對應 *borrow* 與 *lend*，卡片會幫你分清楚）。可以學美式英語，講解語言支援簡體中文、繁體中文、日語、韓語、西班牙語，或簡單英語（測試版，僅單字與片語卡）；也可以學拉美西班牙語，講解語言支援英語、中文、日語、韓語；或者學法語（法國）、日語、韓語，講解語言支援英語、中文。更多目標語言會在卡片通過審核後陸續加入。
- **在真實卡片上驗過，不只是寫提示詞** — 每種卡型都以 Gemini、OpenAI、DeepSeek、Claude 實際產出的卡片逐一檢驗（涵蓋各家最實惠的模型），每個語言對通過審核後才開放。
- **即時預覽、行內編輯與多套深色主題** — 儲存前可翻轉正反面與淺／深色、直接編輯欄位，或一鍵修復損壞的 LaTeX 公式。內建 **Rosé Pine**、**Kanagawa**、**Tokyo Night**、**Gruvbox** 四套配色，卡片在桌面版、AnkiDroid 與 AnkiMobile 上皆自動跟隨 Anki 夜間模式。
- **無縫融入你現有的 Anki** — 電腦本機透過 AnkiConnect 直連 Anki 桌面版，不額外建立牌組庫；也可在家用伺服器或 NAS 上啟用內建 Anki 同步 AnkiWeb，手機隨時製卡。

<details>
<summary>預覽全部 4 套卡片主題（淺色與深色）</summary>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/themes-dark.png">
    <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/themes-light.png" width="860" alt="四套卡片配色：Kanagawa、Tokyo Night、Gruvbox 與 Rosé Pine，含淺色與深色">
  </picture>
</p>
</details>

---

## 💡 核心工作流

### 從正在讀的文章裡直接挑生字

在「生成」頁面切到 **文本取詞**，貼上一句話或一整段文章。點選不認識的單字和片語，再點 **整理**，即可產生一份以字典原形整理好、附帶母語簡明釋義的清單。文本取詞目前只支援英語和西班牙語。

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/from-text.png" width="860" alt="文本取詞：在貼上的段落裡標記生字，以及整理出的清單">
</p>

- **抓出整個片語，而不只是單一字詞** — 在 *perdí la noción del tiempo* 裡點 *noción*，清單會自動擷取 *perder la noción del tiempo*。
- **帶著語境製卡** — 每張卡片都連同原句一起生成，精準涵蓋這句話裡用到的義項。
- **逐句核對調整** — 生成前可取消勾選、修改、切換單字／片語，或替任一句額外加一張句子卡。

### 把做錯的 STEM 題變成卡片

拍下作業或考古題裡的錯題，在「生成」頁面切到 **STEM** 並貼上或拖入圖片（需要支援圖片輸入的主模型，例如推薦的 Gemini 模型）：

- **正面自包含，背面講透思路** — 將原題整理為不看圖也能讀懂的 MathJax 題面，背面不只提供逐步解析，還點出題目中指向該解法的線索。
- **像問老師一樣追問** — 儲存卡片後，在改寫框輸入*「請教我如何自己想出這樣的解法」*並點 **改寫**，就能生成一張講如何推導思路的姊妹卡（點 **再次儲存** 兩張都保留；點 **復原** 可換回原卡）。
- **儲存前隨時微調** — 支援行內編輯任意欄位，或點 **用 AI 修正** 一鍵修復公式。

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-follow-up.png" width="860" alt="解法卡、改寫框裡的追問，以及講如何推導出解法的新卡"><br>
  <sub>一句追問，把解法卡變成「怎麼想到這個解法」的思路卡</sub>
</p>

<details>
<summary>查看多學科 AI 生成 STEM 示意圖</summary>

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-diagrams.png" width="860" alt="六張 STEM 配圖：平拋運動、直角三角形的高、凸函數的弦、68-95-99.7 法則、二元搜尋樹、單利與複利"><br>
  <sub>依每張卡片自身數值繪製的物理、幾何、微積分、統計、資料結構與金融示意圖（圖上標籤自動跟隨卡片語言）</sub>
</p>
</details>

---

## 🚀 1 分鐘快速上手

唯一前置依賴是 [uv](https://docs.astral.sh/uv/getting-started/installation/)（自動替你管理 Python 環境）：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

無需安裝，直接執行最新版本：

```bash
uvx --from ankinote-ai@latest ankinote-web
```

在瀏覽器開啟 **<http://127.0.0.1:8000>**，首次啟動的**設定精靈**會帶你完成：

1. **AI 服務** — 貼上一個 Gemini API Key 即可同時涵蓋文字、配圖與語音，也可以選 OpenAI、Claude、DeepSeek 或自訂服務，圖片和音訊在各自那一列另外設定（fal.ai、Google Cloud TTS 等）。
2. **連接 Anki** — 開啟已安裝 [AnkiConnect](https://ankiweb.net/shared/info/2055492159) 外掛的 Anki 桌面版，精靈會自動連線並建立模板。*（無桌面版的伺服器可選擇**內建 Anki** 並登入 AnkiWeb。）*
3. **語言、主題與首張卡片** — 選好學習語言與配色主題，在精靈中直接生成並儲存你的第一張卡。

如需安裝為全域指令：

```bash
uv tool install ankinote-ai
ankinote-web
```

> [!TIP]
> **準備用 FSRS 複習？** 花 1 分鐘看看 [Anki 牌組與 FSRS 設定指南](docs/anki-setup.md)，一次為所有子牌組開啟「埋藏同源卡片」與理想的新卡順序。

---

## 🐳 Docker 自架部署

適合部署在 24/7 運作的家用伺服器或 NAS 上，關著電腦也能用手機瀏覽器隨時製卡。*（在日常使用 Anki 桌面版的電腦上，照上面的快速上手即可，無需 Docker。）* 多架構映像（`amd64` + `arm64`）已發佈至 `ghcr.io/ankinote-ai/ankinote` 與 `ignity21/ankinote-ai`。

```bash
# 內建 Anki + AnkiWeb 同步，無需桌面應用程式
cd deploy/headless
cp .env.example .env      # 選用：設定 AnkiWeb 帳號、連接埠等
docker compose up -d      # 開啟 http://localhost:8080
```

> [!IMPORTANT]
> AnkiNote 未內建登入驗證——請僅在區網、Tailscale 或具備身分驗證的反向代理後使用。自訂網域名稱（`ANKINOTE_ALLOWED_HOSTS`）、反代設定與 `deploy/standard`（AnkiConnect 模式）詳見 [Docker 部署指南](deploy/README.md)。

---

## ⌨️ 命令列與 AI Agent

`ankinote` 命令列與網頁版共用同一份設定，既適合在終端機批次製卡，也能交給 Claude Code、Codex 等 AI Agent 替你自動處理。

```bash
# 拍一頁畫了線的書，讓 Agent 挑出生字並執行批次製卡
ankinote word batch serendipity ephemeral eloquent

# 從現成的單字清單檔案批次生成（每行一項）
ankinote word batch --file words.txt --rpm 30
```

- 直接執行 `ankinote` 可開啟終端機互動式設定選單。
- 執行一次 `ankinote skill install`（升級後再執行一次），即可讓你的 AI Agent 學會使用這些指令。
- 片語、句子、STEM 與帶語境 JSONL 的完整用法見 [CLI 使用指南](docs/cli-usage.md)。*（命令列製卡會直接寫入 Anki；如需先預覽，可將清單貼到網頁版生成。）*

---

## 🤖 支援的模型與服務

| 能力 | 內建預設與相容服務 |
| --- | --- |
| **文字生成** | Gemini、OpenAI、Claude、DeepSeek，或任何 OpenAI 相容端點（基於 `litellm`） |
| **圖像生成** | Gemini、OpenAI (`gpt-image`)、fal.ai |
| **語音合成 (TTS)** | Gemini TTS、OpenAI TTS、Google Cloud TTS |

所有 API Key 與設定皆僅儲存於本機 `~/.config/ankinote/settings.json`。支援語言對、發音口音、Google Cloud TTS 設定說明、系統需求與環境變數詳見 [設定、服務商與語言說明](docs/configuration.md)。

---

## 📚 更多文件

- [卡片類型說明](docs/card-types.zh-CN.md)（簡體中文） — 每種卡片該輸入什麼、卡片上有什麼，以及文本取詞和 STEM 的用法
- [Anki 牌組與 FSRS 設定指南](docs/anki-setup.md) — 推薦牌組預設、埋藏同源卡片與每日新卡上限
- [設定、服務商與語言說明](docs/configuration.md) — 支援語言對、TTS 細節、系統需求與環境變數
- [Docker 部署指南](deploy/README.md) — Headless／Standard 編排、Tailscale、反向代理與遷移
- [CLI 使用指南](docs/cli-usage.md) — 終端機指令、批次匯入與 STEM 選項
- [筆記類型參考](docs/NoteType.org) — 欄位與卡片模板結構
- [Agent Skill](src/ankinote/skills/ankinote-cli/SKILL.md) — 供 AI 程式設計助手直接操作 AnkiNote

---

## 🛠️ 本機開發

```bash
git clone https://github.com/ankinote-ai/ankinote.git
cd ankinote

uv sync                   # 安裝 Python 依賴（Python 3.14+）
make web-dev              # 啟動 Svelte + Vite 前端開發伺服器
uv run ankinote-web       # 啟動 FastAPI 後端（設定 ANKINOTE_API_DOCS=1 開啟 /api/docs）

make test                 # 執行 pytest 測試套件
make format && make check # 程式碼格式化、Lint（ruff）與型別檢查（ty）
```

## 🌐 社群與授權

- [GitHub Discussions](https://github.com/ankinote-ai/ankinote/discussions) — 問題討論、想法建議與卡片分享
- [LINUX DO](https://linux.do/)
- 採用 [MIT License](LICENSE) 授權
