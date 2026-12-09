# VS Code Extension: interfaces

## Interfaces

Six links, no two alike, each specified below as transport, who speaks first, payload,
authentication and failure. None of it comes from a shared schema — every contract here is
upheld by hand, so the constants are listed in
[Cross-runtime contracts](#cross-runtime-contracts).

Which pairs can talk at all is itself part of the design, and the empty cells matter as much
as the full ones:

| | host | webview | sidecar | java |
| --- | --- | --- | --- | --- |
| **host** | — | postMessage | spawn, and 3 HTTP requests | never |
| **webview** | postMessage | — | HTTP, continuously | never |
| **sidecar** | stdout, stderr | HTTP responses | — | subprocess |

### 1. Host → sidecar: process control

`spawn(pythonPath, ['-m', 'plantuml_gui.serve'], { env })`, from `src/sidecar.js`. Node
speaks first; the child can only answer through its own stdio. Environment is the only way
to configure a process before it starts, so all of it rides in there:

| Variable | Set when | Read by | Effect |
| --- | --- | --- | --- |
| `PLANTUML_GUI_TOKEN` | always | `install_token_auth()` | The per-launch secret. **Absent means no auth is installed at all**, which is what keeps plain `python -m plantuml_gui` usable. |
| `PLANTUML_GUI_JAR_OVERRIDE` | only if a jar resolved | `apply_jar_override()` | Assigns `PLANTUML_JAR` from inside the process, after `load_dotenv`. See [Jar override](sidecar.md#jar-override). |
| `PYTHONUNBUFFERED` | always `1` | CPython | Without it the port line sits in a block buffer and the handshake times out. |

Coming back: **stdout** carries exactly one meaningful line, `PLANTUML_GUI_PORT=<port>\n`,
and everything else on it is ignored (see [Port handshake](sidecar.md#port-handshake)); **stderr**
carries unstructured tracebacks mixed with werkzeug's request log, streamed to the output
channel and kept in a rolling 8 KB buffer (see [Failure reporting](sidecar.md#failure-reporting)).

One sidecar per window, shared by every panel, killed in `deactivate()`. Spawn `ENOENT`, an
import error, and no port line within 30 s all end the same way: panel disposed, notification
naming the setting to fix. A child that dies later is reported too, but differently — see
[Failure reporting](sidecar.md#failure-reporting).

### 2. Host → sidecar: HTTP

Node is not a proxy for the frontend: it makes three requests — `/health` once per sidecar
start, `/webview` once per panel, `/renderPNG` once per PNG saved — and every interaction
with the diagram goes straight from the webview to the sidecar instead. All three carry
`X-PlantUML-Token`.

| Request | When | Response | On failure |
| --- | --- | --- | --- |
| `GET /health` | Every 100 ms after the port line until it answers or 30 s passes; 2 s per attempt. | `{"status": "ok", "version": "<backend __about__.py version>"}` — `status` is never read, only the fact that something answered; `version` lands in `Sidecar.backendVersion`, see [Version compatibility](startup.md#version-compatibility). | Not-ready-yet; the deadline is what gives up. |
| `GET /webview?…` | Once per panel, 5 s timeout. | `text/html`, assigned verbatim to `panel.webview.html`. | `400` + `{"error": …}` on a bad parameter, `WebviewPageError` otherwise. |
| `POST /renderPNG` | On `savePng`, 60 s timeout — the render shells out to java. Sends `{ plantuml, page }`. | `image/png` bytes of that page, written to the file the save dialog returns. | Notification; nothing is written. |

The third one is the exception that proves the rule. It is the frontend's own route, called
with the frontend's own envelope, and the webview would be the natural caller — but a webview
has no filesystem and blocks downloads, so the bytes have to arrive in this process no matter
who fetches them. Asking here costs one request; asking there would cost the same request
plus a base64 copy of a 300-dpi image across the `postMessage` boundary. See
[Saving a PNG](features.md#saving-a-png).

The `/webview` query string is the whole of what the extension tells Flask about the panel:

| Parameter | Repeated | Value |
| --- | --- | --- |
| `base` | no | Where the *webview* reaches the sidecar, via `vscode.env.asExternalUri`. Must be an http(s) URL. |
| `csp_source` | no | `webview.cspSource`. Validated more laxly than the rest, since spaces and single quotes are legal CSP grammar. |
| `vendor_script`, `vendor_style` | yes | Webview URIs for the browser libraries. Sent with `append`, read with `getlist`, because **order is load order**. |

Flask derives `origin`, `token`, `token_header` and `script_hash` itself rather than
accepting them from the caller.

### 3. Host ↔ webview: `postMessage`

The only channel between Node and the browser frame — no shared memory, no filesystem, no
HTTP. Host side: `panel.webview.postMessage()` and `.onDidReceiveMessage()`. Webview side:
`acquireVsCodeApi()` once in `webviewInit.js`, then `.postMessage()` and a `window`
`message` listener.

Payloads go through the structured clone algorithm, so they must be plain data — strings,
numbers, arrays and object literals survive; functions, `Error`s, DOM nodes and class
instances do not. Every message carries a `type` discriminator.

| Direction | Message | Payload | Sent when |
| --- | --- | --- | --- |
| host → webview | `documentChanged` | `{ text, replaced }` | Once the webview has posted `ready`, on every document change, debounced 300 ms, and on a switch to another diagram or file. `replaced` marks a switch — a different diagram, as opposed to an edit of the one on screen — which the page seeds and renders directly, where it diffs an edit. That keeps the app's change-highlighting on the lines the user edited. |
| host → webview | `cursorMoved` | `{ row, column }` | On `onDidChangeTextEditorSelection`, undebounced, zero-based. |
| webview → host | `applyPuml` | `{ text }` | A diagram operation produced new source. |
| webview → host | `setHighlight` | `{ rows }`, zero-based line numbers | The shim's marker table changed. |
| webview → host | `savePng` | `{ page, pageCount }` | The toolbar's PNG button was clicked. `page` is the 0-based page on screen, for `newpage` diagrams. Carries no source: the host renders from the document. |
| webview → host | `backendUnreachable` | `{ route, detail }` | A `fetch()` to the sidecar was rejected rather than answered. See [Failure reporting](sidecar.md#failure-reporting). |
| webview → host | `undo` / `redo` | `{}` | An undo/redo shortcut was pressed outside a text field. See [Host ↔ the document](#6-host--the-document). |
| webview → host | `ready` | `{}` | The page finished booting. |

Four properties of the channel shape the code on both sides. There is **no
request/response** — no ids, no acks, no replies — which is why the write-back loop has to be
terminated by [comparing values](webview.md#why-the-write-back-loop-terminates). **Unknown types are
silently ignored**, both handlers being `if`/`else if` with no `else`, so adding a message
type is backwards-compatible but a typo in one end fails quietly. **Delivery starts only
once the receiver is listening**, which is the entire reason `ready` exists. And nothing is
authenticated or reported: the channel is private to the panel by VS Code's guarantee, and
posting to a disposed panel is a no-op rather than an error.

### 4. Webview → sidecar: HTTP

The app's own unmodified traffic — the same calls `index.html` makes. `fetchShim.js` adds
exactly two things in flight: a relative URL becomes `base + path`, and every request gets
the token header.

All POST routes take the same envelope:

```
POST <base><route>
Content-Type: application/json
X-PlantUML-Token: <token>

{ "plantuml": "<the entire .puml source>",
  "svg":      "<the currently rendered SVG>",
  "svgelement": "<outerHTML of the clicked element>",
  …operation-specific fields, e.g. "newname" }
```

Note what is *not* there: no file path, no document uri, no revision, no session id. The
whole source goes out and the whole source comes back, which is why one sidecar can serve
every panel without knowing that panels exist.

Responses are **not** uniform, and the split follows blueprint rather than what the route
does:

| Routes | Content type | Body |
| --- | --- | --- |
| `activity/`, all but two | `text/html`, a bare Flask `str` | The whole new source, or the queried value. Read with `response.text()` — not JSON, and not a diff. |
| `activity/`: `/getActivityPositions`, `/checkDuplicateArrow` | `application/json` | The blueprint's two exceptions: a row table, and `{"result", "type"}`. |
| `sequence/`, all of them | `application/json` | Always an envelope — `{"plantuml": …}` for a rewrite, `{"name": …}` or `{"text", "color"}` or a row table for a query. `/addGroup`, `/addSeqElse` and `/addBox` can answer `400` + `{"error": …}`. |
| `shared/`: `/render`, `/encode`, `/decode`, the four title routes | `text/html` | Bare text; `/render` returns the SVG itself, with the page count in `X-PlantUML-Page-Count`. |
| `shared/`: `/renderPNG` | `image/png` | Bytes, as an attachment. |

That inconsistency is historical rather than a rule being followed: the newer sequence
blueprint standardised on JSON envelopes and the activity blueprint never did. The frontend
matches it correctly today, but it is a trap when adding a route, because reading a JSON
response with `.text()` yields a JSON *string* that flows onward into the document without
erroring anywhere.

Two things sit outside that shape. `GET /static/...` is issued by `<script src>` and
`<link href>`, so it carries no token and is exempted by endpoint name (see
[Token authentication](sidecar.md#token-authentication)). And every request here is cross-origin,
since the page origin is `vscode-webview://<uuid>`, so the browser preflights anything
carrying JSON or the token header; `install_cors()` answers with
`Access-Control-Allow-Origin: *`, `Allow-Headers: Content-Type, X-PlantUML-Token`,
`Allow-Methods: GET, POST, OPTIONS` and `Max-Age: 7200`. It also sends
`Access-Control-Expose-Headers: X-PlantUML-Page-Count`: a cross-origin fetch can only read
safelisted response headers otherwise, and the frontend reads the page count off `/render`.

A bad or missing token gets `403` + `{"error": "invalid or missing token"}`. The app's code
never anticipated a 403, so it surfaces as a failed render rather than a message — check the
webview devtools network tab.

### 5. Sidecar → PlantUML: subprocess

One `java` process per render, from `shared/render.py`, source in on stdin and image out on
stdout:

```
java -DPLANTUML_LIMIT_SIZE=16384 -jar $PLANTUML_JAR -pipe -tsvg
java -DPLANTUML_LIMIT_SIZE=16384 -jar $PLANTUML_JAR -pipe -tpng -Sdpi=300
```

`PLANTUML_JAR` is read per call rather than captured at import, which is precisely what makes
the `PLANTUML_GUI_JAR_OVERRIDE` indirection work.

### 6. Host ↔ the document

Not cross-process, but the link that closes the loop. The host reads with
`document.getText()` and writes with a `WorkspaceEdit` — one edit, so one undo step, so
Ctrl+Z undoes a diagram click. It is the **only** write path to the file; neither the
webview nor the sidecar can reach it.

Undo from the panel goes through the same stack. A webview has no document, and VS Code
can only undo through a focused text editor, so on `undo`/`redo` the host focuses the
document's editor (reopening it beside the panel if its tab was closed), runs the built-in
command, and reveals the panel again (`runDocumentCommand`). Requests are queued so a held
key cannot interleave the focus changes. The stack belongs to the whole document, so in a
Markdown file an undo from the panel can also undo prose.

Which document that is follows the active editor: clicking into another diagram file points
the panel at it, resends its text and retitles the tab, so one panel serves every diagram in
the window.

#### The region

What the panel shows is a **region** of that document: a line range, plus the indentation
its lines carry inside the file. `src/sourceRegion.js` owns the idea. For a `.puml` file the
region covers the whole document, which is what keeps one code path serving both it and a
diagram in a Markdown code fence.

Five things cross that boundary, and each is translated:

| Crossing | Translation |
| --- | --- |
| the source posted to the webview | `regionSource(text, region)`, which slices the lines and strips the region's indentation |
| a rewrite written back | `regionRange()` covers the region's whole lines, and `indentSource()` puts the indentation back |
| `setHighlight` rows → decorations | `toDocumentRow(region, row)` |
| the caret's line → `cursorMoved` | `toRegionRow(region, line)` for the lines the region covers, `NO_DIAGRAM_ROW` (-1) for the rest |
| the PNG source | `regionSource()`, as for the post |

The region is **located afresh on every use**, by `currentRegion()`. A block's lines move
under every edit — its own rewrites change how many it has, and typing above it moves all of
them — so finding it in the text as it stands is what keeps each write and each highlight
aimed at the block as it is. `activeBlock` remembers the block by its opening fence, and the
change listener follows that line through each edit with `trackLine()`.

An edit can rewrite the fence line itself, or take the block away. `currentRegion()` then
has no region to give, and each of the five sites answers for it: the panel keeps the diagram
on screen, the write is logged and left, the highlight comes off, the caret post carries
`NO_DIAGRAM_ROW`, and the PNG button reports it. The caret moving into a block takes the
panel on from there. So a diagram gesture only ever writes into a block the document holds,
which is the property that keeps prose safe.

#### Which files the panel follows

`isPlantUmlDocument()` decides which files may take it over. A PlantUML extension —
`.puml`, `.plantuml`, `.pu`, `.iuml`, `.wsd`, `.uml` — qualifies whatever the file holds, and
so does a `plantuml` language id. A `plaintext` document qualifies once it opens a `@start…`
block within its first `DIAGRAM_SNIFF_LINES` lines, which is what makes diagrams kept in
`.txt` work. A `markdown` document qualifies once it holds a ` ```plantuml ` block, the whole
file being read since a diagram belongs wherever the prose put it. Every other language
leaves the panel alone: the whole document is the source, so a diagram quoted in a docstring
would be rendered with the code around it.

A document that is not followed leaves the panel on the file it was showing. So does a
settings tab, and so does focus in the panel itself — there is no active text editor then.

The file-type rules live in `src/documentKind.js` (pure Node); `documentKind()` in
`extension.js` adapts a `TextDocument` to it. The CodeLens links and `markdownBlocks.js` use
the same module, so a link only appears on a file the panel would show.

#### CodeLens links

`src/diagramLensProvider.js` registers the provider; `src/diagramLenses.js` decides where the
links go: one per Markdown block on its fence, and one above the first `@start…` line of a
PlantUML or plain-text file (line 1 for an empty PlantUML file). The provider gets a
`showing` getter from `activate()` and returns a `refresh()`.

Each link runs `openDiagram` with `[uri, line]`, the line being the block's first content
line, which `blockToFollow()` matches. In the file already shown, `showTarget()` switches
block like a caret move; the active-editor listener uses `showDocument()`, which only
switches files.

The link for the diagram on screen reads "Showing in Diagram Panel" and reveals the panel.
`refreshLenses()` fires when the panel opens, switches or closes. A link reveals the panel
with `preserveFocus` (`resolveTarget()`'s `fromLink`), because VS Code drops a pending
CodeLens refresh when the editor loses focus. A rewritten fence (`LINE_GONE`) matches no
link. `editor.codeLens` hides the links; there is no setting of our own.

#### Markdown blocks

`src/markdownBlocks.js` finds the diagrams in a Markdown file. A block is a fence opened
with backticks and the info string `plantuml`, compared case-insensitively, whose content
holds a `@start…` line and which has a closing fence; that fence is the line the diagram ends
at, and the end of the range a rewrite is written into. Any leading indentation is allowed,
so a fence inside a list item works: the indentation is reported on the block, stripped from
what the renderer is given, and put back on the way in. A block is a region plus its fence
line, so what the scanner finds is what the translation above takes.

The scan walks the document line by line, tracking every fence of either kind. A closing
fence is the one carrying an empty info string, so a ` ```plantuml ` line inside a
` ```text ` block reads as content and stays somebody's example. `puml`, `uml` and `~~~`
fences are code blocks like any other.

Which block the panel shows is the caret's business. Opening picks the caret's block, else
the file's first (`blockToShow`). Moving the caret into another block switches to it
(`blockToFollow`), and the panel stays where it is when the caret is in prose, on a fence, or
in the diagram already on screen — so reading around a diagram keeps it on screen. The tab
title carries the fence line, `PlantUML: notes.md:12`, since one file can hold several.

One hazard is worth knowing: a modal open in the panel computes its rewrite from the source
the page holds, so switching diagrams while one is open — which in a Markdown file is a caret
move — leaves that modal working from the diagram the panel has left. Closing it would take
a source token through `documentChanged` and `applyPuml`.

## Cross-runtime contracts

There is no shared schema, so these values are duplicated and must be kept in step by hand.
Each site carries a comment naming the other.

| Value | Node | Python |
| --- | --- | --- |
| `PLANTUML_GUI_PORT=` | `src/sidecar.js` (`PORT_LINE_PREFIX`) | `serve.py` (`PORT_LINE_PREFIX`) |
| `X-PlantUML-Token` | `src/sidecar.js` (`TOKEN_HEADER`) | `serve.py` (`TOKEN_HEADER`) |
| `/webview` | `src/webviewPage.js` (`WEBVIEW_PATH`) | `serve.py` (`WEBVIEW_ROUTE`) |
| `/renderPNG` | `extension.js` (`savePng`) | `shared/routes.py` (`renderpng`) |
| `PLANTUML_GUI_TOKEN`, `PLANTUML_GUI_JAR_OVERRIDE` | `src/sidecar.js` (`buildEnv`) | `serve.py` (`TOKEN_ENV`, `JAR_ENV`) |
| The message types | `extension.js` | `static/vscode/` shims |
| Python 3.10 as the floor | `src/backendInstall.js` (`MIN_PYTHON`) | `pyproject.toml` (`requires-python`) |

The floor is asserted by a test: `test/backendInstall.test.js` reads `requires-python` out of
`pyproject.toml` and compares. pip enforces it a second time, refusing the wheel on an
interpreter below `requires-python`; the check in `MIN_PYTHON` is what turns that into "try the
next candidate".

One more invariant lives entirely in the page: the script load order in `webview.html` —
vendor, then shims, then app, then boot. Every step of it is justified in that file.
