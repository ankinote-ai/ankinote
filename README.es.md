# AnkiNote

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/mark-dark.svg">
    <img src="docs/brand/mark-light.svg" width="96" alt="AnkiNote logo">
  </picture>
</p>

<p align="center">
  <strong>Convierte cualquier palabra, frase o problema STEM en una tarjeta Anki lista para repasar en segundos.</strong>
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
  <img src="docs/img/demo-hero.gif" width="860" alt="Demo de AnkiNote: escribe una palabra, genera la tarjeta y dale la vuelta">
</p>

**Que cada tarjeta valga tu tiempo.** Crear una lleva segundos, y cada tarjeta compensa los repasos que te costará. **AnkiNote** es un estudio de tarjetas Anki impulsado por IA que transforma una palabra, expresión, oración o problema STEM en una tarjeta completa y estilizada — con definiciones, ejemplos, reglas mnemotécnicas, ilustraciones y audio natural — y la guarda directamente en tu Anki.

Sin formato manual. Sin copiar y pegar entre ChatGPT y Anki. Usa tu propia clave API, ejecútalo donde quieras y repasa desde tu móvil, tablet u ordenador.

---

## ✨ ¿Por qué AnkiNote?

- **Funciona con el Anki que ya tienes** — Guarda tarjetas directamente en Anki de escritorio mediante AnkiConnect sin duplicar tu colección, o usa el Anki integrado con sincronización AnkiWeb en un servidor doméstico/NAS para crear tarjetas desde el móvil.
- **Configuración con una sola clave** — Pega una clave de Gemini en el asistente de 5 pasos para configurar texto, imágenes y voz, o combina los proveedores que prefieras.
- **4 modos de tarjeta: Palabra, Frase, Oración y STEM**
  - **Aprendizaje de idiomas**: Definiciones, ejemplos reales, trucos de memoria, ilustraciones IA y audio TTS para aprender **inglés**, explicado en chino (simplificado o tradicional), japonés o español, o en inglés sencillo (beta, tarjetas de palabras y expresiones). Los demás idiomas vuelven uno a uno cuando sus tarjetas se hayan revisado.
  - **STEM y resolución de problemas**: Escribe un enunciado o **arrastra la foto de un problema** para generar una tarjeta paso a paso con fórmulas MathJax y diagramas opcionales.
- **Revisado con tarjetas reales, no solo con prompts** — Cada tipo de tarjeta se prueba con resultados reales de Gemini, OpenAI, DeepSeek y Claude, incluido el modelo más barato de cada uno, y un par de idiomas solo se ofrece cuando sus tarjetas pasan la revisión. La caché de prompts abarata la entrada en OpenAI, DeepSeek y Claude.
- **Escrito para tu lengua materna** — Las confusiones y notas apuntan a los errores que de verdad cometen los hablantes de tu idioma: al aprender *actually*, la tarjeta te avisa de que no significa «actualmente».
- **Una sola cosa por tarjeta** — Tarjetas breves y precisas que no revelan la respuesta, para que cada una valga los repasos que cuesta. Una forma irregular como *went* tiene su propia tarjeta (go – went – gone).
- **Vista previa en vivo, edición directa y reescritura con IA** — Voltea anverso/reverso y alterna claro/oscuro antes de guardar; edita campos al vuelo, pide a la IA que reescriba una tarjeta STEM o responda una pregunta de seguimiento o corrige LaTeX roto en un clic (con deshacer).
- **Varios temas y modo oscuro en las tarjetas** — Elige **Rosé Pine**, **Kanagawa**, **Tokyo Night** o **Gruvbox**, cada uno en claro y oscuro. Las tarjetas pasan a oscuro automáticamente según tu sistema (con el modo nocturno de Anki) en escritorio, AnkiDroid y AnkiMobile, y se adaptan a cualquier pantalla; la app web también puede seguir al sistema.
- **Listo para CLI y agentes de IA** — Usa la CLI `ankinote` desde la terminal o deja que Claude Code, Codex u otros agentes conviertan tus lecturas en tarjetas.

---

## 📸 Galería de tarjetas e interfaz

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="docs/img/showcase-word.png" alt="Tarjeta de idioma: definición, ilustración y ejemplos"><br><sub>Tarjeta de idioma: definición, ilustración y ejemplos</sub></td>
    <td width="50%" valign="top" align="center"><img src="docs/img/showcase-stem.png" alt="Tarjeta STEM: fórmulas y solución paso a paso"><br><sub>Tarjeta STEM: fórmulas y solución paso a paso</sub></td>
  </tr>
</table>

<table>
  <tr>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-word-night.png" width="260" alt="Tarjeta de palabra en AnkiMobile"><br><sub>Tarjeta de palabra en AnkiMobile</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/phone-text.png" width="260" alt="De un texto en el móvil"><br><sub>De un texto en el móvil</sub></td>
    <td width="33%" valign="top" align="center"><img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/device-stem.png" width="260" alt="Tarjeta STEM en AnkiMobile"><br><sub>Tarjeta STEM en AnkiMobile</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/img/stem-diagrams.png" width="860" alt="Seis diagramas STEM: un tiro horizontal, la altura de un triángulo rectángulo, la cuerda de una función convexa, la regla 68-95-99,7, un árbol binario de búsqueda e interés simple frente a compuesto en chino"><br>
  <sub>Diagramas STEM dibujados con los valores de cada tarjeta por <code>gemini-3.1-flash-lite-image</code>, el modelo de imagen económico que configura una clave de Gemini: física, geometría, cálculo, estadística, estructuras de datos y finanzas (las etiquetas siguen el idioma de la tarjeta)</sub>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/img/themes-dark.png">
    <img src="docs/img/themes-light.png" width="860" alt="Cuatro paletas de tarjetas: Kanagawa, Tokyo Night, Gruvbox y Rosé Pine, en claro y oscuro">
  </picture>
</p>

---

## 🚀 Inicio rápido (1 minuto)

El único requisito es [uv](https://docs.astral.sh/uv/getting-started/installation/) (gestiona Python automáticamente):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Ejecuta AnkiNote directamente sin instalarlo (arranca siempre la última versión):

```bash
uvx --from ankinote-ai@latest ankinote-web
```

Abre **<http://127.0.0.1:8000>** en tu navegador. En el primer arranque, el **asistente de configuración** te guiará paso a paso:

1. **Proveedor de IA** — Pega tu clave de Gemini (cubre texto, imagen y voz) o abre **Avanzado** para OpenAI, Claude, DeepSeek, fal.ai o endpoints personalizados.
2. **Conexión con Anki** — Abre Anki de escritorio con el complemento [AnkiConnect](https://ankiweb.net/shared/info/2055492159) instalado; el asistente lo detecta y crea los tipos de nota. *(En un servidor sin Anki de escritorio, elige **Anki integrado** e inicia sesión en AnkiWeb.)*
3. **Idiomas** — Selecciona tu idioma nativo y el idioma objetivo.
4. **Apariencia** — Elige la paleta de colores y el modo claro u oscuro; tus tarjetas de Anki usan la misma paleta.
5. **Primera tarjeta** — Genera y guarda tu primera tarjeta sin salir del asistente.

<table>
  <tr>
    <td width="50%" valign="top" align="center"><img src="docs/img/wizard-api.png" alt="Asistente de configuración, paso 1: conectar un modelo de IA"><br><sub>Asistente de configuración, paso 1: conectar un modelo de IA</sub></td>
    <td width="50%" valign="top" align="center"><img src="docs/img/wizard-anki-account.png" alt="Asistente de configuración, paso 2: conectar Anki"><br><sub>Asistente de configuración, paso 2: conectar Anki</sub></td>
  </tr>
</table>

Para instalarlo de forma permanente:

```bash
uv tool install ankinote-ai
ankinote-web
```

> [!NOTE]
> - **Requisitos:** En Linux, `ankinote-ai` requiere `glibc >= 2.35` (Ubuntu 22.04+, Debian 12+ o similar). También compatible con macOS 12+ y Windows.
> - **Actualizaciones:** Sea cual sea la instalación, AnkiNote consulta PyPI al arrancar y una vez al día, mostrando el comando de actualización en **Ajustes → Acerca de**. Define `ANKINOTE_UPDATE_CHECK=0` para desactivarlo.

---

## 🐳 Autoalojamiento con Docker

Ejecuta AnkiNote 24/7 en un servidor doméstico o NAS para crear tarjetas desde el móvil en cualquier momento, incluso con el ordenador apagado. En el ordenador donde usas Anki no necesitas Docker: basta con el Inicio rápido de arriba. Imágenes multi-arquitectura (`amd64` + `arm64`) disponibles en `ghcr.io/ankinote-ai/ankinote` e `ignity21/ankinote-ai`.

```bash
# Anki integrado + sincronización AnkiWeb, sin app de escritorio
cd deploy/headless
cp .env.example .env      # opcional: ANKIWEB_USERNAME / ANKIWEB_PASSWORD, puerto, etc.
docker compose up -d      # abre http://localhost:8080
```

Para que el contenedor use un Anki de escritorio con AnkiConnect, usa `deploy/standard`. Consulta [`deploy/README.md`](deploy/README.md) para ver todas las opciones de despliegue, consejos de proxy inverso y guías de migración.

> [!IMPORTANT]
> - **Sin inicio de sesión integrado:** Mantén AnkiNote en tu red doméstica o en una red privada como Tailscale; no lo expongas a internet salvo detrás de un proxy inverso con autenticación.
> - **Nombres de host personalizados (`ANKINOTE_ALLOWED_HOSTS`):** Por defecto solo responde a `localhost` y direcciones IP. Si accedes mediante un nombre de host (proxy inverso o Tailscale), añádelo separado por comas en `ANKINOTE_ALLOWED_HOSTS` — incluso si el proxy reenvía a una IP — o guardar, sincronizar y listar modelos fallará con `403`.

---

## ⌨️ Desde la terminal o un agente de IA

El comando `ankinote` crea tarjetas sin abrir el navegador y usa los mismos ajustes que la app web. Por eso cualquier agente de IA que pueda ejecutar comandos (Claude Code, Codex, …) puede usarlo por ti.

**Desde una foto de lo que estás leyendo.** Fotografía una página donde subrayaste palabras nuevas y dile a tu agente: *«Haz tarjetas de Anki con las palabras subrayadas.»* Lee la imagen, extrae las palabras y ejecuta:

```bash
ankinote word batch serendipity ephemeral eloquent
```

**Desde una lista que ya tienes.** Una palabra por línea:

```bash
ankinote word batch --file words.txt --rpm 30
```

Las tarjetas de la CLI van directamente a Anki, sin vista previa. Para revisar cada una antes de guardarla, pega la misma lista en la página Generar de la app web.

Ejecuta `ankinote` solo para abrir un menú en la terminal. La [Guía de uso de la CLI](docs/cli-usage.md) cubre frases, oraciones, STEM y todas las opciones. Para enseñarle estos comandos a tu agente, ejecuta una vez `ankinote skill install` (y de nuevo tras actualizar).

---

## 💡 Flujos de trabajo prácticos

Más allá de buscar palabras sueltas, estos flujos de trabajo agilizan mucho el estudio diario:

### Saca las palabras de lo que estás leyendo

Cambia **Generar** a **De un texto** y pega una frase o un párrafo entero. Se convierte en un lector: toca las palabras y expresiones que no conoces y **Ordenar** convierte tus marcas en una lista, cada una en forma de diccionario con una glosa breve en tu idioma.

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/from-text.png" width="860" alt="De un texto: palabras marcadas en un párrafo pegado y la lista que Ordenar hizo con ellas">
</p>

- **La expresión que encontraste, no solo la palabra** — Toca "track" en *I lost track of time* y la lista da "lose track of".
- **Revisa por frase** — Desmarca, edita o cambia un elemento entre palabra y expresión, y añade una tarjeta de oración para cualquier frase.
- **Tarjetas con contexto** — Cada tarjeta se crea con su frase, así que solo cubre el sentido usado allí.

### Convierte un problema STEM que fallaste en una tarjeta

Haz una foto a un problema de deberes o examen, cambia **Generar** a **STEM** y pega o arrastra la imagen (elige **Problema** o déjalo en **Auto**):

- **Tu problema exacto, autosuficiente** — Redacta el enunciado en el anverso para entenderse sin la imagen, con la respuesta final y la solución paso a paso en el reverso.
- **Cómo llegar al método** — Señala la pista del enunciado que orienta hacia la estrategia de resolución, no solo el álgebra.
- **Revisa antes de guardar** — La vista previa muestra MathJax; ajusta pasos con **Editar campos** o repara fórmulas con **Corregir con IA**. *(Requiere un modelo principal que acepte imágenes, como el modelo Gemini recomendado.)*
- **Pregunta lo que le preguntarías a un profesor** — Guarda la tarjeta, escribe en el cuadro de reescritura algo como *"Enséñame cómo podría llegar yo solo a esta solución"* y pulsa **Reescribir**: obtienes una tarjeta nueva sobre cómo encontrar el método. **Guardar de nuevo** conserva ambas; **Deshacer** recupera la primera.

<p align="center">
  <img src="https://raw.githubusercontent.com/ankinote-ai/ankinote/main/docs/img/stem-follow-up.png" width="860" alt="Una tarjeta de solución, la pregunta escrita en el cuadro de reescritura y la nueva tarjeta sobre cómo deducir el método"><br>
  <sub>Una pregunta de seguimiento convierte la tarjeta de solución en una sobre cómo llegar a ella</sub>
</p>

### Configura tus mazos para FSRS una sola vez

AnkiNote guarda las tarjetas bajo un mazo principal, `AnkiNote` por defecto (las instalaciones anteriores conservan `AINote`; cámbialo en **Ajustes → Anki**):

```text
AnkiNote
├── AnkiNote::Words
├── AnkiNote::Phrases
├── AnkiNote::Sentences
└── AnkiNote::STEM
```

Los submazos no heredan el preset de su mazo padre, así que en Anki:

1. Abre **Opciones** en `AnkiNote`, crea un preset y activa FSRS.
2. Activa **Enterrar tarjetas hermanas nuevas (de la nota) hasta el día siguiente** y **Enterrar tarjetas hermanas (de la nota)**. Una palabra genera tres tarjetas (reconocimiento, recuerdo, ortografía); enterrarlas evita que una te dé la respuesta de la siguiente el mismo día.
3. Pon **Nuevo orden de recolección de tarjetas** en **Posición ascendente**, para que las tarjetas nuevas salgan en el orden en que las creaste. El valor por defecto, **Mazo**, las toma submazo por submazo y `Words` queda al final.
4. Elige **Guardar para todos los submazos** en el menú junto a **Guardar**.

Deja el resto por defecto: **Retención deseada** 0.90, **Pasos en la etapa de aprendizaje** de menos de un día y 20 tarjetas nuevas al día. Una palabra genera tres tarjetas, así que 20 tarjetas son unas siete palabras nuevas.

Estudia desde `AnkiNote`: sus límites diarios marcan el total de los cuatro submazos.

---

## 🤖 Proveedores compatibles

| Capacidad | Preajustes y compatibilidad |
| --- | --- |
| **Generación de texto** | Gemini, OpenAI, Claude, DeepSeek o cualquier endpoint compatible con OpenAI (vía `litellm`) |
| **Generación de imágenes** | Gemini, OpenAI (`gpt-image`), fal.ai |
| **Texto a voz (TTS)** | Gemini TTS, OpenAI TTS, Google Cloud TTS |

Las tarjetas de inglés siguen el inglés estadounidense; el audio de Google Cloud TTS y OpenAI también, mientras que la voz de Gemini elige su propio acento.

Todas las claves y ajustes se quedan en tu equipo, en `~/.config/ankinote/settings.json`.

> [!NOTE]
> Google Cloud TTS requiere su propia clave de Google Cloud (restringida a la API Cloud Text-to-Speech) y tener la facturación activada en el proyecto incluso dentro de la cuota mensual gratuita; una clave de AI Studio solo sirve para la API de Gemini. El asistente detalla los pasos en *Configurar cada contenido por separado*.

---

## 🛠️ Desarrollo

```bash
git clone https://github.com/ankinote-ai/ankinote.git
cd ankinote

uv sync                   # instalar dependencias Python (Python 3.14+)
make web-dev              # servidor de desarrollo Svelte + Vite
uv run ankinote-web       # servidor backend FastAPI

make test                 # ejecutar tests con pytest
make format               # formatear con ruff
make check                # lint y comprobación de tipos (ruff + ty)
```

---

## 📚 Documentación

- [Guía de uso de la CLI](docs/cli-usage.md)
- [Guía de despliegue con Docker](deploy/README.md)
- [Referencia de tipos de nota](docs/NoteType.org)
- [Agent Skill](src/ankinote/skills/ankinote-cli/SKILL.md) — para usar AnkiNote con asistentes de programación IA

## 🌐 Comunidad

- [GitHub Discussions](https://github.com/ankinote-ai/ankinote/discussions) — preguntas, ideas y las tarjetas que has hecho

## 📄 Licencia

Licencia MIT — consulta el archivo [LICENSE](LICENSE) para más detalles.
