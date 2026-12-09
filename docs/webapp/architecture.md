# Architecture

PlantUML Interactive Editor is structured in five layers.

## Layer 1: Entry Point and Flask Routes

All paths are relative to `src/plantuml_gui/`.

- `__main__.py` — Imports `app` from `app.py` and calls `app.run(debug=True)`. Run with `python -m plantuml_gui`.
- `serve.py` — Sidecar entry point for the VS Code extension: runs the same app on an ephemeral port, optionally behind a shared token, and adds the `/health` and `/webview` routes. See `docs/extension/sidecar.md`.
- `app.py` — Creates the Flask app and registers three Blueprints; it defines no routes itself.
- `shared/routes.py` (`shared_bp`), `activity/routes.py` (`activity_bp`), `sequence/routes.py` (`sequence_bp`) — The routes. All are POST except `/` and `/changelog`; see `routes.md` for the full list. Each route extracts JSON fields from the request, calls the appropriate element module function, and returns the result (usually modified puml text).

The Flask app is stateless. There is no database or session storage. Diagram state lives entirely in the URL (encoded puml text).

## Layer 2: Data Models

- `activity/classes.py` — Data classes for activity diagrams: `RectElement`, `PolyElement`, `Ellipse`, `TextElement`, `SvgChunk`, and the `TreeNode` hierarchy (`IfElseNode`, `RepeatSwitchNode`). Also contains helper functions for navigating nested if/else/repeat structures in puml lines.
- `sequence/classes.py` — Data classes for sequence diagrams: `Participant`, `Message`, `Diagram`, `ParticipantDeclaration`. The `Diagram` class parses SVG to extract participants and messages, and assigns source line indexes from the puml text. Declaration parsing (`parse_participant_declaration`, `participant_declarations`, `reference_name_for`) joins what the SVG shows (the displayed name) to what the puml body refers to (the alias), which only the source knows. Reading a header's label is `participant_label`, and matching it against a declaration goes through `display_names_match`. Only the `participant` keyword is parsed, since it is the only lifeline the editor can click.

## Layer 3: Rendering Pipeline

- `shared/render.py` — Invokes the PlantUML JAR via `subprocess.run` to produce SVG or PNG output. The JAR path comes from the `PLANTUML_JAR` environment variable (loaded from `.env` by python-dotenv). Command: `java -DPLANTUML_LIMIT_SIZE=16384 -jar $PLANTUML_JAR -pipe -tsvg`.
- `shared/svg_style.py` — `style_has` and `is_bold`: compare SVG style and font-weight values across PlantUML versions (see "Matching Styles and Bold Text" in `element_pattern.md`).
- `shared/puml_encoder.py` — Encodes puml text into a URL-safe string (zlib compress → base64 → custom alphabet translation) and decodes it back. Used for sharing diagrams via the browser address bar.

## Layer 4: Element Modules

Each diagram element type has its own Python module. The activity modules all follow a shared pattern: parse the SVG with PyQuery to build a list of `SvgChunk` objects, count through the chunks to find the clicked element, locate the corresponding line index in the puml text, manipulate the puml lines (edit, delete, add), and return the modified puml string. The sequence modules also parse the SVG with PyQuery but do not use `SvgChunk`; they match the clicked element by its SVG geometry against the model in `sequence/classes.py`.

Activity modules (`activity/`):

- `activity.py` — Activity boxes (rectangles)
- `if_statements.py` — If/else and switch statements (polygons)
- `ellipse.py` — Start/stop/end markers (ellipses)
- `fork.py` — Fork/join parallel processing (rectangle bars)
- `whilepoly.py` — While loops (polygons)
- `note.py` — Note annotations
- `group.py` — Groups and partitions
- `arrow.py` — Arrow/connection handling
- `connector.py` — Connector elements (small labeled circles)
- `merge.py` — Merge points
- `positions.py` — Editor-row positions for every activity element (powers editor→diagram hover highlighting; reuses the other modules' line finders)
- `add.py` — Element creation logic (inserts new puml lines for a given element type)
- `util.py` — Utility functions (e.g. `index_of_clicked_element`)

Sequence modules (`sequence/`):

- `participant.py` — Participants: add, rename entry point, delete, positions
- `rename.py` — Participant rename (alias generation, token-aware reference rewriting)
- `message.py` — Messages: add (y-based insertion), edit text and color, delete, positions
- `activation.py` — Activation bars (activate + deactivate/destroy pair)
- `group.py` — Group blocks (group, alt, opt, loop) and their else branches
- `box.py` — Participant boxes (add, delete, nesting via teoz)
- `note.py` — Notes (add, edit, delete)
- `pages.py` — Multi-page (`newpage`) diagrams: page boundaries, masking the other pages
- `insertion.py` — Y-based insertion index for new messages and notes
- `positions.py` — `get_sequence_positions`: one fetch for the editor rows of every element type
- `errors.py` — Errors that are safe to show the user, each mapped to a fixed message
- `util.py` — Shared utilities (note position extraction, multi-line text escaping)

Shared modules (`shared/`):

- `title.py` — Diagram titles (used by both diagram types)
- `parse_changelog.py` — `CHANGELOG.md` parser for the in-app version history

## Layer 5: Frontend

- `templates/index.html` — Single-page app template. Loads Bootstrap, jQuery, Popper.js, Ace Editor, panzoom, jsdiff and tippy.js (with `@popperjs/core`) from CDNs. Includes the app's own JS and CSS. Uses `{% include %}` and macros to pull in the partials.
- `templates/webview.html` — The page the VS Code extension's webview loads, rendered by `serve.py`'s `/webview` route. Reuses the same partials and app scripts as `index.html`.
- `templates/partials/app_scripts.html` — Macro emitting the app's `<script>` tags in load order; shared by `index.html` and `webview.html`.
- `templates/partials/diagram_toolbar.html` — Macro for the diagram toolbar (zoom out/in/fit, previous/next page for multi-page diagrams, PNG); shared by both pages.
- `templates/partials/activity_menus.html` — All activity diagram context menus and modal dialogs.
- `templates/partials/sequence_menus.html` — Sequence diagram context menus and modal dialogs.
- `templates/partials/help_modal.html` — The Help modal opened by the global bar's (?) button: Getting started walkthroughs (GIFs in `static/help/`), Mouse & keyboard reference, Docs & support. Bootstrap tabs, no app JS; styled by `static/css/help.css`. Included by `index.html` only.
- `static/script.js` — Core logic: editor initialization (Ace with PlantUML syntax mode), rendering (calls `/render` and `/encode`), URL hash management, undo/redo history, diagram type detection, indentation, panning/zooming, and utility functions.
- `static/activity.js` — Event listeners and fetch calls for all activity diagram interactions (edit, delete, add, detach, context menus for activities, if-statements, ellipses, forks, notes, groups, merges, whiles, connectors, arrows). Also owns the activity side of the editor→diagram hover highlighting: hoverable elements are registered per type during handler setup, joined by ordinal with the row tables from `/getActivityPositions`, and highlighted/restored through the shared `hover-highlight.js` core via `highlightActivityForRow`/`resetActivityHighlight`.
- `static/hover-highlight.js` — Shared editor→diagram hover-highlight core used by both `activity.js` and `sequence-operations.js`: pure functions over a per-diagram row map and active-highlight list (`registerHoverRow`, `highlightHoverRow`, `clearHoverHighlight`, `findActiveHighlight`) plus the `attributeHighlight`/`stylePropertyHighlight` style factories. Also owns the editor-side dispatch (`initEditorHoverHighlighting` wires the editor hover/leave listeners; `highlightEditorRow`/`resetEditorHighlight` route the current row to the active diagram type).
- `static/title.js` — Shared diagram-title editing (double-click to edit, modal, edit/delete wiring), used by `activity.js` and `sequence-operations.js`.
- `static/svg-style.js` — `styleHas` and `isBold`, the frontend mirror of `shared/svg_style.py`. Loaded before the other app scripts.
- `static/diagram-toolbar.js` — Pan and zoom for the diagram and the zoom buttons; loaded by both `index.html` and `webview.html`. The PNG button is wired by each page separately.
- `static/sequence-operations.js` — Sequence participant operations (add/rename/delete) and the orchestration of the sequence interactions below.
- `static/sequence-message.js` — Add-message interaction (hover, ghost arrow, modal).
- `static/sequence-activation.js` — Activation-bar interaction (ghost bar, two-click).
- `static/sequence-group.js` — Group-block interaction (ghost box, two-click, modal) and the add-else gesture.
- `static/sequence-box.js` — Participant-box interaction (horizontal ghost box, two-click add; edit and delete via the lifeline context menu).
- `static/vscode/` — `fetchShim.js`, `editorShim.js`, `webviewInit.js`, `webview.css`: loaded only in the VS Code webview, where they replace the relative `fetch()` URLs and the Ace editor. See `docs/extension/webview.md`.

## Summary

*The frontend sends the current PlantUML text + rendered SVG + click coordinates to the backend; the backend parses the SVG to find what was clicked, manipulates the corresponding lines in the puml text, and returns the modified text; the frontend re-renders it.*
