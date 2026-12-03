# Technology Stack

## Backend

- **Python**: 3.10+ required
- **Flask**: 3.x web framework with Jinja2 templates
- **python-dotenv**: Environment variable management
- **loguru**: Logging
- **pyquery**: HTML/XML parsing for SVG manipulation

## Frontend

- **Vanilla JavaScript**: No framework dependencies
- **Ace Editor**: Code editor with PlantUML syntax highlighting (custom mode in `mode-plantuml.js`)
- **CSS**: Plain CSS, no preprocessors

## External Dependencies

- **PlantUML JAR**: Required for diagram rendering. Path configured via `PLANTUML_JAR` environment variable in `.env` file

## Build & Packaging

- **Hatchling**: Build backend
- **uv**: Package manager and virtual environment tool

## Development Tools

- **ruff**: Linting and formatting (rules: E, F, I, N; E501 ignored)
- **mypy**: Static type checking
- **pre-commit**: Git hooks for code quality
- **js-beautify**: JavaScript formatting (for script.js)

## Testing

- **pytest**: Python unit tests with pytest-cov for coverage
- **pytest-playwright**: End-to-end browser tests for JavaScript logic and UI interactions

## Commands

```bash
# Install dependencies
uv sync

# Run server
uv run python -m plantuml_gui

# Run Python tests
uv run pytest

# Run tests with coverage
uv run python -m pytest --cov --cov-report=html

# Setup pre-commit hooks
uv run pre-commit install -t pre-commit -t pre-push

# Release: bump the version and date the changelog (only when releasing);
# merging the bump to main triggers .github/workflows/release.yml
uv run python scripts/bump_version.py patch|minor|major
```

## VS Code Extension (`plantuml-extension/`)

- **Node.js**, VS Code 1.113 or newer
- **Browser libraries** vendored from npm: bootstrap, jquery, panzoom, diff (versions must match `index.html`; checked by pre-commit)
- **ESLint**: Linting
- **Mocha** via `@vscode/test-cli` / `@vscode/test-electron`: Tests run inside VS Code
- **vsce**: Packaging the `.vsix`

```bash
# In plantuml-extension/
npm install
npm run lint
npm test        # runs lint first
npm run package
```

## Constraints

- All Python code must pass ruff and mypy checks
- MIT license headers required in source files
- PlantUML JAR must be available locally (not bundled)
