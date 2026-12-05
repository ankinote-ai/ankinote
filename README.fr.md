# AnkiNote

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/brand/mark-dark.svg">
    <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/brand/mark-light.svg" width="96" alt="AnkiNote logo">
  </picture>
</p>

<p align="center">
  <strong>Transformez n’importe quel mot, phrase ou exercice STEM en une carte Anki prête à réviser en quelques secondes.</strong>
</p>

<p align="center">
  <a href="https://pypi.org/project/ankinote-ai/"><img src="https://img.shields.io/pypi/v/ankinote-ai?color=blue&logo=pypi&logoColor=white" alt="PyPI version"></a>
  <a href="https://pypi.org/project/ankinote-ai/"><img src="https://img.shields.io/pypi/pyversions/ankinote-ai?color=blue&logo=python&logoColor=white" alt="Python versions"></a>
  <a href="https://github.com/ankinote-ai/ankinote/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/ankinote-ai?color=blue" alt="License"></a>
  <a href="https://codecov.io/gh/ankinote-ai/ankinote"><img src="https://img.shields.io/codecov/c/github/ankinote-ai/ankinote?logo=codecov&logoColor=white" alt="Codecov"></a>
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-Hant.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <a href="README.es.md">Español</a> | <strong>Français</strong>
</p>

---

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/demo-hero.gif" width="860" alt="Démo AnkiNote : saisir un mot, générer la carte, la retourner">
</p>

**Faites en sorte que chaque carte mérite votre temps.** En créer une prend quelques secondes, et chaque carte vaut les révisions qu’elle demande. **AnkiNote** est un studio de cartes Anki propulsé par l’IA (avec votre propre clé API) qui transforme un mot, une expression, une phrase ou un exercice STEM en carte complète et soignée — explications, exemples naturels, moyens mnémotechniques, illustrations et audio — puis l’enregistre directement dans votre Anki.

Fini la mise en forme manuelle et les allers-retours copier-coller entre ChatGPT et Anki. Collez une clé API, lancez-le en local ou sur un serveur domestique, et révisez sur téléphone, tablette ou ordinateur.

---

## ✨ Ce que vous obtenez

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/showcase-word.png" alt="Carte de langue : définition, illustration et exemples"><br><sub>Carte de langue : définition, illustration et exemples</sub></td>
    <td width="50%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/showcase-stem.png" alt="Carte STEM : formules et solution pas à pas"><br><sub>Carte STEM : formules et solution pas à pas</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-word-night.png" width="260" alt="Carte de mot dans AnkiMobile"><br><sub>Carte de mot dans AnkiMobile</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/phone-text.png" width="260" alt="D’un texte sur téléphone"><br><sub>D’un texte sur téléphone</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-stem.png" width="260" alt="Carte STEM dans AnkiMobile"><br><sub>Carte STEM dans AnkiMobile</sub></td>
  </tr>
</table>

- **Quatre modes, une seule idée par carte** — Mots, expressions, phrases et exercices STEM : des cartes concises, précises et sans indice involontaire. Une forme irrégulière comme *went* obtient même sa propre carte (*go – went – gone*).
- **Écrit pour votre langue maternelle** — Les confusions et notes ciblent les erreurs que font réellement les locuteurs de votre langue (par exemple, un hispanophone qui apprend *actually* est prévenu que le mot ne veut pas dire « actualmente »). Vous apprenez l’anglais américain, expliqué en chinois (simplifié ou traditionnel), en japonais, en coréen ou en espagnol, ou en anglais simple (bêta, cartes de mots et d’expressions seulement) ; l’espagnol d’Amérique latine, expliqué en anglais, en chinois, en japonais ou en coréen ; ou le français de France, le japonais ou le coréen, expliqués en anglais ou en chinois. D’autres langues suivront une à une une fois leurs cartes validées.
- **Vérifié sur de vraies cartes, pas seulement sur des prompts** — Chaque type de carte est testé sur de vraies sorties de Gemini, OpenAI, DeepSeek et Claude (jusqu’au modèle le plus économique de chacun), et une paire de langues n’est proposée qu’après validation.
- **Aperçu en direct, édition intégrée et thèmes sombres** — Retournez recto/verso et clair/sombre avant d’enregistrer, modifiez n’importe quel champ sur place ou réparez le LaTeX en un clic. Choisissez parmi **Rosé Pine**, **Kanagawa**, **Tokyo Night** et **Gruvbox** — les cartes suivent automatiquement le mode nuit d’Anki sur ordinateur, AnkiDroid et AnkiMobile.
- **Compatible avec votre Anki existant** — Écrit directement dans Anki Desktop via AnkiConnect sans dupliquer votre collection, ou utilise Anki intégré avec synchronisation AnkiWeb sur un serveur domestique ou un NAS.

<details>
<summary>Voir les 4 thèmes de cartes (clair et sombre)</summary>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/themes-dark.png">
    <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/themes-light.png" width="860" alt="Quatre palettes de cartes : Kanagawa, Tokyo Night, Gruvbox et Rosé Pine, en clair et en sombre">
  </picture>
</p>
</details>

---

## 💡 Flux de travail essentiels

### Relevez les mots directement depuis vos lectures

Passez **Générer** sur **D’un texte** et collez une phrase ou un paragraphe entier. Touchez les mots et expressions inconnus, puis cliquez sur **Trier** pour obtenir une liste propre à la forme du dictionnaire avec de courtes gloses dans votre langue. Pour l’instant, D’un texte ne fonctionne qu’avec l’anglais et l’espagnol.

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/from-text.png" width="860" alt="D’un texte : mots marqués dans un paragraphe collé et la liste que Trier en a tirée">
</p>

- **Capture toute l’expression** — Touchez *noción* dans *« perdí la noción del tiempo »* et AnkiNote extrait *« perder la noción del tiempo »*.
- **Des cartes en contexte** — Chaque carte est générée avec sa phrase d’origine afin de ne couvrir que le sens employé là.
- **Vérifiez phrase par phrase** — Décochez, modifiez, basculez entre mot et expression ou ajoutez une carte de phrase avant de générer.

### Transformez un exercice STEM raté en carte

Prenez en photo un exercice de devoir ou d’examen, passez **Générer** sur **STEM** et déposez ou collez l’image (cela nécessite un modèle principal qui accepte les images, comme le modèle Gemini recommandé) :

- **Énoncé autonome et solution pas à pas** — Réécrit l’exercice avec des formules MathJax et met en évidence l’indice de l’énoncé qui mène à la méthode, pas seulement le calcul.
- **Posez une question de suivi comme à un prof** — Enregistrez la carte, tapez par exemple *« Apprends-moi à trouver cette solution par moi-même »* puis cliquez sur **Réécrire** pour créer une carte dédiée à la démarche (**Enregistrer à nouveau** garde les deux ; **Annuler** rétablit la première).
- **Modifiez ou réparez avant d’enregistrer** — Ajustez n’importe quel champ en ligne ou réparez les formules cassées en un clic avec **Corriger avec l’IA**.

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-follow-up.png" width="860" alt="Une carte de solution, la question tapée dans le champ de réécriture et la nouvelle carte sur la façon de trouver la méthode"><br>
  <sub>Une seule question de suivi transforme une carte de solution en carte sur la manière de trouver la méthode</sub>
</p>

<details>
<summary>Voir des schémas STEM générés par l’IA dans plusieurs disciplines</summary>

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-diagrams.png" width="860" alt="Six schémas STEM : tir parabolique, hauteur d’un triangle rectangle, corde d’une fonction convexe, règle 68-95-99.7, arbre binaire de recherche, intérêts simples et composés"><br>
  <sub>Schémas tracés à partir des valeurs propres à chaque carte en physique, géométrie, analyse, statistiques, structures de données et finance (les étiquettes suivent la langue de la carte)</sub>
</p>
</details>

---

## 🚀 Démarrage rapide

Le seul prérequis est [uv](https://docs.astral.sh/uv/getting-started/installation/) (il gère Python automatiquement) :

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Lancez AnkiNote directement sans installation (démarre toujours la dernière version) :

```bash
uvx --from ankinote-ai@latest ankinote-web
```

Ouvrez **<http://127.0.0.1:8000>** dans votre navigateur. Au premier lancement, l’**Assistant de configuration** vous guide pas à pas :

1. **Fournisseur d’IA** — Collez une seule clé API Gemini (couvre texte, images et voix), ou choisissez OpenAI, Claude, DeepSeek ou un endpoint personnalisé, et configurez les images et l’audio depuis leur propre ligne (fal.ai, Google Cloud TTS…).
2. **Connexion à Anki** — Ouvrez Anki Desktop avec le greffon [AnkiConnect](https://ankiweb.net/shared/info/2055492159) ; l’assistant se connecte et crée les types de note. *(Sur un serveur sans Anki Desktop, choisissez **Anki intégré** et connectez-vous à AnkiWeb.)*
3. **Langues, thème et première carte** — Choisissez vos langues et votre palette, puis générez et enregistrez votre première carte dans l’assistant.

Pour l’installer globalement comme commande :

```bash
uv tool install ankinote-ai
ankinote-web
```

> [!TIP]
> **Vous utilisez FSRS dans Anki ?** Suivez le court [Guide des paquets et de FSRS](docs/anki-setup.md) pour activer l’enterrement des cartes sœurs et l’ordre de collecte sur tous les sous-paquets en une fois.

---

## 🐳 Auto-hébergement avec Docker

Faites tourner AnkiNote 24 h/24 sur un serveur domestique ou un NAS pour créer des cartes depuis le navigateur de votre téléphone, même ordinateur éteint. *(Sur l’ordinateur où vous utilisez Anki Desktop, le Démarrage rapide ci-dessus suffit.)* Des images multi-architectures (`amd64` + `arm64`) sont publiées sur `ghcr.io/ankinote-ai/ankinote` et `ignity21/ankinote-ai`.

```bash
# Anki intégré + synchronisation AnkiWeb (sans application de bureau)
cd deploy/headless
cp .env.example .env      # optionnel : identifiants AnkiWeb, port, etc.
docker compose up -d      # ouvrez http://localhost:8080
```

> [!IMPORTANT]
> AnkiNote ne possède pas de connexion intégrée : gardez-le sur votre réseau local, sur Tailscale ou derrière un reverse proxy avec authentification. Consultez le [Guide de déploiement Docker](deploy/README.md) pour les noms d’hôte personnalisés (`ANKINOTE_ALLOWED_HOSTS`), la configuration reverse proxy et `deploy/standard` (AnkiConnect).

---

## ⌨️ CLI et agents IA

La CLI `ankinote` crée des cartes depuis le terminal en partageant la configuration de l’application web : tout agent IA capable d’exécuter des commandes (Claude Code, Codex, etc.) peut ainsi fabriquer vos cartes.

```bash
# Transforme les mots soulignés sur la photo d’un livre (via votre agent) en cartes
ankinote word batch serendipity ephemeral eloquent

# Génération par lot depuis un fichier (un élément par ligne)
ankinote word batch --file words.txt --rpm 30
```

- Lancez `ankinote` seul pour ouvrir un menu interactif de réglages.
- Exécutez `ankinote skill install` une fois (puis après chaque mise à jour) pour apprendre ces commandes à votre agent IA.
- Consultez le [Guide d’utilisation de la CLI](docs/cli-usage.md) pour les expressions, phrases, STEM et le format JSONL avec contexte. *(Les cartes CLI sont enregistrées directement dans Anki ; collez votre liste dans l’app web pour prévisualiser d’abord.)*

---

## 🤖 Fournisseurs pris en charge

| Capacité | Préréglages intégrés et compatibilité |
| --- | --- |
| **Génération de texte** | Gemini, OpenAI, Claude, DeepSeek ou tout endpoint compatible OpenAI (via `litellm`) |
| **Génération d’images** | Gemini, OpenAI (`gpt-image`), fal.ai |
| **Synthèse vocale (TTS)** | Gemini TTS, OpenAI TTS, Google Cloud TTS |

Toutes les clés API et réglages restent localement dans `~/.config/ankinote/settings.json`. Pour les paires de langues prises en charge, les accents TTS, la configuration Google Cloud TTS, les prérequis système et les variables d’environnement, consultez [Configuration, fournisseurs et langues](docs/configuration.md).

---

## 📚 Documentation

- [Types de cartes](docs/card-types.md) (en anglais) — quoi saisir pour chaque type, ce que contient la carte et comment utiliser D’un texte et STEM
- [Configuration des paquets et de FSRS](docs/anki-setup.md) — préréglages recommandés, cartes sœurs et limites quotidiennes
- [Configuration, fournisseurs et langues](docs/configuration.md) — langues prises en charge, détails TTS, prérequis et variables d’environnement
- [Guide de déploiement Docker](deploy/README.md) — piles headless et standard, Tailscale, reverse proxies et migration
- [Guide d’utilisation de la CLI](docs/cli-usage.md) — commandes terminal, lots et options STEM
- [Référence des types de note](docs/NoteType.org) — champs et structure des modèles
- [Agent Skill](src/ankinote/skills/ankinote-cli/SKILL.md) — pour utiliser AnkiNote avec des assistants de code IA

---

## 🛠️ Développement

```bash
git clone https://github.com/ankinote-ai/ankinote.git
cd ankinote

uv sync                   # installer les dépendances Python (Python 3.14+)
make web-dev              # serveur de développement Svelte + Vite
uv run ankinote-web       # backend FastAPI (ANKINOTE_API_DOCS=1 active /api/docs)

make test                 # suite de tests pytest
make format && make check # formatage/lint ruff + vérification des types ty
```

## 🌐 Communauté et licence

- [GitHub Discussions](https://github.com/ankinote-ai/ankinote/discussions) — questions, idées et cartes que vous avez créées
- [LINUX DO](https://linux.do/)
- Distribué sous [Licence MIT](LICENSE)
