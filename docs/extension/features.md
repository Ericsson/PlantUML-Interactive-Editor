# VS Code Extension: feature walkthroughs

## Worked example: renaming an activity box

```
webview   click handler (activity.js, bound by checkDiagramType) captures
          lastclickedsvgelement.outerHTML, shows the modal, reads the new text
          fetch("editText", {plantuml, svg, svgelement, newname})
            ↳ fetchShim → http://127.0.0.1:<port>/editText + token header
sidecar   token check → activity_bp route → PyQuery finds this is the Nth rect,
          finds the Nth activity line, rewrites it → returns the full puml text
webview   setPuml(text) → indentPuml → editor.session.setValue(text)
            → postMessage {applyPuml, text}
            → fire change → debouncedRenderPlantUml()
host      applyPuml(): text differs, so a WorkspaceEdit replacing the full range
          → the file is dirty in VS Code, as one undo step
          → onDidChangeTextDocument → 300 ms → postMessage {documentChanged}
webview   applyDocumentText(text) → identical → returns false. Loop ends.
          Meanwhile the debounced render POSTed /render and swapped in the new SVG.
```

Typing directly in the VS Code editor enters the same flow at
`onDidChangeTextDocument`, where `applyDocumentText` returns `true` and a re-render follows.

## Saving a PNG

The one feature that runs backwards through the architecture. Everywhere else the webview
talks to the sidecar and the host only owns the document; here the host does both.

```
webview   #png clicked → post {savePng, page, pageCount}   page on screen, no source
host      POST /renderPNG {plantuml: regionSource(document.getText(), region), page}
sidecar   routes.py renderpng() → render.py → java -pipe -tpng -Sdpi=300 (that page only)
sidecar   send_file(image/png) → response.arrayBuffer()
host      showSaveDialog → workspace.fs.writeFile
```

Three things about it are deliberate:

- **The message carries no source.** The document is the authority — every diagram edit
  reaches it through `applyPuml` before a render can be asked for — and the webview's copy is
  a shim's cache of the same text. Reading it here removes the question of which is newer.
  It also means the PNG ignores the panel's pan and zoom, and comes out identical to the one
  the web app's button produces. What is read is the [region](interfaces.md#6-host--the-document) the panel
  is showing, so a diagram in a Markdown fence is exported as that diagram; a render comes
  from a block the document still holds, the document being what has the diagram to give.
- **An empty body is a failure.** `_create_png_from_uml` runs java with `check=False` and
  returns its stdout whatever happened, so a jar that could not run arrives as `200` with
  nothing in it. Writing that leaves a zero-byte `.png` that looks like a save that worked, so
  the host checks the length before opening the dialog.
- **A cancelled dialog is not an error.** `showSaveDialog` resolves to `undefined`, and the
  handler returns without a notification.

The save dialog opens on `<basename>.png` beside the document — `<basename>-page-<n>.png`
(1-based) when the diagram has more than one `newpage` page — which for a Markdown file
holding several diagrams is the same name for each of them; the name is the user's to change
in the dialog. When a different diagram replaces the one on screen, the page resets to the
first (`resetPage()` in `webviewInit.js`).

The web app's own `#png` handler in `script.js` is never reached: it is registered by
`buttonEventListeners()`, which `webviewInit.js` does not call. Its approach — a temporary
`<a download>` — cannot work in a webview at all.

## Highlighting

**Diagram → editor** works fully. Hovering a diagram element makes the app call
`session.addMarker(range, "hover", ...)`; the shim collects the marked rows and posts
`setHighlight`; `applyHighlight()` translates those rows into document lines through the
[region](interfaces.md#the-region), keeps the ones the document has lines for, and calls `setDecorations`
on every visible editor showing the document. The decoration type is created once at module
level, since each one is a resource VS Code tracks.

**Editor → diagram** is degraded by design. VS Code exposes no per-line mouse-hover event
for text editors, so the shim's `editor.on()` is a no-op and
`initEditorHoverHighlighting()` binds to nothing. It is still called so the wiring is
complete if that ever changes. The feature instead follows the caret:
`onDidChangeTextEditorSelection` → `cursorMoved` → `applyCursor` → the app's
`cursorChangeListener` → `highlightEditorRow()`, which uses the row tables fetched once per
render from `/getActivityPositions` and `/getSequencePositions`. A caret on one of the
region's lines carries that line's row; a caret elsewhere in the file carries
`NO_DIAGRAM_ROW`, which clears the diagram's highlight as the caret leaves it.
