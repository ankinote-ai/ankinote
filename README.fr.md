# AnkiNote

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/mark-dark.svg">
    <img src="docs/brand/mark-light.svg" width="96" alt="AnkiNote logo">
  </picture>
</p>

<p align="center">
  <strong>Transformez n'importe quel mot, phrase ou problème STEM en une carte Anki prête à réviser en quelques secondes.</strong>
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
  <img src="docs/img/demo-hero.gif" width="860" alt="Démo d'AnkiNote : saisir un mot, générer la carte, la retourner">
</p>

Créer de bonnes cartes Anki ne devrait pas prendre plus de temps que de les réviser. **AnkiNote** est un studio de cartes Anki propulsé par l'IA qui transforme un mot, une expression, une phrase ou un problème STEM en une carte complète et soignée — avec définitions, exemples, moyens mnémotechniques, illustrations et audio naturel — puis l'enregistre directement dans votre Anki.

Fini la mise en forme manuelle et les copier-coller entre ChatGPT et Anki. Utilisez votre propre clé API, hébergez-le où vous voulez et révisez sur téléphone, tablette ou ordinateur.

---

## ✨ Pourquoi AnkiNote ?

- **Fonctionne avec votre Anki** — Envoie les cartes directement dans Anki Desktop via AnkiConnect sans collection en double, ou utilise l'Anki intégré avec synchro AnkiWeb sur serveur domestique/NAS pour créer des cartes depuis votre téléphone.
- **Configuration en une seule clé** — Collez une clé Gemini dans l'assistant en 5 étapes pour configurer texte, images et voix, ou combinez vos fournisseurs préférés.
- **4 modes de cartes : Mot, Expression, Phrase et STEM**
  - **Apprentissage des langues** : Définitions, exemples authentiques, astuces mnémotechniques, illustrations IA et audio TTS en **anglais, français, espagnol, allemand, japonais, chinois (simplifié et traditionnel, avec ruby/pinyin) et coréen (bêta)** — dans n'importe quelle paire de langues, ou l'anglais expliqué en anglais simple (bêta, cartes de mots et d'expressions). Les cartes d'anglais suivent l'anglais américain et celles d'espagnol l'espagnol d'Amérique latine, à l'écrit, et à l'audio avec Google Cloud TTS ou OpenAI (la voix Gemini choisit son propre accent).
  - **STEM & résolution de problèmes** : Saisissez un énoncé ou **déposez la photo d'un exercice** pour générer une carte pas à pas avec formules MathJax et schémas optionnels.
- **Aperçu en direct, édition directe & réécriture IA** — Retournez recto/verso et basculez clair/sombre avant d'enregistrer ; modifiez chaque champ directement, faites réécrire une explication STEM par l'IA ou réparez le LaTeX cassé en un clic (avec annulation).
- **Thèmes de cartes soignés** — **Rosé Pine**, **Kanagawa**, **Tokyo Night** et **Gruvbox** en modes clair et sombre, adaptés au bureau comme au mobile.
- **Prêt pour la CLI et les agents IA** — Utilisez la CLI `ankinote` depuis le terminal ou laissez Claude Code, Codex ou tout autre agent transformer vos lectures en cartes.

---

## 📸 Aperçu des cartes et de l'interface

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="docs/img/showcase-word.png" alt="Carte de langue : définition, illustration et exemples"><br><sub>Carte de langue : définition, illustration et exemples</sub></td>
    <td width="50%" valign="top" align="center"><img src="docs/img/showcase-stem.png" alt="Carte STEM : formules et solution pas à pas"><br><sub>Carte STEM : formules et solution pas à pas</sub></td>
  </tr>
</table>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/themes-dark.png">
    <img src="docs/img/themes-light.png" width="860" alt="Quatre palettes de cartes : Kanagawa, Tokyo Night, Gruvbox et Rosé Pine, en clair et en sombre">
  </picture>
</p>

---

## 🚀 Démarrage rapide (1 minute)

Le seul prérequis est [uv](https://docs.astral.sh/uv/getting-started/installation/) (il gère Python automatiquement) :

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Lancez AnkiNote directement sans installation (démarre toujours la dernière version) :

```bash
uvx --from ankinote-ai@latest ankinote-web
```

Ouvrez **<http://127.0.0.1:8000>** dans votre navigateur. Au premier lancement, **l'assistant de configuration** vous guide :

1. **Fournisseur IA** — Collez une clé Gemini (texte, image et voix inclus) ou ouvrez **Avancé** pour OpenAI, Claude, DeepSeek, fal.ai ou des endpoints personnalisés.
2. **Connexion Anki** — Ouvrez Anki Desktop avec le module [AnkiConnect](https://ankiweb.net/shared/info/2055492159) installé ; l'assistant le détecte et crée les types de notes. *(Sur un serveur sans Anki Desktop, choisissez **Anki intégré** et connectez-vous à AnkiWeb.)*
3. **Langues** — Sélectionnez votre langue maternelle et la langue cible.
4. **Apparence** — Choisissez la palette de couleurs et le mode clair ou sombre ; vos cartes Anki adoptent la même palette.
5. **Première carte** — Générez et enregistrez votre première carte directement depuis l'assistant.

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="docs/img/wizard-api.png" alt="Assistant de configuration, étape 1 : connecter un modèle d'IA"><br><sub>Assistant de configuration, étape 1 : connecter un modèle d'IA</sub></td>
    <td width="50%" valign="top" align="center"><img src="docs/img/wizard-anki-account.png" alt="Assistant de configuration, étape 2 : connecter Anki"><br><sub>Assistant de configuration, étape 2 : connecter Anki</sub></td>
  </tr>
</table>

Pour l'installer globalement :

```bash
uv tool install ankinote-ai
ankinote-web
```

> [!NOTE]
> - **Prérequis :** Sous Linux, `ankinote-ai` requiert `glibc >= 2.35` (Ubuntu 22.04+, Debian 12+ ou équivalent). Compatible également avec macOS 12+ et Windows.
> - **Vérification des mises à jour :** Quelle que soit l'installation, AnkiNote vérifie sur PyPI au démarrage puis une fois par jour et affiche la commande de mise à jour dans **Réglages → À propos**. Définissez `ANKINOTE_UPDATE_CHECK=0` pour désactiver cette vérification.

---

## 🐳 Auto-hébergement avec Docker

Hébergez AnkiNote 24h/24 sur un serveur domestique ou un NAS pour créer des cartes depuis votre téléphone à tout moment, même ordinateur éteint. Sur l'ordinateur où vous utilisez Anki, Docker est inutile : le Démarrage rapide ci-dessus suffit. Images multi-arch (`amd64` + `arm64`) publiées sur `ghcr.io/ankinote-ai/ankinote` et `ignity21/ankinote-ai`.

```bash
# Anki intégré + synchro AnkiWeb, sans application de bureau
cd deploy/headless
cp .env.example .env      # optionnel : ANKIWEB_USERNAME / ANKIWEB_PASSWORD, port, etc.
docker compose up -d      # ouvrez http://localhost:8080
```

Pour que le conteneur utilise un Anki Desktop avec AnkiConnect, utilisez `deploy/standard`. Consultez [`deploy/README.md`](deploy/README.md) pour toutes les options de déploiement, les conseils de proxy inverse et les guides de migration.

> [!IMPORTANT]
> - **Pas d'authentification intégrée :** Gardez AnkiNote sur votre réseau domestique ou un réseau privé comme Tailscale ; ne l'exposez sur Internet que derrière un proxy inverse demandant une authentification.
> - **Noms d'hôte personnalisés (`ANKINOTE_ALLOWED_HOSTS`) :** Par défaut, AnkiNote ne répond qu'à `localhost` et aux adresses IP. Pour y accéder via un nom d'hôte (proxy inverse ou nom Tailscale), indiquez-le dans `ANKINOTE_ALLOWED_HOSTS` (séparé par des virgules) — même si le proxy transfère vers une IP — sinon l'enregistrement, la synchro et les listes de modèles échoueront avec `403`.

---

## ⌨️ Depuis le terminal ou un agent IA

La commande `ankinote` crée des cartes sans ouvrir le navigateur et utilise les mêmes réglages que l'application web. N'importe quel agent IA capable d'exécuter des commandes (Claude Code, Codex, …) peut donc s'en servir pour vous.

**À partir d'une photo de votre lecture.** Photographiez une page où vous avez souligné des mots nouveaux et dites à votre agent : *« Fais des cartes Anki avec les mots soulignés. »* Il lit l'image, repère les mots et exécute :

```bash
ankinote word batch serendipity ephemeral eloquent
```

**À partir d'une liste existante.** Un mot par ligne :

```bash
ankinote word batch --file words.txt --rpm 30
```

Les cartes créées par la CLI vont directement dans Anki, sans aperçu. Pour vérifier chaque carte avant de l'enregistrer, collez plutôt la même liste dans la page Générer de l'application web.

Lancez `ankinote` seul pour ouvrir un menu dans le terminal. Le [Guide d'utilisation CLI](docs/cli-usage.md) couvre expressions, phrases, STEM et toutes les options. Pour apprendre ces commandes à votre agent, lancez une fois `ankinote skill install` (et après chaque mise à jour).

---

## 💡 Flux de travail pratiques

Au-delà de la recherche de mots isolés, deux méthodes accélèrent beaucoup la création de cartes au quotidien :

### Apprendre un mot dans la phrase où on l'a rencontré

Collez une phrase d'un article ou d'un livre dans **Générer** et mettez le mot (ou chaque partie d'une expression) entre crochets. Les lignes sans crochets restent des mots simples, donc les deux peuvent être traités dans le même lot :

```text
We sat on the [bank] of the river.
I'll [pick] you [up] at six.
```

- **Un seul sens, sans superflu** — N'explique que le sens employé dans la phrase (« bank » comme rive, pas toutes les entrées du dictionnaire).
- **Votre phrase reste le premier exemple** — Vous révisez le mot mot pour mot dans le contexte où vous l'avez rencontré.
- **N'importe quelle forme, n'importe quelle langue** — Marquez la forme vue (`ran`, `食べた`, ou l'allemand `Ich [rufe] dich [an]`) ; la carte donne la forme du dictionnaire.

### Faire une carte d'un exercice STEM raté

Prenez en photo un exercice de devoir ou d'annale, passez **Générer** sur **STEM** et collez ou déposez l'image (choisissez **Problème** ou laissez **Auto**) :

- **Votre exercice exact, autonome** — Réécrit l'énoncé au recto pour qu'il se lise sans l'image, avec la réponse finale et la solution pas à pas au verso.
- **Comment trouver la méthode** — Met en avant l'indice de l'énoncé qui mène à la stratégie de résolution, pas seulement le calcul.
- **Vérifiez avant d'enregistrer** — L'aperçu affiche MathJax ; ajustez une étape avec **Modifier les champs** ou réparez les formules avec **Corriger avec l’IA**. *(Nécessite un modèle principal acceptant les images, comme le modèle Gemini recommandé.)*

---

## 🤖 Fournisseurs pris en charge

| Capacité | Préréglages et compatibilité |
| --- | --- |
| **Génération de texte** | Gemini, OpenAI, Claude, DeepSeek ou tout endpoint compatible OpenAI (via `litellm`) |
| **Génération d'images** | Gemini, OpenAI (`gpt-image`), fal.ai |
| **Synthèse vocale (TTS)** | Gemini TTS, OpenAI TTS, Google Cloud TTS |

Toutes vos clés API et réglages restent sur votre machine, dans `~/.config/ankinote/settings.json`.

> [!NOTE]
> Google Cloud TTS requiert sa propre clé Google Cloud (restreinte à l'API Cloud Text-to-Speech) avec la facturation activée sur le projet, même dans le quota mensuel gratuit ; une clé AI Studio est limitée à l'API Gemini et ne fonctionne pas. L'assistant détaille les étapes sous *Configurer chaque contenu séparément*.

---

## 🛠️ Développement

```bash
git clone https://github.com/ankinote-ai/ankinote.git
cd ankinote

uv sync                   # installer les dépendances Python (Python 3.14+)
make web-dev              # serveur de dev Svelte + Vite
uv run ankinote-web       # serveur backend FastAPI

make test                 # lancer les tests pytest
make format               # formater avec ruff
make check                # lint et vérification des types (ruff + ty)
```

---

## 📚 Documentation

- [Guide d'utilisation CLI](docs/cli-usage.md)
- [Guide de déploiement Docker](deploy/README.md)
- [Référence des types de notes](docs/NoteType.org)
- [Agent Skill](src/ankinote/skills/ankinote-cli/SKILL.md) — pour utiliser AnkiNote avec des assistants de code IA

## 🌐 Communauté

- [GitHub Discussions](https://github.com/ankinote-ai/ankinote/discussions) — questions, idées et les cartes que vous avez créées

## 📄 Licence

Licence MIT — voir [LICENSE](LICENSE) pour plus de détails.
