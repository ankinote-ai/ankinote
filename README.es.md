# AnkiNote

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/brand/mark-dark.svg">
    <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/brand/mark-light.svg" width="96" alt="AnkiNote logo">
  </picture>
</p>

<p align="center">
  <strong>Convierte cualquier palabra, frase o problema STEM en una tarjeta de Anki lista para repasar en segundos.</strong>
</p>

<p align="center">
  <a href="https://pypi.org/project/ankinote-ai/"><img src="https://img.shields.io/pypi/v/ankinote-ai?color=blue&logo=pypi&logoColor=white" alt="PyPI version"></a>
  <a href="https://pypi.org/project/ankinote-ai/"><img src="https://img.shields.io/pypi/pyversions/ankinote-ai?color=blue&logo=python&logoColor=white" alt="Python versions"></a>
  <a href="https://github.com/ankinote-ai/ankinote/blob/main/LICENSE"><img src="https://img.shields.io/pypi/l/ankinote-ai?color=blue" alt="License"></a>
  <a href="https://codecov.io/gh/ankinote-ai/ankinote"><img src="https://img.shields.io/codecov/c/github/ankinote-ai/ankinote?logo=codecov&logoColor=white" alt="Codecov"></a>
</p>

<p align="center">
  <a href="README.md">English</a> | <a href="README.zh-CN.md">简体中文</a> | <a href="README.zh-Hant.md">繁體中文</a> | <a href="README.ja.md">日本語</a> | <strong>Español</strong> | <a href="README.fr.md">Français</a>
</p>

---

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/demo-hero.gif" width="860" alt="Demo de AnkiNote: escribe una palabra, genera la tarjeta y dale la vuelta">
</p>

**Haz que cada tarjeta merezca tu tiempo.** Crearla lleva segundos y cada tarjeta justifica el tiempo que cuesta repasarla. **AnkiNote** es un estudio de tarjetas de Anki con IA (trae tu propia clave API) que convierte una palabra, expresión, oración o problema STEM en una tarjeta completa y bien diseñada — con explicaciones, ejemplos naturales, trucos de memoria, ilustraciones y audio — y la guarda directamente en tu Anki.

Sin formato manual. Sin copiar y pegar entre ChatGPT y Anki. Pega una sola clave API, ejecútalo en tu equipo o en un servidor doméstico y repasa en tu móvil, tableta u ordenador.

---

## ✨ Qué obtienes

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/showcase-word.png" alt="Tarjeta de idioma: definición, ilustración y ejemplos"><br><sub>Tarjeta de idioma: definición, ilustración y ejemplos</sub></td>
    <td width="50%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/showcase-stem.png" alt="Tarjeta STEM: fórmulas y solución paso a paso"><br><sub>Tarjeta STEM: fórmulas y solución paso a paso</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-word-night.png" width="260" alt="Tarjeta de palabra en AnkiMobile"><br><sub>Tarjeta de palabra en AnkiMobile</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/phone-text.png" width="260" alt="De un texto en el móvil"><br><sub>De un texto en el móvil</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-stem.png" width="260" alt="Tarjeta STEM en AnkiMobile"><br><sub>Tarjeta STEM en AnkiMobile</sub></td>
  </tr>
</table>

- **Cuatro modos, una sola idea por tarjeta** — Palabras, expresiones, oraciones y problemas STEM: tarjetas breves, precisas y sin pistas que arruinen la respuesta. Incluso una forma irregular como *went* tiene su propia tarjeta (*go – went – gone*).
- **Escrito para tu lengua materna** — Las confusiones y notas apuntan a los errores que de verdad cometen los hablantes de tu idioma (por ejemplo, al aprender *actually*, te avisa de que no significa «actualmente»). Aprendes inglés estadounidense, con explicaciones en chino (simplificado o tradicional), japonés, coreano o español, o en inglés sencillo (beta, solo tarjetas de palabras y expresiones); español de Latinoamérica, con explicaciones en inglés, chino, japonés o coreano; o francés de Francia, japonés o coreano, con explicaciones en inglés o chino. Los demás idiomas llegarán uno a uno cuando sus tarjetas pasen la revisión.
- **Probado con tarjetas reales, no solo con prompts** — Cada tipo de tarjeta se verifica sobre salidas reales de Gemini, OpenAI, DeepSeek y Claude (hasta el modelo más económico de cada uno), y cada par de idiomas se activa solo tras pasar la revisión.
- **Vista previa en vivo, edición directa y temas oscuros** — Voltea anverso/reverso y claro/oscuro antes de guardar, edita cualquier campo al momento o repara LaTeX roto en un clic. Elige entre **Rosé Pine**, **Kanagawa**, **Tokyo Night** y **Gruvbox**: las tarjetas siguen automáticamente el modo nocturno de Anki en escritorio, AnkiDroid y AnkiMobile.
- **Funciona con tu Anki actual** — Envía las tarjetas directo a Anki Desktop por AnkiConnect sin duplicar colecciones, o usa Anki integrado con sincronización de AnkiWeb en un servidor doméstico o NAS.

<details>
<summary>Ver los 4 temas de tarjetas (claro y oscuro)</summary>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/themes-dark.png">
    <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/themes-light.png" width="860" alt="Cuatro paletas de tarjetas: Kanagawa, Tokyo Night, Gruvbox y Rosé Pine, en claro y oscuro">
  </picture>
</p>
</details>

---

## 💡 Flujos de trabajo principales

### Extrae palabras directamente de lo que estás leyendo

Cambia **Generar** a **De un texto** y pega una frase o un párrafo entero. Toca las palabras y expresiones que no conoces y pulsa **Ordenar** para obtener una lista limpia en forma de diccionario con glosas breves en tu idioma. Por ahora, De un texto solo funciona con inglés y español.

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/from-text.png" width="860" alt="De un texto: palabras marcadas en un párrafo pegado y la lista que Ordenar hizo con ellas">
</p>

- **Captura la expresión completa** — Toca *noción* en *"perdí la noción del tiempo"* y AnkiNote extrae *"perder la noción del tiempo"*.
- **Tarjetas con contexto** — Cada tarjeta se genera junto con su frase original, cubriendo únicamente el sentido usado ahí.
- **Revisa frase por frase** — Desmarca, edita, cambia entre palabra y expresión o añade una tarjeta de oración antes de generar.

### Convierte un problema STEM que fallaste en una tarjeta

Haz una foto a un ejercicio de deberes o examen, cambia **Generar** a **STEM** y arrastra o pega la imagen (requiere un modelo principal que acepte imágenes, como el modelo Gemini recomendado):

- **Enunciado autosuficiente y solución paso a paso** — Reescribe el problema con fórmulas MathJax y resalta la pista del enunciado que orienta hacia el método, no solo el álgebra.
- **Haz una pregunta de seguimiento como a un profesor** — Guarda la tarjeta, escribe algo como *"Enséñame cómo podría llegar yo solo a esta solución"* y pulsa **Reescribir** para crear una tarjeta complementaria sobre cómo deducir la estrategia (**Guardar de nuevo** conserva ambas; **Deshacer** recupera la primera).
- **Edita o repara antes de guardar** — Ajusta cualquier campo en línea o corrige fórmulas rotas en un clic con **Corregir con IA**.

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-follow-up.png" width="860" alt="Una tarjeta de solución, la pregunta escrita en el cuadro de reescritura y la nueva tarjeta sobre cómo deducir el método"><br>
  <sub>Una pregunta de seguimiento convierte la tarjeta de solución en una sobre cómo llegar al método</sub>
</p>

<details>
<summary>Ver diagramas STEM generados por IA en distintas materias</summary>

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-diagrams.png" width="860" alt="Seis diagramas STEM: tiro parabólico, altura de un triángulo rectángulo, cuerda de una función convexa, regla 68-95-99.7, árbol binario de búsqueda e interés simple frente a compuesto"><br>
  <sub>Diagramas trazados con los propios valores de cada tarjeta en física, geometría, cálculo, estadística, estructuras de datos y finanzas (las etiquetas siguen el idioma de la tarjeta)</sub>
</p>
</details>

---

## 🚀 Inicio rápido

El único requisito es [uv](https://docs.astral.sh/uv/getting-started/installation/) (gestiona Python automáticamente):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Ejecuta AnkiNote directamente sin instalar (siempre lanza la última versión):

```bash
uvx --from ankinote-ai@latest ankinote-web
```

Abre **<http://127.0.0.1:8000>** en tu navegador. En el primer arranque, el **Asistente de configuración** te guiará paso a paso:

1. **Proveedor de IA** — Pega una única clave API de Gemini (cubre texto, imágenes y voz), o elige OpenAI, Claude, DeepSeek o un endpoint personalizado, y configura imágenes y audio desde su propia fila (fal.ai, Google Cloud TTS…).
2. **Conexión con Anki** — Abre Anki Desktop con el complemento [AnkiConnect](https://ankiweb.net/shared/info/2055492159); el asistente se conecta y crea los tipos de nota. *(En un servidor sin Anki Desktop, elige **Anki integrado** e inicia sesión en AnkiWeb.)*
3. **Idiomas, tema y primera tarjeta** — Elige tus idiomas y paleta de colores, y crea tu primera tarjeta dentro del propio asistente.

Para instalarlo de forma global como comando:

```bash
uv tool install ankinote-ai
ankinote-web
```

> [!TIP]
> **¿Usas Anki con FSRS?** Sigue la breve [Guía de mazos y FSRS en Anki](docs/anki-setup.md) para activar el ocultamiento de tarjetas hermanas y el orden de aparición en todos los submazos a la vez.

---

## 🐳 Autoalojamiento con Docker

Ejecuta AnkiNote 24/7 en un servidor doméstico o NAS para crear tarjetas desde el navegador de tu móvil en cualquier momento, incluso con el ordenador apagado. *(En el equipo donde usas Anki Desktop te basta con el Inicio rápido de arriba.)* Hay imágenes multiarquitectura (`amd64` + `arm64`) en `ghcr.io/ankinote-ai/ankinote` y `ignity21/ankinote-ai`.

```bash
# Anki integrado + sincronización con AnkiWeb (sin app de escritorio)
cd deploy/headless
cp .env.example .env      # opcional: credenciales de AnkiWeb, puerto, etc.
docker compose up -d      # abre http://localhost:8080
```

> [!IMPORTANT]
> AnkiNote no incluye inicio de sesión propio: mantenlo en tu red local, en Tailscale o detrás de un proxy inverso con autenticación. Consulta la [Guía de despliegue con Docker](deploy/README.md) para nombres de host personalizados (`ANKINOTE_ALLOWED_HOSTS`), configuración de proxy inverso y `deploy/standard` (AnkiConnect).

---

## ⌨️ CLI y agentes de IA

La CLI `ankinote` crea tarjetas desde la terminal con la misma configuración que la app web, de modo que cualquier agente de IA capaz de ejecutar comandos (Claude Code, Codex, etc.) puede crear tarjetas por ti.

```bash
# Convierte las palabras subrayadas de la foto de un libro (vía tu agente) en tarjetas
ankinote word batch serendipity ephemeral eloquent

# Generación por lotes desde un archivo (un elemento por línea)
ankinote word batch --file words.txt --rpm 30
```

- Ejecuta `ankinote` sin argumentos para abrir un menú interactivo de configuración.
- Ejecuta `ankinote skill install` una vez (y de nuevo tras actualizar) para enseñar estos comandos a tu agente de IA.
- Consulta la [Guía de uso de la CLI](docs/cli-usage.md) para expresiones, oraciones, STEM y JSONL con contexto. *(Las tarjetas de la CLI se guardan directo en Anki; pega la lista en la app web si quieres previsualizar antes.)*

---

## 🤖 Proveedores compatibles

| Capacidad | Preajustes integrados y compatibilidad |
| --- | --- |
| **Generación de texto** | Gemini, OpenAI, Claude, DeepSeek o cualquier endpoint compatible con OpenAI (vía `litellm`) |
| **Generación de imágenes** | Gemini, OpenAI (`gpt-image`), fal.ai |
| **Texto a voz (TTS)** | Gemini TTS, OpenAI TTS, Google Cloud TTS |

Todas las claves API y ajustes se guardan localmente en `~/.config/ankinote/settings.json`. Para consultar pares de idiomas admitidos, acentos de TTS, requisitos del sistema, configuración de Google Cloud TTS y variables de entorno, consulta [Configuración, proveedores e idiomas](docs/configuration.md).

---

## 📚 Documentación

- [Tipos de tarjeta](docs/card-types.md) (en inglés) — qué escribir para cada tipo, qué trae la tarjeta y cómo usar De un texto y STEM
- [Configuración de mazos y FSRS en Anki](docs/anki-setup.md) — presets recomendados, tarjetas hermanas y límites diarios
- [Configuración, proveedores e idiomas](docs/configuration.md) — idiomas compatibles, detalles de TTS, requisitos y variables de entorno
- [Guía de despliegue con Docker](deploy/README.md) — stacks headless y standard, Tailscale, proxies inversos y migración
- [Guía de uso de la CLI](docs/cli-usage.md) — comandos de terminal, lotes y opciones STEM
- [Referencia de tipos de nota](docs/NoteType.org) — campos y estructura de plantillas
- [Agent Skill](src/ankinote/skills/ankinote-cli/SKILL.md) — para usar AnkiNote con asistentes de programación con IA

---

## 🛠️ Desarrollo

```bash
git clone https://github.com/ankinote-ai/ankinote.git
cd ankinote

uv sync                   # instalar dependencias de Python (Python 3.14+)
make web-dev              # servidor de desarrollo Svelte + Vite
uv run ankinote-web       # backend FastAPI (ANKINOTE_API_DOCS=1 activa /api/docs)

make test                 # suite de pruebas pytest
make format && make check # formato/lint con ruff + comprobación de tipos con ty
```

## 🌐 Comunidad y licencia

- [GitHub Discussions](https://github.com/ankinote-ai/ankinote/discussions) — preguntas, ideas y las tarjetas que has creado
- [LINUX DO](https://linux.do/)
- Publicado bajo la [Licencia MIT](LICENSE)
