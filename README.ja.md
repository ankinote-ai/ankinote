# AnkiNote

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/brand/mark-dark.svg">
    <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/brand/mark-light.svg" width="96" alt="AnkiNote logo">
  </picture>
</p>

<p align="center">
  <strong>単語・例文・STEM 問題を、数秒で復習できる美しい Anki カードに。</strong>
</p>

<p align="center">
  <a href="https://pypi.org/project/ankinote-ai/"><img src="https://img.shields.io/pypi/v/ankinote-ai?color=blue&logo=pypi&logoColor=white" alt="PyPI version"></a>
  <a href="https://pypi.org/project/ankinote-ai/"><img src="https://img.shields.io/pypi/pyversions/ankinote-ai?color=blue&logo=python&logoColor=white" alt="Python versions"></a>
  <a href="https://github.com/ankinote-ai/ankinote/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/ankinote-ai?color=blue" alt="License"></a>
  <a href="https://codecov.io/gh/ankinote-ai/ankinote"><img src="https://img.shields.io/codecov/c/github/ankinote-ai/ankinote?logo=codecov&logoColor=white" alt="Codecov"></a>
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-Hant.md">繁體中文</a> | <strong>日本語</strong> | <a href="README.es.md">Español</a> | <a href="README.fr.md">Français</a>
</p>

---

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/demo-hero.gif" width="860" alt="AnkiNote デモ：単語を入力し、カードを生成して裏面を確認">
</p>

**すべてのカードを、かける時間に見合う一枚に。** 作るのは数秒、そして復習する価値のあるカードだけを残します。**AnkiNote** は自分の API キーで動かせる AI Anki カードスタジオです。単語・フレーズ・例文・STEM 問題を入力するだけで、解説・自然な例文・記憶のフック・イラスト・音声つきのカードを生成し、そのまま Anki に保存します。

手作業の整形も、ChatGPT と Anki のあいだのコピペも不要。API キーをひとつ貼れば、PC でも自宅サーバーでも動き、スマホ・タブレット・デスクトップですぐ復習できます。

---

## ✨ できあがるカードと特長

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/showcase-word.png" alt="語学カード：定義・イラスト・例文"><br><sub>語学カード：定義・イラスト・例文</sub></td>
    <td width="50%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/showcase-stem.png" alt="STEM カード：数式と段階的な解説"><br><sub>STEM カード：数式と段階的な解説</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-word-night.png" width="260" alt="AnkiMobile で見る単語カード"><br><sub>AnkiMobile で見る単語カード</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/phone-text.png" width="260" alt="スマホでの「文章から」"><br><sub>スマホでの「文章から」</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-stem.png" width="260" alt="AnkiMobile で見る STEM カード"><br><sub>AnkiMobile で見る STEM カード</sub></td>
  </tr>
</table>

- **4 つのモード、1 カード 1 知識** — 単語・フレーズ・例文・STEM に対応。短く正確で答えを匂わせない設計で、*went* のような不規則変化も独立カード（*go – went – gone*）になります。
- **あなたの母語に合わせて解説** — 紛らわしい語や注記は、その母語話者が実際にしがちな間違いに絞ります（たとえば *claim* を学ぶ日本語話者には「クレーム」の意味ではないと明記）。学べるのはアメリカ英語（解説言語は中国語〈簡体字・繁体字〉・日本語・韓国語・スペイン語、またはやさしい英語〈ベータ、単語とフレーズのカードのみ〉）、ラテンアメリカのスペイン語（解説言語は英語・中国語・日本語・韓国語）、フランス（本国）のフランス語・日本語・韓国語（解説言語は英語・中国語）です。ほかの学習言語は、カードの検証が通り次第、順次追加します。
- **プロンプト任せにせず実カードで検証済み** — 各カード種別を Gemini・OpenAI・DeepSeek・Claude の実出力（各社の最安モデル含む）でチェックし、通過した言語ペアだけを提供しています。
- **ライブプレビュー・直接編集・ダークモード対応テーマ** — 保存前に表裏やライト／ダークを切り替え、各フィールドをその場で編集、崩れた LaTeX もワンクリック修正。**Rosé Pine**、**Kanagawa**、**Tokyo Night**、**Gruvbox** の 4 テーマを搭載し、デスクトップ・AnkiDroid・AnkiMobile のナイトモードに自動追従します。
- **いま使っている Anki にそのまま連携** — デスクトップ版 Anki とは AnkiConnect で直接連携（コレクションを二重管理しません）。自宅サーバーや NAS では内蔵 Anki + AnkiWeb 同期でスマホからいつでも作成できます。

<details>
<summary>4 つのカードテーマを見る（ライト／ダーク）</summary>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/themes-dark.png">
    <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/themes-light.png" width="860" alt="4 つのカードパレット：Kanagawa、Tokyo Night、Gruvbox、Rosé Pine（ライト／ダーク）">
  </picture>
</p>
</details>

---

## 💡 実践ワークフロー

### 読んでいる文章から単語を拾う

「生成」ページを **文章から** に切り替え、1 文または段落ごと貼り付けます。知らない単語やフレーズをタップし、**整理** を押すと辞書形と母語の短い訳つきのリストにまとまります。「文章から」は今のところ英語とスペイン語のみ対応です。

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/from-text.png" width="860" alt="文章から：貼り付けた段落で印をつけた単語と、整理されたリスト">
</p>

- **単語だけでなくフレーズごと抽出** — *perdí la noción del tiempo* で *noción* をタップすると、*perder la noción del tiempo* として取り出します。
- **文脈つきでカード化** — 元の文と一緒に生成するため、その文で使われている意味だけに絞られます。
- **文ごとに確認して調整** — チェックの切り替え・編集・単語／フレーズ切替に加え、必要な文の例文カードも追加できます。

### 間違えた STEM 問題をカードにする

宿題や過去問の写真を撮り、「生成」ページを **STEM** にして貼り付け／ドロップします（画像を受け付けるメインモデル、たとえば推奨の Gemini モデルが必要です）：

- **画像なしで読める問題文と段階的な解法** — MathJax で数式をきれいに整え、計算手順だけでなく「どの手がかりから解法に気づくか」を示します。
- **先生に聞くように追加で質問** — カードを保存後、書き直し欄に*「この解法を自分で思いつくにはどう考えればいい？」*などと入力して **書き直す** を押すと、発想の仕方を学ぶ新しいカードを作成できます（**もう一度保存** で両方を残せ、**元に戻す** で元に戻せます）。
- **保存前にチェック＆修正** — 任意のフィールドをインライン編集でき、崩れた数式は **AI で修正** でワンクリック修復。

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-follow-up.png" width="860" alt="解法カード、書き直し欄に入力した追加の質問、解法の導き方を説明する新しいカード"><br>
  <sub>追加の質問ひとつで、解法カードが「どう思いつくか」のカードに</sub>
</p>

<details>
<summary>各分野の AI 生成 STEM 図解を見る</summary>

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-diagrams.png" width="860" alt="6 枚の STEM 図解：斜方投射、直角三角形の垂線、凸関数の弦、68-95-99.7 則、二分探索木、単利と複利"><br>
  <sub>物理・幾何・微積・統計・データ構造・金融まで、各カードの数値に合わせて自動描画（ラベルはカードの言語に追従）</sub>
</p>
</details>

---

## 🚀 1 分クイックスタート

必要なのは [uv](https://docs.astral.sh/uv/getting-started/installation/) だけ（Python 環境は自動管理されます）：

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

インストール不要で最新版をそのまま起動：

```bash
uvx --from ankinote-ai@latest ankinote-web
```

ブラウザで **<http://127.0.0.1:8000>** を開くと、初回**セットアップウィザード**が案内します：

1. **AI プロバイダー** — Gemini API キーを 1 つ貼るだけでテキスト・画像・音声をすべて設定。OpenAI・Claude・DeepSeek・カスタムエンドポイントも選べ、画像と音声はそれぞれの行から別の提供元（fal.ai・Google Cloud TTS など）を設定できます。
2. **Anki 連携** — [AnkiConnect](https://ankiweb.net/shared/info/2055492159) を入れたデスクトップ版 Anki を起動しておけば自動接続し、ノートタイプも作成します。*（デスクトップ版がないサーバーでは**内蔵 Anki** を選び AnkiWeb にサインイン。）*
3. **言語・テーマ・最初の 1 枚** — 学習言語とカラーパレットを選び、ウィザード内で最初のカードを作成・保存します。

グローバルコマンドとしてインストールする場合：

```bash
uv tool install ankinote-ai
ankinote-web
```

> [!TIP]
> **FSRS を使う方へ：** 1 分で設定できる [Anki デッキ＆FSRS 設定ガイド](docs/anki-setup.md) で、全サブデッキの関連カード延期（Bury siblings）と新規カード順をまとめて整えられます。

---

## 🐳 Docker でセルフホスト

自宅サーバーや NAS で常時稼働させておけば、PC の電源を切っていてもスマホのブラウザからいつでもカードを作れます。*（普段 Anki を使う PC では上のクイックスタートだけで十分です。）* マルチアーキテクチャイメージ（`amd64` + `arm64`）を `ghcr.io/ankinote-ai/ankinote` と `ignity21/ankinote-ai` で公開しています。

```bash
# 内蔵 Anki + AnkiWeb 同期（デスクトップ版 Anki 不要）
cd deploy/headless
cp .env.example .env      # 任意：AnkiWeb アカウントやポートなどを設定
docker compose up -d      # http://localhost:8080 を開く
```

> [!IMPORTANT]
> AnkiNote 自体にはログイン機能がありません。自宅ネットワーク・Tailscale、または認証つきリバースプロキシの背後に置いてください。独自ホスト名（`ANKINOTE_ALLOWED_HOSTS`）、リバースプロキシ設定、`deploy/standard`（AnkiConnect 連携）の詳細は [Docker デプロイガイド](deploy/README.md) をご覧ください。

---

## ⌨️ CLI と AI エージェント

`ankinote` CLI は Web アプリと同じ設定を使ってターミナルからカードを作成でき、Claude Code や Codex などの AI エージェントからもそのまま呼び出せます。

```bash
# 本のページ写真から下線を引いた単語をエージェントに拾わせて一括生成
ankinote word batch serendipity ephemeral eloquent

# 単語リストファイルから一括生成（1 行 1 項目）
ankinote word batch --file words.txt --rpm 30
```

- 引数なしで `ankinote` を実行すると対話式の設定メニューが開きます。
- `ankinote skill install` を一度実行すると（アップデート後にも再実行）、AI エージェントにコマンドの使い方を教えられます。
- フレーズ・例文・STEM・文脈つき JSONL の詳細は [CLI 使い方ガイド](docs/cli-usage.md) を参照してください。*（CLI で作ったカードはプレビューなしで直接 Anki に保存されます。）*

---

## 🤖 対応プロバイダー

| 機能 | 組み込みプリセット・互換性 |
| --- | --- |
| **テキスト生成** | Gemini、OpenAI、Claude、DeepSeek、または任意の OpenAI 互換エンドポイント（`litellm` 経由） |
| **画像生成** | Gemini、OpenAI (`gpt-image`)、fal.ai |
| **音声合成 (TTS)** | Gemini TTS、OpenAI TTS、Google Cloud TTS |

API キーや設定はすべてローカルの `~/.config/ankinote/settings.json` に保存されます。対応言語ペア、発音アクセント、Google Cloud TTS の設定注意点、動作要件、環境変数の一覧は [設定・プロバイダー・対応言語リファレンス](docs/configuration.md) をご覧ください。

---

## 📚 ドキュメント

- [カードの種類](docs/card-types.md)（英語） — 種類ごとの入力、カードの中身、「文章から」と STEM の使い方
- [Anki デッキ＆FSRS 設定ガイド](docs/anki-setup.md) — おすすめのデッキ設定、関連カード延期、1 日の上限
- [設定・プロバイダー・対応言語リファレンス](docs/configuration.md) — 対応言語、TTS 詳細、動作要件、環境変数
- [Docker デプロイガイド](deploy/README.md) — Headless／Standard 構成、Tailscale、リバースプロキシ、移行手順
- [CLI 使い方ガイド](docs/cli-usage.md) — ターミナル操作、バッチ処理、STEM オプション
- [ノートタイプリファレンス](docs/NoteType.org) — フィールドとテンプレート構造
- [Agent Skill](src/ankinote/skills/ankinote-cli/SKILL.md) — AI コーディングアシスタント連携用

---

## 🛠️ 開発者向け

```bash
git clone https://github.com/ankinote-ai/ankinote.git
cd ankinote

uv sync                   # Python 依存をインストール（Python 3.14+）
make web-dev              # Svelte + Vite フロントエンド開発サーバー
uv run ankinote-web       # FastAPI バックエンド（ANKINOTE_API_DOCS=1 で /api/docs を公開）

make test                 # pytest テスト実行
make format && make check # ruff フォーマット／Lint + ty 型チェック
```

## 🌐 コミュニティとライセンス

- [GitHub Discussions](https://github.com/ankinote-ai/ankinote/discussions) — 質問・アイデア・作成したカードの共有
- [LINUX DO](https://linux.do/)
- [MIT License](LICENSE) の下で公開されています
