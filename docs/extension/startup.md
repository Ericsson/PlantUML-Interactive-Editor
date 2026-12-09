# VS Code Extension: startup

## Startup sequence

1. VS Code calls `activate()` when a Markdown, plain-text or `plantuml` document opens, or
   when a command is first run. It creates the `PlantUML Interactive` output channel,
   registers sidecar disposal, the two commands and the CodeLens provider. Nothing is
   spawned yet, so activating on every Markdown file stays cheap.
2. The command runs `openDiagramPanel()`. `resolveTarget()` takes the uri and line a
   CodeLens link passed, or else the active editor and its caret.
3. `resolvePlantUmlJarPath()` resolves the jar: the setting, else `PLANTUML_JAR`, else the
   shared internal install, and checks the winner is a file. A source that is set but
   unusable stops resolution instead of falling through, so a mistyped setting cannot
   silently render from a different jar. This happens **before** spawning, because
   `check_jar()` in `serve.py` only warns on stderr — an unchecked bad path would first
   appear as a 500 on the user's first render.
4. `ensureBackendPython()` resolves the interpreter, and installs the managed backend if
   nothing is configured and no venv exists yet — the `BackendMissingError` case, shown as a
   progress notification while pip runs. Once per machine per backend version; see
   [The managed backend](backend-install.md#the-managed-backend).
5. `ensureSidecar()` starts the child if one is not already running. One sidecar is shared
   by every panel in the window; concurrent callers await the same start rather than racing
   to spawn two servers.
6. `startSidecar()` resolves the interpreter again — the setting, else
   `PLANTUML_GUI_PYTHON`, else the managed venv, checked to be a file — generates a
   per-launch token, and spawns `python -m plantuml_gui.serve`.
7. The sidecar applies the jar override, warns if the jar is unusable, installs its routes,
   binds an ephemeral port, and prints `PLANTUML_GUI_PORT=<port>` to stdout.
8. Node reads that line off stdout, then polls `GET /health` until it answers.
9. `createDiagramPanel()` opens the panel beside the editor (`vscode.window.createWebviewPanel`), with `enableScripts`,
   `node_modules` as the single `localResourceRoots` entry, and `retainContextWhenHidden`
   — without the last one, VS Code tears the page down whenever the panel is hidden, and
   restoring it costs a full render plus a rewalk of every handler the frontend attached.
10. `fetchWebviewPage()` GETs `/webview` from the sidecar and assigns the result to
    `panel.webview.html`.
11. The page loads its scripts in a fixed order and posts `ready`.
12. The host posts `documentChanged` with the file's text; the webview renders.

Any failure between steps 3 and 10 becomes a notification, and the panel is disposed rather
than left blank. The failures whose answer really is a setting — an unusable jar and an
unusable interpreter — carry an **Open Settings** button that opens the Settings UI filtered
to `plantumlInteractive`. A backend that failed to boot does not:
`describeStartFailure()` has already said what to install. A failed *install* carries
**Show Output** instead, because the account of what went wrong is pip's.

## Version compatibility

Once a fresh sidecar has answered `/health` (between steps 8 and 9 above),
`warnOnBackendVersionMismatch()` in `extension.js` compares `Sidecar.backendVersion` against
`EXPECTED_BACKEND_VERSION` in `src/sidecar.js` — exactly this extension's own `X.Y.Z`, the
same version the `scripts/check_app_versions.py` pre-commit hook requires at build time. It is
non-blocking (the panel still opens), and runs once per sidecar start rather than once per
panel, since every panel in the window shares one sidecar.

A managed backend cannot drift: the only wheel available is the one inside the `.vsix` asking
for it, and the pre-commit hook pairs their versions. So a mismatch means the backend came
from somewhere else: a `pythonPath` pointed at an environment holding an older wheel. The
message says so, and offers the two ways out — update that environment, or clear the setting
and let the extension install its own.
