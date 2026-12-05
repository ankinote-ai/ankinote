# AnkiNote

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/brand/mark-dark.svg">
    <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/brand/mark-light.svg" width="96" alt="AnkiNote logo">
  </picture>
</p>

<p align="center">
  <strong>输入一个单词、句子或 STEM 题目，几秒钟生成可直接复习的精美 Anki 卡片。</strong>
</p>

<p align="center">
  <a href="https://pypi.org/project/ankinote-ai/"><img src="https://img.shields.io/pypi/v/ankinote-ai?color=blue&logo=pypi&logoColor=white" alt="PyPI version"></a>
  <a href="https://pypi.org/project/ankinote-ai/"><img src="https://img.shields.io/pypi/pyversions/ankinote-ai?color=blue&logo=python&logoColor=white" alt="Python versions"></a>
  <a href="https://github.com/ankinote-ai/ankinote/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/ankinote-ai?color=blue" alt="License"></a>
  <a href="https://codecov.io/gh/ankinote-ai/ankinote"><img src="https://img.shields.io/codecov/c/github/ankinote-ai/ankinote?logo=codecov&logoColor=white" alt="Codecov"></a>
</p>

<p align="center">
  <a href="README.md">English</a> | <strong>简体中文</strong> | <a href="README.zh-Hant.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.es.md">Español</a> | <a href="README.fr.md">Français</a>
</p>

---

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/demo-hero-zh.gif" width="860" alt="AnkiNote 演示：输入单词、生成卡片、翻到背面">
</p>

**让每一张卡都值得你花的时间。** 制卡只需几秒，每张卡也对得起之后要花的复习。**AnkiNote** 是一款自带 API Key（BYOK）的 AI Anki 制卡工作台，输入一个单词、短语、句子或理工科（STEM）题目，就能自动生成带释义、地道例句、助记、配图与语音的完整卡片，并直接存入你的 Anki。

告别手动排版，告别在 ChatGPT 和 Anki 之间来回复制粘贴。粘贴一个 Key，本地或家用服务器均可运行，在手机、平板与电脑上随时复习。

---

## ✨ 卡片效果与亮点

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/showcase-word-zh.png" alt="语言卡片：释义、配图与例句"><br><sub>语言卡片：释义、配图与例句</sub></td>
    <td width="50%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/showcase-stem-zh.png" alt="STEM 卡片：公式与分步解析"><br><sub>STEM 卡片：公式与分步解析</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-word-night-zh.png" width="260" alt="AnkiMobile 里的单词卡"><br><sub>AnkiMobile 里的单词卡</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/phone-text-zh.png" width="260" alt="手机上的文本取词"><br><sub>手机上的文本取词</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-stem-zh.png" width="260" alt="AnkiMobile 里的 STEM 卡"><br><sub>AnkiMobile 里的 STEM 卡</sub></td>
  </tr>
</table>

- **四种模式，一卡一事** — 覆盖单词、短语、句子与 STEM 题目。卡片简短、准确、不剧透；像 *went* 这样的不规则变形还会单独成卡（*go – went – gone*）。
- **按你的母语来写** — 易混词和注释针对中文母语者真正容易踩的坑（例如中文一个「借」同时对应 *borrow* 和 *lend*，卡片会帮你分清）。可以学美式英语，讲解语言支持简体中文、繁体中文、日语、韩语、西班牙语，或简单英语（测试版，仅单词与短语卡）；也可以学拉美西班牙语，讲解语言支持英语、中文、日语、韩语；或者学法语（法国）、日语、韩语，讲解语言支持英语、中文。更多目标语言会在卡片通过审核后陆续加入。
- **在真实卡片上验过，不只是写了提示词** — 每种卡型都用 Gemini、OpenAI、DeepSeek、Claude 真实生成的卡片逐一检验（包括各家最便宜的模型），每个语言对通过审核后才开放。
- **实时预览、行内编辑与多套深色主题** — 保存前可翻转正反面和浅/深色、直接改字段，或一键修复损坏的 LaTeX 公式。内置 **Rosé Pine**、**Kanagawa**、**Tokyo Night**、**Gruvbox** 四套配色，卡片在桌面端、AnkiDroid 和 AnkiMobile 上均自动跟随 Anki 夜间模式。
- **无缝融入你现有的 Anki** — 电脑本地通过 AnkiConnect 直连 Anki 桌面版，不额外建库；也可在家用服务器或 NAS 上用内置 Anki 同步 AnkiWeb，手机随时制卡。

<details>
<summary>预览全部 4 套卡片主题（浅色与深色）</summary>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/themes-dark.png">
    <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/themes-light.png" width="860" alt="四套卡片配色：Kanagawa、Tokyo Night、Gruvbox 与 Rosé Pine，含浅色与深色">
  </picture>
</p>
</details>

---

## 💡 核心工作流

### 从正在读的文章里直接挑生词

在「生成」页面切到 **文本取词**，贴入一句话或一整段文章。点选不认识的单词和短语，再点 **整理**，就会得到一份按词典原形整理好、带母语简明释义的清单。文本取词目前只支持英语和西班牙语。

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/from-text-zh.png" width="860" alt="文本取词：在贴入的段落里标记生词，以及整理出的清单">
</p>

- **抓出整个短语，而不只是单个词** — 在 *I lost track of time* 里点 *track*，清单会自动提取 *lose track of*。
- **带着语境制卡** — 每张卡都连同原句一起生成，精准覆盖这句话里用到的义项。
- **按句子逐条核对** — 生成前可取消勾选、修改、切换单词/短语，或为任意一句额外加一张句子卡。

### 把做错的 STEM 题变成卡片

拍下作业或真题里的错题，在「生成」页面切到 **STEM** 并粘贴或拖入图片（需要支持图片输入的主模型，例如推荐的 Gemini 模型）：

- **正面自包含，背面讲透思路** — 将原题整理为不看图也能读懂的 MathJax 题面，背面不仅给出分步解析，还点出题目中指向该解法的线索。
- **像问老师一样追问** — 保存卡片后，在改写框输入*「请教我如何能够自己思考出这样的解法」*并点 **改写**，即可生成一张讲如何推导思路的姊妹卡（点 **再保存一次** 两张都留下；点 **撤销** 可换回原卡）。
- **保存前随时微调** — 支持行内编辑任意字段，或点 **让 AI 修复** 一键修正公式。

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-follow-up-zh.png" width="860" alt="解法卡、改写框里的追问，以及讲如何推导出解法的新卡"><br>
  <sub>一句追问，把解法卡变成「怎么想到这个解法」的思路卡</sub>
</p>

<details>
<summary>查看多学科 AI 生成 STEM 示意图</summary>

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-diagrams-zh.png" width="860" alt="六张 STEM 配图：平抛运动、直角三角形的高、凸函数的弦、68-95-99.7 法则、二叉搜索树、单利与复利"><br>
  <sub>按每张卡片自身数值绘制的物理、几何、微积分、统计、数据结构与金融示意图（图上标签自动跟随卡片语言）</sub>
</p>
</details>

---

## 🚀 1 分钟快速上手

唯一前置依赖是 [uv](https://docs.astral.sh/uv/getting-started/installation/)（自动帮你管理 Python 环境）：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

无需安装，直接运行最新版本：

```bash
uvx --from ankinote-ai@latest ankinote-web
```

在浏览器打开 **<http://127.0.0.1:8000>**，首次启动的**配置向导**会带你完成：

1. **AI 服务** — 粘贴一个 Gemini API Key 即可同时覆盖文本、配图与语音，也可以选 OpenAI、Claude、DeepSeek 或自定义服务，配图和发音在各自那一行另外配置（fal.ai、Google Cloud TTS 等）。
2. **连接 Anki** — 打开已安装 [AnkiConnect](https://ankiweb.net/shared/info/2055492159) 插件的 Anki 桌面版，向导会自动连接并创建模板。*（无桌面版的服务器可选择**内置 Anki** 并登录 AnkiWeb。）*
3. **语言、主题与首张卡片** — 选好学习语言和配色主题，在向导里直接生成并保存你的第一张卡。

如需安装为全局命令：

```bash
uv tool install ankinote-ai
ankinote-web
```

> [!TIP]
> **准备用 FSRS 复习？** 花 1 分钟看看 [Anki 卡组与 FSRS 设置指南](docs/anki-setup.md)，一次为所有子卡组开启「埋藏姊妹卡」与合理的新卡顺序。

---

## 🐳 Docker 自部署

适合部署在 24/7 运行的家用服务器或 NAS 上，关着电脑也能用手机浏览器随时制卡。*（在日常使用 Anki 桌面版的电脑上，直接按上面的快速上手运行即可，无需 Docker。）* 多架构镜像（`amd64` + `arm64`）已发布至 `ghcr.io/ankinote-ai/ankinote` 与 `ignity21/ankinote-ai`。

```bash
# 内置 Anki + AnkiWeb 同步，无需桌面客户端
cd deploy/headless
cp .env.example .env      # 可选：配置 AnkiWeb 账号、端口等
docker compose up -d      # 访问 http://localhost:8080
```

> [!IMPORTANT]
> AnkiNote 不带内置登录认证——请仅在局域网、Tailscale 或带身份验证的反向代理后使用。自定义域名（`ANKINOTE_ALLOWED_HOSTS`）、反代配置与 `deploy/standard`（AnkiConnect 模式）详见 [Docker 部署指南](deploy/README.md)。

---

## ⌨️ 命令行与 AI Agent

`ankinote` 命令行与网页端共享同一套配置，既方便在终端批量制卡，也能交给 Claude Code、Codex 等 AI Agent 帮你自动处理。

```bash
# 拍一页画了线的书，让 Agent 挑出生词并执行批量制卡
ankinote word batch serendipity ephemeral eloquent

# 从现成的词表文件批量生成（每行一条）
ankinote word batch --file words.txt --rpm 30
```

- 直接运行 `ankinote` 可打开终端交互式配置菜单。
- 运行一次 `ankinote skill install`（升级后再执行一次），即可让你的 AI Agent 学会使用这些命令。
- 短语、句子、STEM 与带语境 JSONL 的完整用法见 [CLI 使用指南](docs/cli-usage.md)。*（命令行制卡会直接写入 Anki；如需先预览，可将词表粘贴到网页端生成。）*

---

## 🤖 支持的模型与服务

| 能力 | 内置预设与兼容服务 |
| --- | --- |
| **文本生成** | Gemini、OpenAI、Claude、DeepSeek，或任意 OpenAI 兼容接口（基于 `litellm`） |
| **图像生成** | Gemini、OpenAI (`gpt-image`)、fal.ai |
| **语音合成 (TTS)** | Gemini TTS、OpenAI TTS、Google Cloud TTS |

所有 API Key 与配置仅保存在本地 `~/.config/ankinote/settings.json`。支持的语言对、发音口音、Google Cloud TTS 配置说明、系统要求与环境变量详见 [配置、服务商与语言说明](docs/configuration.md)。

---

## 📚 更多文档

- [卡片类型说明](docs/card-types.zh-CN.md) — 每种卡片该输入什么、卡片上有什么，以及文本取词和 STEM 的用法
- [Anki 卡组与 FSRS 设置指南](docs/anki-setup.md) — 推荐卡组预设、埋藏姊妹卡与每日新卡上限
- [配置、服务商与语言说明](docs/configuration.md) — 支持语言对、TTS 细节、系统要求与环境变量
- [Docker 部署指南](deploy/README.md) — Headless/Standard 编排、Tailscale、反向代理与迁移
- [CLI 使用指南](docs/cli-usage.md) — 终端命令、批量导入与 STEM 选项
- [笔记模板参考](docs/NoteType.org) — 字段与卡片模板结构
- [Agent Skill](src/ankinote/skills/ankinote-cli/SKILL.md) — 供 AI 编程助手直接调用 AnkiNote

---

## 🛠️ 本地开发

```bash
git clone https://github.com/ankinote-ai/ankinote.git
cd ankinote

uv sync                   # 安装 Python 依赖（Python 3.14+）
make web-dev              # 启动 Svelte + Vite 前端开发服务
uv run ankinote-web       # 启动 FastAPI 后端（设置 ANKINOTE_API_DOCS=1 开启 /api/docs）

make test                 # 运行 pytest 测试套件
make format && make check # 代码格式化、Lint（ruff）与类型检查（ty）
```

## 🌐 社区与协议

- [GitHub Discussions](https://github.com/ankinote-ai/ankinote/discussions) — 问题交流、想法建议与卡片分享
- [LINUX DO](https://linux.do/)
- 基于 [MIT License](LICENSE) 开源
