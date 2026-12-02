# AnkiNote

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/mark-dark.svg">
    <img src="docs/brand/mark-light.svg" width="96" alt="AnkiNote logo">
  </picture>
</p>

<p align="center">
  <strong>輸入一個單字、句子或 STEM 題目，幾秒鐘就能生成可直接複習的精美 Anki 卡片。</strong>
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
  <img src="docs/img/demo-hero.gif" width="860" alt="AnkiNote 示範：輸入單字、生成卡片、翻到背面">
</p>

**讓每一張卡都值得你花的時間。** 做一張只要幾秒，每張卡也對得起它要花的複習。**AnkiNote** 是一款由 AI 驅動的 Anki 製卡工作台，只要輸入一個單字、片語、句子或理工科（STEM）題目，就能自動生成包含釋義、例句、記憶技巧、AI 插圖與自然語音的精美卡片，並直接存進你的 Anki。

告別手動排版，告別在 ChatGPT 和 Anki 之間反覆複製貼上。使用自己的 API 金鑰，隨時隨地執行，在手機、平板和電腦上無縫複習。

---

## ✨ 核心亮點

- **搭配你現有的 Anki** — 本機透過 AnkiConnect 直接寫入 Anki 桌面版，不會多出一份收藏庫；也能在家用伺服器或 NAS 上啟用內建 Anki 同步 AnkiWeb，隨時用手機瀏覽器新增卡片。
- **一組金鑰完成全部設定** — 5 步設定精靈只要貼上一組 Gemini API 金鑰即可同時驅動文字、插圖與語音，也支援自由混搭其他服務商。
- **四種製卡模式：單字、片語、句子與 STEM**
  - **語言學習**：精準釋義、道地例句、記憶技巧、AI 插圖與擬真發音。目前支援學習**英語**，以中文（簡／繁體）、日語或西班牙語講解，也可以用簡單英語學英語（Beta，單字與片語卡片）。其他語言會在卡片檢查通過後逐一加回來。
  - **STEM 理科解題**：輸入題目或**直接拖入題目截圖／照片**，生成附 MathJax 公式與輔助示意圖的逐步解析卡片。
- **在真實卡片上檢查過，不只是寫了提示詞** — 每種卡片都用 Gemini、OpenAI、DeepSeek、Claude 實際生成的卡片檢查過，包括各家最便宜的模型；一個語言組合的卡片通過檢查後才開放。在 OpenAI、DeepSeek 與 Claude 上以提示詞快取降低輸入成本。
- **依你的母語來寫** — 易混詞與註解針對你的母語使用者真正會犯的錯：中文一個「借」同時對應 *borrow* 與 *lend*，卡片會幫你分清楚。
- **一張卡只記一件事** — 卡片簡短、準確、不洩題，每一張都值得它所花的複習時間。不規則變化如 *went* 單獨成卡（go – went – gone）。
- **即時預覽、行內編輯與 AI 改寫** — 儲存前可翻轉正反面、切換淺色／深色模式；可直接修改任何欄位、讓 AI 改寫 STEM 卡或回答追問或一鍵修復有誤的 LaTeX 公式（可復原）。
- **多套主題可選，卡片支援深色模式** — 內建 **Rosé Pine**、**Kanagawa**、**Tokyo Night**、**Gruvbox** 四套配色，每套都有淺色與深色。卡片隨系統（Anki 夜間模式）自動切換深色，桌面版、AnkiDroid、AnkiMobile 皆適用，各種螢幕自動適應；網頁介面同樣可以跟隨系統。
- **支援命令列與 AI Agent** — 透過 `ankinote` 命令列在終端機批次製卡，或交給 Claude Code、Codex 等 Agent 自動處理。

---

## 📸 卡片與介面展示

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="docs/img/showcase-word.png" alt="語言卡片：釋義、插圖與例句"><br><sub>語言卡片：釋義、插圖與例句</sub></td>
    <td width="50%" valign="top" align="center"><img src="docs/img/showcase-stem.png" alt="STEM 卡片：公式與逐步解析"><br><sub>STEM 卡片：公式與逐步解析</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-word-night.png" width="260" alt="AnkiMobile 裡的單字卡"><br><sub>AnkiMobile 裡的單字卡</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/phone-text.png" width="260" alt="手機上的文本取詞"><br><sub>手機上的文本取詞</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-stem.png" width="260" alt="AnkiMobile 裡的 STEM 卡片"><br><sub>AnkiMobile 裡的 STEM 卡片</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/img/stem-diagrams.png" width="860" alt="六張 STEM 配圖：平拋運動、直角三角形的高、凸函數的弦、68-95-99.7 法則、二元搜尋樹、單利與複利"><br>
  <sub>STEM 配圖：依每張卡片自己的數值繪製，由 Gemini API 金鑰預設的低價圖像模型 <code>gemini-3.1-flash-lite-image</code> 生成。物理、幾何、微積分、統計、資料結構、金融；圖上標籤跟隨卡片語言</sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/themes-dark.png">
    <img src="docs/img/themes-light.png" width="860" alt="四套卡片配色：Kanagawa、Tokyo Night、Gruvbox 與 Rosé Pine，含淺色與深色">
  </picture>
</p>

---

## 🚀 1 分鐘快速上手

唯一需要事先安裝的是 [uv](https://docs.astral.sh/uv/getting-started/installation/)（它會自動幫你管理 Python 環境）：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

不用安裝，直接執行（每次自動啟動最新版本）：

```bash
uvx --from ankinote-ai@latest ankinote-web
```

在瀏覽器開啟 **<http://127.0.0.1:8000>**。首次啟動時，**設定精靈**會帶你完成：

1. **AI 服務** — 貼上 Gemini API 金鑰（一次涵蓋文字、插圖、語音），或展開**進階選項**設定 OpenAI、Claude、DeepSeek、fal.ai 等。
2. **Anki 連接** — 開啟已安裝 [AnkiConnect](https://ankiweb.net/shared/info/2055492159) 附加元件的 Anki 桌面版，設定精靈會自動找到它並建立筆記類型。*（伺服器上沒有 Anki 桌面版時，選擇**內建 Anki** 並登入 AnkiWeb。）*
3. **語言** — 選擇母語與目標語言。
4. **外觀** — 選擇配色與淺色／深色模式，Anki 卡片也會使用同一套配色。
5. **第一張卡片** — 直接在設定精靈中生成並儲存你的第一張卡片。

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="docs/img/wizard-api.png" alt="設定精靈第 1 步：連接 AI 模型"><br><sub>設定精靈第 1 步：連接 AI 模型</sub></td>
    <td width="50%" valign="top" align="center"><img src="docs/img/wizard-anki-account.png" alt="設定精靈第 2 步：連接 Anki"><br><sub>設定精靈第 2 步：連接 Anki</sub></td>
  </tr>
</table>

如果想全域安裝、隨時啟動：

```bash
uv tool install ankinote-ai
ankinote-web
```

> [!NOTE]
> - **系統需求**：Linux 需要 `glibc >= 2.35`（Ubuntu 22.04+、Debian 12+ 等）；也支援 macOS 12+ 與 Windows。
> - **版本檢查**：不論用哪種方式安裝，AnkiNote 都會在啟動時和之後每天向 PyPI 查詢一次新版本，並在 **設定 → 關於** 中顯示升級指令；設定 `ANKINOTE_UPDATE_CHECK=0` 可關閉檢查。

---

## 🐳 Docker 自架（NAS／伺服器）

把 AnkiNote 常駐在家用伺服器或 NAS 上，電腦關著也能隨時用手機瀏覽器製卡。在你平常使用 Anki 的電腦上不需要 Docker，上面的快速上手就夠了。Docker Hub 與 GHCR 都有提供多架構映像檔（`amd64` + `arm64`）：`ghcr.io/ankinote-ai/ankinote` 與 `ignity21/ankinote-ai`。

```bash
# 內建 Anki + AnkiWeb 同步，不需要桌面版
cd deploy/headless
cp .env.example .env      # 選用：設定 ANKIWEB_USERNAME / ANKIWEB_PASSWORD、連接埠等
docker compose up -d      # 開啟 http://localhost:8080
```

如果想讓容器改用裝有 AnkiConnect 的 Anki 桌面版，請使用 `deploy/standard`。完整部署說明、反向代理設定與遷移指南請見 [`deploy/README.md`](deploy/README.md)。

> [!IMPORTANT]
> - **無內建登入功能**：請只在家用區域網路或 Tailscale 這類私人網路中使用；若要開放到網際網路，必須放在要求登入的反向代理之後。
> - **自訂網域名稱（`ANKINOTE_ALLOWED_HOSTS`）**：預設僅回應 `localhost` 與 IP 位址。透過網域名稱存取時（如反向代理網域或 Tailscale 主機名稱），請以逗號分隔填入 `ANKINOTE_ALLOWED_HOSTS`——即使反向代理轉發目標為 IP 位址也一樣，否則儲存、同步與模型清單會回傳 `403`。

---

## ⌨️ 在終端機裡使用，或交給 AI Agent

`ankinote` 指令不用開瀏覽器就能製卡，和網頁應用程式共用同一份設定。所以任何能執行指令的 AI Agent（Claude Code、Codex 等）都能替你呼叫它。

**從一張拍下來的書頁開始。** 把畫了生字的那一頁拍下來，告訴 Agent：*「把畫線的單字做成 Anki 卡片。」* 它會讀取圖片、挑出單字，然後執行：

```bash
ankinote word batch serendipity ephemeral eloquent
```

**從現成的單字表開始。** 一行一個字：

```bash
ankinote word batch --file words.txt --rpm 30
```

命令列做的卡片不經預覽，直接進入 Anki。想先逐張檢查再儲存，就把同一份清單貼到網頁應用程式的生成頁面。

單獨執行 `ankinote` 會在終端機裡開啟選單。片語、句子、STEM 卡片和所有選項請見 [CLI 使用指南](docs/cli-usage.md)。想讓 Agent 學會這些指令，執行一次 `ankinote skill install`（升級後再執行一次）。

---

## 💡 實用工作流

除了一般的單字查詢，這幾種工作流在日常學習時特別順手：

### 從正在讀的文章裡挑生字

在「生成」頁面切到 **文本取詞**，貼上一句話或一整段文章，它會變成一個閱讀器：點選不認識的單字和片語，再點 **整理**，這些標記就會變成一份清單，每項是字典原形加一句母語短釋義。

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/from-text.png" width="860" alt="文本取詞：在貼上的段落裡標記生字，以及整理出的清單">
</p>

- **你遇到的片語，而不只是那個字** — 在 *I lost track of time* 裡點 "track"，清單給出的是 "lose track of"。
- **逐句核對** — 可以取消勾選、修改，或在單字和片語之間切換，也可以替任一句加一張句子卡片。
- **帶著語境製卡** — 每張卡片都帶著原句生成，只講這句話裡用到的義項。

### 把做錯的 STEM 題變成卡片

拍下作業或考古題裡的錯題，在「生成」頁面切到 **STEM** 並貼上／拖入圖片（卡片類型選 **題目** 或保持 **自動**）：

- **自包含的原題卡片** — 正面整理為不看圖片也能讀懂的完整題目，背面給出最終答案與逐步解析。
- **點出解題思路** — 除了步驟，還會說明題目中指向該解法的線索，補上當時沒注意到的那一步。
- **儲存前校對公式** — 即時預覽算繪 MathJax，可用 **編輯欄位** 微調步驟，或點 **用 AI 修正** 修復公式。*（需主模型支援讀圖，推薦的 Gemini 模型皆支援。）*
- **像問老師一樣追問** — 先儲存這張卡，在改寫框輸入「請教我如何自己想出這樣的解法」並點 **改寫**，就會得到一張講如何自己想到這個方法的新卡。點 **再次儲存** 兩張都留下；點 **復原** 可換回原卡。

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-follow-up-zh.png" width="860" alt="解法卡、改寫框裡的追問，以及講如何推導出解法的新卡"><br>
  <sub>一句追問，把解法卡變成「怎麼想到這個解法」的卡</sub>
</p>

### 一次設定好牌組與 FSRS

AnkiNote 把卡片放在一個頂層牌組下，預設名為 `AnkiNote`（舊安裝保留 `AINote`；可在 **設定 → Anki** 中改名）：

```text
AnkiNote
├── AnkiNote::Words
├── AnkiNote::Phrases
├── AnkiNote::Sentences
└── AnkiNote::STEM
```

子牌組不會繼承上層牌組的預設設定，所以在 Anki 裡：

1. 在 `AnkiNote` 上開啟 **選項**，新增一組預設設定並開啟 FSRS。
2. 開啟 **推遲關聯的新卡片** 與 **推遲關聯的複習卡**。一個單字會產生三張卡片（認讀、回想、拼寫），推遲可避免同一天裡前一張洩漏下一張的答案。
3. 把 **新卡片收集順序** 設為 **順序遞增**，新卡片就依你製卡的先後出現。預設的 **牌組順序** 會一個子牌組接一個子牌組地取，`Words` 排在最後。
4. 在 **儲存** 旁的下拉選單選 **儲存至所有子牌組**。

其餘維持預設：**期望留存比率** 0.90、**學習階段** 都短於一天、每天 20 張新卡片。一個單字是三張卡片，20 張大約是 7 個新單字。

平常從 `AnkiNote` 這一層開始複習：它的每日上限會管住四個子牌組的總量。

---

## 🤖 支援的模型服務

| 功能 | 內建預設與相容範圍 |
| --- | --- |
| **文字生成** | Gemini、OpenAI、Claude、DeepSeek，或任何 OpenAI 相容介面（基於 `litellm`） |
| **圖片生成** | Gemini、OpenAI（`gpt-image`）、fal.ai |
| **語音合成（TTS）** | Gemini TTS、OpenAI TTS、Google Cloud TTS |

英語卡片採美式英語；Google Cloud TTS 與 OpenAI 的發音也是美式，Gemini 語音的口音由它自行決定。

所有 API 金鑰與設定都只存在你自己的電腦上（`~/.config/ankinote/settings.json`）。

> [!NOTE]
> Google Cloud TTS 需要單獨的 Google Cloud 金鑰（僅允許 Cloud Text-to-Speech API），且即使在每月免費額度內，所屬專案也要開啟計費；AI Studio 金鑰僅限呼叫 Gemini API，在這裡無法使用。設定精靈的「依內容分別設定」中列出了詳細步驟。

---

## 🛠️ 本機開發

```bash
git clone https://github.com/ankinote-ai/ankinote.git
cd ankinote

uv sync                   # 安裝 Python 相依套件（需 Python 3.14+）
make web-dev              # 啟動 Svelte + Vite 前端開發伺服器
uv run ankinote-web       # 啟動 FastAPI 後端服務

make test                 # 執行 pytest 測試
make format               # 用 ruff 格式化程式碼
make check                # 程式碼檢查與型別檢查（ruff + ty）
```

---

## 📚 相關文件

- [CLI 使用指南](docs/cli-usage.md)
- [Docker 部署指南](deploy/README.md)
- [筆記類型說明](docs/NoteType.org)
- [Agent Skill](src/ankinote/skills/ankinote-cli/SKILL.md) — 搭配 AI 程式設計助手使用 AnkiNote

## 🌐 社群

- [GitHub 討論區](https://github.com/ankinote-ai/ankinote/discussions) — 提問、提想法、分享你做的卡片

## 📄 開源授權

MIT License — 詳見 [LICENSE](LICENSE)。
