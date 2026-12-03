# VS Code Extension: development

## Development

Backend or frontend changes:

1. Edit `src/plantuml_gui/` — templates, `static/`, `static/vscode/`, routes.
2. Reopen the diagram panel. The page is fetched fresh on every open, so there is no build
   or sync step.

Cache busting is handled by `generate_static_js_hash()` in `shared/routes.py`, which hashes
every `.js` under `static/` (including subdirectories, for the shims) and appends
`?v=<hash>` to every script tag. It is cached for the life of the process.

Extension changes:

1. `npm install` in `plantuml-extension/`.
2. Press F5 to launch the Extension Development Host.
3. `npm test` runs the Mocha suite via `@vscode/test-cli`.

The Extension Development Host launches **without a workspace folder**, so workspace-scoped
settings are not read there at all. `.vscode/launch.json` sets `PLANTUML_GUI_PYTHON` in its
`env` block instead, which `resolvePythonPath()` accepts as a second source. That also means
F5 never exercises the managed backend: the environment variable outranks it. To work on the
install itself, run `scripts/build_release.sh` with no destination — which builds
`backend/` and stops before publishing — then unset the variable in `launch.json`.

`npm test` launches a real editor and needs a display; under a headless shell, `xvfb-run`.
Two of the suites can also be run directly, which is quicker and needs no display:
`test/backendInstall.test.js` requires nothing from `vscode`, and `test/sidecar.test.js`
touches three members of it (`workspace.getConfiguration`, its `get` and `update`, and
`ConfigurationTarget.Global`), so a few lines of stub injected with `mocha --require` covers
it.

## Troubleshooting

| Symptom | Where to look |
| --- | --- |
| Notification on opening the panel | The message names the setting to change. |
| "The PlantUML backend needs Python 3.10 or newer to install itself" | No candidate interpreter qualified; the message lists each and why. Install one, or set `pythonPath`. |
| "cannot create a virtual environment with pip in it" | `ensurepip` is missing — the `python3-venv` package on Debian and Ubuntu. |
| "Could not install the PlantUML backend" | pip failed; usually no route to the index. Its output is in the `PlantUML Interactive` output channel. |
| A backend that used to start now fails | Run **PlantUML: Reinstall Backend**. See [Recovery](backend-install.md#recovery). |
| "PlantUML backend X does not match this extension" | Non-blocking warning; the backend came from somewhere other than the bundled wheel. See [Version compatibility](startup.md#version-compatibility). |
| Diagram never renders, menus work | Jar problem. Check the `PlantUML Interactive` output channel for `check_jar`'s warning. |
| Nothing is interactive but the diagram renders | Likely a missing DOM id throwing during setup. Open the webview devtools: *Developer: Open Webview Developer Tools*. |
| Python traceback | The `PlantUML Interactive` output channel, which receives the sidecar's stderr. |
| Frontend change not visible | Reopen the panel; the page is only fetched on open. |
| Windows: a candidate reported as "not a Python" | What the Store alias looks like; the message lists every candidate tried. Install Python from python.org for the `py` launcher. |
| Global storage growing | One `venv-<version>` per backend version installed, ~50 MB each. See [Where it goes, and updates](backend-install.md#where-it-goes-and-updates). |
