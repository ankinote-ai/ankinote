# Repository Guidelines

## Project Context

- Source lives in `src/ankinote/`; tests live in `tests/`.
- For collection backend or AnkiWeb sync changes, consult the confirmed design in [Direct Collection Backend and AnkiWeb Sync](docs/plans/direct-collection-backend.md).
- For open work, what comes next, or whether something is in scope, read the [Roadmap](docs/roadmap.md); record changes in product direction there.
- Changes to `settings.json`, note type fields or templates, `--json` output or jsonl input, the `anki` pin, or package, entry point, image or volume names must follow the [Compatibility rules](docs/plans/upgrade-compatibility.md#compatibility-rules); older installs keep running next to newer ones.
- Whenever you change the CLI (commands, options, output, errors, defaults), check whether the `ankinote-cli` agent skill in `src/ankinote/skills/ankinote-cli/` needs the same change; it ships in the wheel to users' agents.
- Use `README.md` for configuration and document new integration settings there. Keep credentials and `.env` files out of commits.

## Development

Pin interpreters and tool versions (Python, Node, the frontend package manager) with `mise` wherever mise can manage them. Use `uv` for Python dependencies and execution; the frontend uses its own package manager.

Treat `pyproject.toml` as the source of truth for Python compatibility and tool settings; `Makefile` defines task shortcuts.

- Tests: `uv run pytest [path]`.
- Formatting: `uv run ruff format [path]`.
- Lint: `uv run ruff check [path]`.
- Types: `uv run ty check`.
- Frontend (`frontend/`, Svelte + Vite): `make web-dev` to develop, `make web-check` to type-check, `make web-test` for Vitest unit tests (plain TypeScript logic, e.g. `src/lib/picks.ts`), `make web-build` before `uv build` (the wheel ships the build). Visual decisions follow [Design Language](docs/design/design-language.md); palette values live only in `src/ankinote/themes/palettes.json`.
- Real-model checks on Gemini use `gemini/gemini-3.8-flash` (never `gemini-3.5-flash-lite`).

For implementation tasks, continue through relevant verification and fix failures caused by the change. Choose checks proportional to the affected behavior; documentation-only edits do not need the Python suite. Rerun affected checks after fixes, and broaden coverage when shared behavior or unresolved failures warrant it. Routine local edits and checks within the requested scope need no separate confirmation.

Before fixing a bug, first write a test that reproduces it; the fix isn't done until that test goes green.

PRs should explain the resulting behavior and verification, with screenshots or sample output when useful for UI, card, or CLI changes.

## Maintaining These Instructions

- Record durable, project-specific guidance that changes how work should be done. Keep task progress and one-off discoveries in plans or issues.
- Prefer updating or removing an existing rule to appending another. Remove stale, duplicate, conflicting, or generic advice; link to authoritative configuration instead of copying it.
- Keep guidance short and state when it applies. Move detailed workflows into linked docs or skills with narrow trigger descriptions, read as needed.
- Describe outcomes and concrete decision boundaries, leaving routine implementation choices to the agent. Add approval requirements only for actions that actually need user authorization; preserve authorization already given for the task.
