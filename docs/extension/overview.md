# VS Code Extension

The `plantuml-extension/` directory holds a VS Code extension that puts the interactive
diagram next to a `.puml` file open in the editor. Clicking the diagram rewrites the
document; typing in the document re-renders the diagram.

The extension does **not** reimplement the editor. It runs the existing Flask app as a
child process (a *sidecar*), loads that app's own frontend into a VS Code webview, and
swaps out the two things that cannot work unchanged there: the Ace editor (replaced by the
VS Code document) and the relative `fetch()` URLs (repointed at the sidecar). Everything
else — the puml-rewriting routes, the context menus, the render pipeline — is the web
app, running as-is.

## The four runtimes

| Runtime | What it is | Code |
| --- | --- | --- |
| Extension host (Node.js) | The process VS Code loads the extension into. Owns the document, spawns the sidecar. | `plantuml-extension/` |
| Webview (browser) | A sandboxed Chromium frame in a VS Code panel. No Node, no filesystem, strict CSP. | `templates/webview.html` + `static/` |
| Sidecar (Python) | The Flask app as a child process, on a random loopback port. | `src/plantuml_gui/serve.py` |
| PlantUML (Java) | `java -jar plantuml.jar`, spawned per render by the sidecar. | — |

```
┌─ VS CODE ────────────────────────────────────────────────────────────────────────────────────┐
│                                                                                              │
│ ┌─ diagram.puml ─────────────────────┐                                                       │
│ │ the open TextDocument. VS Code     │                                                       │
│ │ owns undo, dirty state and saving  │                                                       │
│ └────────────────┬───────────────────┘                                                       │
│                  │ getText · applyEdit(WorkspaceEdit) — the only write path                  │
│                  ▼                                                                           │
│ EXTENSION HOST · Node.js                    WEBVIEW PANEL · sandboxed Chromium frame         │
│ plantuml-extension/                         no Node · no filesystem · strict CSP             │
│ ┌────────────────────────────────────┐      ┌─────────────────────────────────────────────┐  │
│ │ extension.js    panel · listeners  │      │ served by the sidecar — ③ then ④:           │  │
│ │                 message handlers   │      │   page    webview.html                      │  │
│ │ sidecar.js      spawn · handshake  │  ①   │   shims   fetchShim · editorShim ·          │  │
│ │                 token · /health    │◄────►│           webviewInit                       │  │
│ │ plantumlJar.js  validate the jar   │      │   app     script.js · title.js ·            │  │
│ │ webviewPage.js  fetch the page     │      │           hover-highlight · activity.js ·   │  │
│ │                                    │      │           sequence-*.js · diagram-toolbar   │  │
│ │ ★ the ONLY writer of the document  │      │   css     styles.css · webview.css          │  │
│ │                                    │      │                                             │  │
│ │ owns: TextDocument · WorkspaceEdit │      │ shipped in the extension (node_modules):    │  │
│ │       decorations · output channel │      │   vendor  jQuery · Bootstrap · panzoom ·    │  │
│ │                                    │      │           diff   — no Ace, no Popper        │  │
│ └────────────────────────────────────┘      └─────────────────────────────────────────────┘  │
│         │              │                                        │                            │
│      ②  │ spawn +   ③  │ GET /webview once per panel,           │ the app's own HTTP,        │
│         │ stdio        │ POST /renderPNG on save                │ every interaction          │
└─────────┼──────────────┼────────────────────────────────────────┼────────────────────────────┘
          ▼              ▼                                        ▼
┌─ SIDECAR · Python · Flask ───────────────────────────────────────────────────────────────────┐
│ src/plantuml_gui/ , spawned as `python -m plantuml_gui.serve`                                │
│ http://127.0.0.1:<port>   port picked by the OS at bind, token minted by Node at spawn       │
│ X-PlantUML-Token required on every request but GET /static/*                                 │
│                                                                                              │
│ serve.py         ephemeral port · /health · /webview · token auth · CORS · jar override      │
│ templates/       webview.html · app_scripts · diagram_toolbar · activity/sequence_menus      │
│ static/          every script and stylesheet the page loads, incl. vscode/ shims             │
│ POST routes      most rewrite the source /editText · /addNote · /deleteActivity …            │
│                  the rest query/render   /getText · /getActivityPositions · /render …        │
│ 4 GET routes     / · /changelog  (web app)   ·   /health · /webview  (sidecar only)          │
│                                                                                              │
│ stateless about files: every route takes the whole source in and hands it back out           │
└──────────────────────────────────────────────────────────────────────┼───────────────────────┘
                                                                       │ ⑤ one process per render
                                                                       ▼
                                        ┌─ PLANTUML · Java ─────────────────────────────────┐
                                        │ java -jar plantuml.jar -pipe -tsvg  →  SVG        │
                                        │ jar path resolved by Node, injected at spawn      │
                                        └───────────────────────────────────────────────────┘
```

The five edges, each specified in full under [Interfaces](interfaces.md#interfaces):

| | Between | Channel | When |
| --- | --- | --- | --- |
| ① | host ↔ webview | `postMessage` | continuous |
| ② | host → sidecar | `spawn` + stdio | once per window |
| ③ | host → sidecar | HTTP: `GET /webview`, `POST /renderPNG` | once per panel; once per PNG saved |
| ④ | webview → sidecar | the frontend's own HTTP | every interaction |
| ⑤ | sidecar → java | `subprocess` | once per render |

Two independent channels, and the split is the whole design. The webview talks **HTTP to
Python** for everything about the diagram, and **`postMessage` to Node** for everything about
the document. Node never proxies ④ — its own HTTP is ③: the page fetch, made once before the
page exists, and the PNG render, which is Node's only because a webview cannot receive a file.
Python never learns that a file is involved: every route takes the full source in the request
body and returns the full source back.

Note where the frontend lives. Only the browser libraries come from the extension; the page,
the shims, the CSS and the app's own scripts are all served by the sidecar out of
`src/plantuml_gui/`. That is why there is no HTML, no frontend copy and no build step in
`plantuml-extension/`.

## Component map

Node side, `plantuml-extension/`:

| File | Responsibility |
| --- | --- |
| `package.json` | Manifest: the `plantuml-interactive-editor.openDiagram` and `.reinstallBackend` commands, the two settings, the `onLanguage` activation events the CodeLens links need, and the browser libraries as runtime dependencies. |
| `extension.js` | Lifecycle, the commands, the CodeLens provider, the webview panel, document listeners, and the message handlers. The only writer of the document. |
| `src/sourceRegion.js` | The part of the document the panel shows: the four translations across its edge, and the line tracking that keeps it findable. Pure Node. |
| `src/markdownBlocks.js` | Finds the ```plantuml blocks in a Markdown document, and answers which one the panel shows. Pure Node. |
| `src/diagramLenses.js` | Where the "Open Interactive Diagram" links go and what each says. Pure Node. |
| `src/diagramLensProvider.js` | Registers the CodeLens provider and turns those decisions into `vscode.CodeLens` objects; told what the panel shows through an injected getter. |
| `src/documentKind.js` | Which documents hold diagrams, and how: the PlantUML extensions, the `@start…` rule, and how far into plain text to look. Pure Node. |
| `src/settings.js` | Only what more than one file needs: the configuration section, path normalization, and the is-it-a-file predicate. |
| `src/sidecar.js` | Spawns and supervises the Python child; port handshake, token, health polling, error messages. |
| `src/backendInstall.js` | Finds the wheel inside the vsix, decides where its virtual environment goes, and drives the installer under each candidate interpreter. |
| `src/plantumlJar.js` | Resolves and validates the jar path before anything is spawned. |
| `src/webviewPage.js` | Fetches the page from the sidecar and supplies the values Flask cannot know. |
| `backend/` | Build product, gitignored: the one wheel this vsix ships. Written by `scripts/build_release.sh`. |
| `test/` | Mocha unit tests run by `@vscode/test-cli`. |

Python side, `src/plantuml_gui/`:

| File | Responsibility |
| --- | --- |
| `serve.py` | The sidecar entry point. Same Flask `app`, different startup: ephemeral port, `/health`, `/webview`, token auth, CORS, jar override. |
| `__init__.py` | Empty, and load-bearing: it makes `plantuml_gui` a regular package rather than an implicit namespace one. |
| `templates/webview.html` | The page the panel loads. Standalone, not a child of `index.html`. |
| `templates/partials/app_scripts.html` | The frontend's script list, shared by `index.html` and `webview.html`. |
| `templates/partials/diagram_toolbar.html` | The toolbar markup, shared by the same two pages; takes the attributes they differ on. |
| `static/diagram-toolbar.js` | Panzoom and the zoom buttons, for both pages. Loads at the end of `<body>`, not with `app_scripts`. |
| `static/vscode/fetchShim.js` | Rewrites the app's relative `fetch()` URLs, attaches the token, and reports requests that never reached the sidecar. |
| `static/vscode/editorShim.js` | An Ace-shaped object backed by the VS Code document. |
| `static/vscode/webviewInit.js` | Boots the reused app code inside the webview. |
| `static/vscode/webview.css` | Lays out the toolbar and the diagram, repaints them in the editor's theme, and hides the DOM elements that exist only to satisfy the app's code. |

Nothing under `static/vscode/` is loaded by the web app at `/`. It lives in this package
rather than in the extension because it is `<script src>` on a page Flask renders — serving
it next to `script.js` costs nothing, and the alternative is the extension resolving a
webview URI for each file and passing it in.
