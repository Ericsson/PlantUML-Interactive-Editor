# Change Log

The extension and the `plantuml-gui` backend it is built against carry the same
`X.Y.Z` version, since the two are installed as a pair and the frontend ships
inside the backend.

Changes to the diagram editing itself are listed in the repository's
[CHANGELOG.md](../CHANGELOG.md).

## [Unreleased]

- Added an **Open Interactive Diagram** link above every diagram, so the panel
  opens without the Command Palette: on each ` ```plantuml ` block in Markdown,
  and above the `@start…` line of `.puml` and diagram `.txt` files. The link on
  the diagram on show reads **Showing in Diagram Panel**. `editor.codeLens`
  hides the links. The extension now activates when a Markdown or plain-text
  file opens; the backend still starts only with the first diagram.

## [0.32.1] - 2026-11-23

- Fixed undo and redo while the diagram panel has focus. Ctrl+Z (Cmd+Z on
  macOS) and Ctrl+Y / Ctrl+Shift+Z now undo and redo the document without
  clicking into the code editor first; the history is the same one the code
  editor uses. Inside a text field in the panel they still undo the typing.
  In a Markdown file, undo covers the whole file, prose included.

## [0.32.0] - 2026-11-12

- Added support for diagrams written in Markdown files. A `.md` file holding a
  ` ```plantuml ` block is followed by the diagram panel: put the caret in a
  block and the panel shows that diagram, and editing it in the panel rewrites
  the block's lines and leaves the prose around them alone. A file may hold
  several — moving the caret into another block switches to it, the caret in
  prose keeps the current one on screen, and the tab names the block by its
  fence line (`notes.md:12`). A fence indented inside a list item keeps its
  indentation, and the PNG button exports the diagram the panel is showing.
  A block counts once it opens with ` ```plantuml `, holds a `@start…` line and
  is closed.
- Switching the diagram the panel shows, or the file, now leaves the editor's
  change highlighting on the lines you edited. Arriving at another diagram
  previously marked most of its lines as freshly changed.

## [0.31.0]

- First packaged release.
