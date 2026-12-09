# Project Structure

## Directory Layout

```
├── src/plantuml_gui/           # The web app: Flask backend + JS frontend
│   ├── __main__.py             # Entry point (python -m plantuml_gui, port 5000)
│   ├── serve.py                # Sidecar entry point for the VS Code extension (ephemeral port, token, /health, /webview)
│   ├── app.py                  # Flask app factory; only registers the three blueprints
│   ├── __init__.py             # Empty, and load-bearing: makes plantuml_gui a regular package, not a namespace one
│   ├── shared/                 # Used by both diagram types: routes.py (render, encode/decode, title), render.py (PlantUML JAR), title.py
│   ├── activity/               # Activity diagrams: routes.py, classes.py, one module per element type
│   ├── sequence/               # Sequence diagrams: routes.py, classes.py, one module per element type, pages.py (newpage)
│   ├── templates/              # index.html (browser), webview.html (VS Code), partials/ (menus, toolbar, help, script list)
│   └── static/                 # Frontend JS and CSS
│       ├── script.js           # Core: editor, rendering, URL hash, undo/redo, pages
│       ├── activity.js         # Activity interactions
│       ├── sequence-*.js       # Sequence interactions (sequence-operations.js orchestrates)
│       ├── title.js, hover-highlight.js, diagram-toolbar.js   # Shared by both diagram types
│       ├── vscode/             # Shims loaded only in the VS Code webview (fetch, editor, init)
│       └── css/                # Modular CSS imported by styles.css
├── tests/
│   ├── activity/, sequence/, shared/   # pytest route & logic tests, mirroring src/
│   ├── scripts/                # Tests for scripts/
│   └── e2e/                    # Playwright end-to-end tests (JS logic and UI)
├── plantuml-extension/         # VS Code extension (see docs/extension/)
│   ├── extension.js            # Activation, commands, panel, document sync, PNG save
│   ├── src/                    # Host-side modules: sidecar, backendInstall, plantumlJar, settings, webviewPage, markdownBlocks, sourceRegion, documentKind, diagramLenses, diagramLensProvider (CodeLens links)
│   └── test/                   # Mocha tests run in VS Code (npm test)
├── docs/                       # Developer docs: webapp/, extension/ (indexed by the webapp-docs and extension-docs skills)
├── scripts/                    # Repo tooling: version bump, version checks (pre-commit), build_release.sh
├── .github/workflows/          # python-app.yml (pytest), pre-commit.yml, scorecard.yml, release.yml (tags and releases on a version bump to main)
└── .kiro/
    ├── steering/               # Kiro steering files
    └── skills/                 # Kiro skills (<name>/SKILL.md, optional scripts/)
```

## How the web app and the extension relate

The extension (`plantuml-extension/`) runs the web app (`src/plantuml_gui/`) as a sidecar via `serve.py` and loads its frontend into a VS Code webview. Changes to the web app can affect the extension; see "Cross-runtime contracts" in `docs/extension/interfaces.md`.

## Naming Conventions

- **Python files**: lowercase with underscores (snake_case)
- **Python functions**: snake_case
- **Python classes**: PascalCase
- **JavaScript files**: lowercase, hyphen-separated for multi-word
- **JavaScript functions**: camelCase

## Architectural Patterns

- **Flask Blueprints**: Routes split across `shared/routes.py` (shared_bp), `activity/routes.py` (activity_bp), and `sequence/routes.py` (sequence_bp). `app.py` only registers blueprints.
- **SVG manipulation**: Backend parses PlantUML-generated SVG to extract clickable regions
- **Stateless server**: Diagram state encoded in URL (in VS Code: in the document), no server-side storage
- **Bidirectional sync**: Frontend maintains mapping between SVG elements and PlantUML line numbers

## Adding New Features

1. Create a new module in `activity/`, `sequence/` or `shared/` for the element type
2. Add SVG parsing logic to extract element bounds
3. Add route handlers in that package's `routes.py`
4. Add frontend interaction handlers in `activity.js` or the matching `sequence-*.js`
5. Write tests in the appropriate `tests/<package>/` directory and `tests/e2e/`
