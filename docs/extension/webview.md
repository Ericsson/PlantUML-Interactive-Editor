# VS Code Extension: the webview

## The webview page

A webview is a sandboxed frame whose HTML you supply as a **string**, so the page has an
artificial origin and relative URLs resolve to nothing. Local files must be converted with
`webview.asWebviewUri()` and their directory listed in `localResourceRoots`. A strict CSP
applies. The only channel to the extension host is `postMessage`.

### Why Flask renders it

The page's content *is* the web app's frontend — its markup, its CSS, its context-menu
partials — and the sidecar is already a server that has all of it plus the Jinja to render
it. So `install_webview_route()` renders `templates/webview.html` and `fetchWebviewPage()`
asks for it over HTTP.

The result: no HTML in the extension, no copy of the frontend, no build or sync step, and no
way for the webview to run a stale copy of a file edited in `src/plantuml_gui/`.

### Why the parameters are validated, not escaped

The four query parameters themselves are listed under *Host → sidecar: HTTP* in
[Interfaces](interfaces.md#interfaces). What matters here is that all of them are reflected into the
document, so `serve.py` validates rather than escapes them. Jinja escapes quotes, but that does not help here: a semicolon inside a CSP source
starts a new directive of the caller's choosing, and whitespace splits one value into
several. `csp_source` gets a laxer rule than the rest — spaces and single quotes are
legitimate CSP grammar, and a compound `cspSource` is what VS Code Remote-SSH produces.

### CSP

```
default-src 'none';
img-src     {csp_source} {origin} data:;
style-src   {csp_source} {origin} 'unsafe-inline';
script-src  {csp_source} {origin};
font-src    {csp_source} {origin};
connect-src {origin}
```

Two sources and nothing else: the sidecar, for the frontend, and the webview's own source,
for the browser libraries. This is what makes it safe to `innerHTML` PlantUML-rendered SVG
from an untrusted `.puml` file — injected markup can carry neither origin, so an inline
`<script>` or an SVG `onload` handler is blocked. `'unsafe-inline'` is style-only; there is
no script equivalent and no nonce, because the page has no inline script at all. What the
shims need is on `<body data-*>` instead.

### Browser libraries

`index.html` loads jQuery, Bootstrap, panzoom and jsdiff from CDNs, which the CSP blocks. The
extension declares them as npm **runtime** dependencies (so `vsce` packages them into the
VSIX), lists `node_modules` as the single `localResourceRoots` entry, and passes their
webview URIs in `VENDOR_SCRIPTS` / `VENDOR_STYLES`. The order matters: jQuery before
Bootstrap, and jQuery pinned to 3.x because Bootstrap 4 requires <4.

Three libraries `index.html` loads are deliberately absent:

- **Ace** — `editorShim.js` replaces it.
- **Popper** — Bootstrap 4 needs it only for dropdowns, tooltips and popovers instantiated
  through Bootstrap's own JS. The page uses Bootstrap for modals, which do not need it, and
  the context menus are `.dropdown-menu` markup positioned and toggled by the app's own code
  rather than by `data-toggle="dropdown"`. The one `data-toggle="dropdown"` in the codebase
  is on `index.html`'s global bar, which this page does not have.
- **tippy.js** — only ever bound to `[data-tippy-content]`. This page shares its toolbar markup
  with `index.html`, so the shared macro takes the attribute name as an argument: the buttons
  carry plain `title` tooltips here, and a test asserts the page requests no tooltip it cannot
  show.

### DOM the app assumes

`webview.html` contains `#popup`, `#editor`, `#version` and `#version-panel`, all hidden by
`webview.css`. They exist because the app's code dereferences those ids without null checks;
one missing id throws during setup and kills every interaction while the diagram still
renders.

The toolbar's four ids — `#zoom-in`, `#zoom-out`, `#zoom-fit`, `#png` — look like more of the
same but are not. The app's `buttonEventListeners()` binds `#png` too, and this page never
calls it (see [`webviewInit.js`](#webviewinitjs)); these are the page's own ids, bound by
`webviewInit.js` to its own handlers. They are dereferenced without a null check for the same
reason, so the same failure mode applies.

### The toolbar

Shared with `index.html`, not copied from it, in both halves: the markup is the
`diagram_toolbar` macro in `partials/diagram_toolbar.html`, and the three zoom buttons are
wired by `static/diagram-toolbar.js`, which both pages load. That code used to be inline in
`index.html`; it moved into a file precisely because this page cannot run an inline script.
It is not in `app_scripts.html` with the rest of the frontend, because unlike those it reads
the DOM as it runs and so has to load at the end of `<body>` rather than from `<head>`.

The macro takes the two arguments the pages differ on. `tooltip_attr` is an attribute *name*:
`data-tippy-content` for `index.html`, `title` here, for the reason under
[Browser libraries](#browser-libraries). `png_tooltip` differs because `#png` is the one
button whose behaviour is not shared at all — see [Saving a PNG](features.md#saving-a-png) — so each page
wires it separately, `index.html` through `buttonEventListeners()` and this page through
`webviewInit.js`.

What is genuinely webview-only is the CSS. `webview.css` changes two things: `body` becomes a
flex column with the diagram as the growing item — replacing `#colb-container`'s
`position: absolute; inset: 0`, which assumed the diagram was the whole panel — and the
palette tokens are redefined *on the toolbar* in terms of `--vscode-*`. Scoped there rather
than on `:root` because `tokens.css` is a fixed light theme that the context menus read too;
overriding globally would repaint them.

## The shims

### `fetchShim.js`

The app calls `fetch("editText", ...)`, `fetch("render", ...)` and so on with relative URLs,
which in a browser resolve against the Flask origin and in a webview resolve to nonsense.
The shim wraps `window.fetch`: relative URLs get the `base` prefix, absolute ones are left
alone, and every request gets the token header. It reads the base, token and header name
from `document.body.dataset`, which is what keeps it a static file rather than a template.

Must load before any app script. Rewriting the URLs here is the only change the app's
`fetch()` call sites need — and there are dozens, most of them in `activity.js`.

### `editorShim.js`

The app reaches the source through exactly one object — Ace's `editor` — and through a small
slice of its API: many `session.getValue()` calls, two `session.setValue()`, a few markers and
a cursor read. This file supplies an object of that shape backed by the VS Code document.

The single most important method is `session.setValue()`. Every diagram operation ends by
calling `setPuml()` — dozens of call sites across the frontend — and `setPuml()` calls
`setValue()`. Instead of mutating an Ace buffer, the shim posts `applyPuml` to the host and
fires the `change` handlers so the app re-renders as it expects to. Pointing that one method
at the document is what routes every source-rewriting route into the file.

It also provides:

- a `window.ace` global with a four-number `Range`, which must exist before `script.js` is
  even parsed, because that file runs `ace.require("ace/range").Range` at load time;
- an Ace-shaped marker table, whose shape matters because `clearMarkers()` iterates it and
  filters on `marker.clazz == "hover"`; markers classed `hover` are pushed to the host as
  `setHighlight`;
- `applyDocumentText`, `primeDocumentText` and `applyCursor`, which the host drives;
- no-ops for `setMode`, `setOption`, `setTheme`, `resize` and `on`;
- a stubbed `history.replaceState`, because `renderPlantUml()` mirrors the diagram into the
  page URL as a shareable hash and a webview has no address bar.

### `webviewInit.js`

Loaded last, because `script.js` declares `let editor;` at top level — a lexical binding, not
a property of `window` — and only another classic script sharing that global scope can
assign it.

It deliberately does not call the web app's own bootstrap:

- `initeditor()` builds an Ace instance and, finding no `?hash` in the URL, calls
  `setDemo()`, which would overwrite the user's file with the demo diagram.
- `addUtilEventListeners()` calls `buttonEventListeners()`, which binds the web app's global
  bar (New/Undo/Save/PNG). Most of those buttons do not exist here, and `addEventListener` on
  `null` throws. `#png` is the exception and still must not go through it: that handler
  downloads through an `<a download>`, which a webview blocks. See [Saving a PNG](features.md#saving-a-png).

So the listeners `initeditor()` would have registered are re-registered explicitly —
`session.on('change')` and `selection.on('changeCursor')` — without which the diagram would
render once at boot and never again. It then calls `titleEventListeners()`, binds Ctrl+Enter
for modal submit, sends Ctrl/Cmd+Z, Ctrl+Y and Ctrl/Cmd+Shift+Z to the host as `undo`/`redo`
(outside text fields, which keep their own undo; the web app's history array is not used),
binds `#png`, and posts `ready`.

`#png` is the one line here that adds behaviour rather than restoring it, and the only part of
the toolbar this file owns: panning and the zoom buttons are already set up by
`static/diagram-toolbar.js`, loaded just before it. All it does is post `savePng`.

The context menus need no attention here: they are wired by `checkDiagramType()` during
`renderPlantUml()`.

## Message protocol

The message types, their payloads and the guarantees the channel does and does not give
are specified under *Host ↔ webview* in [Interfaces](interfaces.md#interfaces). What follows is the part
that the message list does not show: why the two directions do not chase each other forever.

### Why the write-back loop terminates

A diagram edit posts `applyPuml`; the host writes the document; the write fires
`onDidChangeTextDocument`; the host posts `documentChanged`; the webview receives its own
change back. The loop is broken by **value comparison on both sides**:

- `applyPuml()` returns early when the text equals `document.getText()`.
- `applyDocumentText()` returns `false` when the text equals what the shim already has, so
  no `change` fires and no re-render happens.

The `applyingEdit` flag in `extension.js` is only a reentrancy guard around `applyEdit`.
Comparing values rather than tracking whose turn it is means a genuine edit can never be
swallowed, which a turn-based flag would eventually do.

`webviewInit.js` treats the first `documentChanged` specially: it primes the text without
firing `change`, then calls `renderPlantUml()` once explicitly, so the initial render does
not go through the debounce and race the handler setup.
