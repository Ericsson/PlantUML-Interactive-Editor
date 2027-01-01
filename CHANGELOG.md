# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### External

- Fixed interactive editing with PlantUML 1.2026 (e.g. lifeline hover and context menu, title editing). Older versions still work.
- The **New** menu now has **Activity Diagram** and **Sequence Diagram** entries that start a minimal diagram of that type, so the matching menus are available from the start.
- Updated the sequence-diagram demo
- Fixed adding a sequence-diagram message or note below the last message of a group: it was placed after the group instead of inside it. Clicking inside a group's box now always adds inside the group (and in the branch you clicked, around `else` lines), and clicking above a group adds before it.
- Redesigned the Help (`?`) modal. It now opens on a Getting started tab that walks through building an activity diagram and a sequence diagram, each with an animation and numbered steps beside it. The usage tips moved to a Mouse & keyboard tab, grouped by editing, moving around, code and diagram, and sharing. The documentation links and support contacts moved to a Docs & support tab, which also links to the list of supported features.
- Sequence diagrams: add and edit solid (`<->`) and dashed (`<-->`) bidirectional messages. The message dialog picks the arrow with picture buttons, so Add Message no longer needs a separate arrow menu.
- Fixed sequence diagrams with a lost message (`A ->x B`, `x<-`, `<->x` and similar): every message after it pointed at the line above it, so editing, deleting or hovering it acted on the wrong message. Lost messages themselves can now be edited and deleted too.

### Internal

- Added end-to-end tests for the Save button: download fallback, Save As dialog and cancelling the dialog (`tests/e2e/test_ribbon.py`).

- Add and Edit Message share one dialog setup (`openMessageDialog`); the arrow submenu and the dashed/bidirectional ghost previews were removed.
- Added opt-in, anonymous visit counting (`shared/visits.py`), off unless configured.

- Element classifiers compare style and font-weight values with the new `style_has`/`styleHas` and `is_bold`/`isBold` (`shared/svg_style.py`, `static/svg-style.js`) instead of strings.

- Tests can pick the PlantUML jar with `PLANTUML_JAR_TEST`; CI runs on 1.2026.6 and 1.2024.7.

- Restructured the developer docs for agents: `docs/webapp/` holds the web app docs, and `docs/extension.md` is split into topic files in `docs/extension/` (section text unchanged). Two new Kiro skills, `webapp-docs` and `extension-docs`, index them so an agent reads only the doc a task needs. `.kiro/steering/tech.md` now covers the extension's stack and commands.

- Fixed outdated developer documentation and Kiro steering: three blueprints instead of one, package-qualified module paths, the `sequence-*.js` files instead of the removed `sequence.js`, Playwright instead of Jasmine, missing route fields (`page`, `boxes`, `pageBoundaries`), multi-page PNG saving in the extension, and the extension README's settings precedence and plain-text detection. Hard-coded counts in `docs/extension.md` are reworded so they don't go stale. `.kiro/steering/structure.md` is cut down to directories and key files, and `product.md` now covers both diagram types and the extension.

- Moved `find_insertion_index` from `sequence/util.py` to the new `sequence/insertion.py` (it now depends on `group` and `pages`, which import `util`) and dropped its unused `lines` parameter. Besides messages and notes it orders group boundaries from `group.group_boundary_positions` (header at the box top, each `else` at its separator, `end` at the box bottom), ignoring a group `end` past the current page (`pages.current_page_end`, which is also the fallback position). `group._group_box_rects` replaces `_count_group_boxes`. Covered by `tests/sequence/test_insertion.py`.

- `indentPuml` (`script.js`) now also indents on `alt`, `opt`, `loop` and `box`, closes on `end box`, and closes on a bare `end` only in sequence diagrams (in activity diagrams `end` is a stop marker). Keywords now match whole words (`elseif` was added to keep its branch indentation). The classification in `checkDiagramType` moved into the side-effect-free `detectDiagramType`, so `indentPuml` can use it without registering event listeners. Covered by `tests/e2e/test_js_logic.py`.

- Moved the Help modal out of `partials/activity_menus.html` into its own `partials/help_modal.html` (id `helpModal`, was `usageModal`), included only by `index.html`. The extension's webview has no Help button, so it no longer carries the modal. Styled by the new `static/css/help.css`. The walkthrough GIFs live in `static/help/`. Covered by `tests/e2e/test_help_modal.py`, which replaces the single help test in `test_ribbon.py`.

## [0.32.1] - 2026-11-23

### External

- Renamed the sequence-diagram note types H Note and R Note to Hexagonal and Rectangular.
- Message color now colors the message text as well as the arrow, and can be chosen when adding a message.
- When adding a sequence-diagram message, the ghost arrow now always points at the lifeline closest to the mouse, wherever the mouse is in the diagram, instead of only appearing within a few pixels of a lifeline. Clicking anywhere creates the message to that lifeline; above or below the lifelines, the message is placed at their top or bottom end.
- Sequence-diagram groups can now be split into branches: right-click a group's header → Add else, move the dashed line to where the new branch should start (before a message, or at the end of the group), click, and enter an optional label. Works for every group type and for groups with one or no messages.
- Deleting a sequence-diagram group that has `else` branches now also removes its `else` lines; previously they were left behind and the diagram failed to render.
- Fixed sequence-diagram group editing when a group contains a multi-line note whose text has a line like `end`, `else` or `loop ...`: the note text was read as diagram code, so deleting the group, hovering its end line and adding an else broke.
- Fixed the group label dialog after the server rejects a submit (for example a rename): pressing Submit again sent an "add group" request with stale data instead of retrying.

### Internal

- Added else branches to `sequence/group.py`: `add_else` inserts `else <label>` before one of the group's else slots (`_compute_else_slots`: own-level messages and the closing `end`), indented like the header, and raises `EditError("invalid_else_position")` otherwise. `get_group_positions` returns each group's `elseSlots`, and `/addSeqElse` (`beforeLineIndex`, `label`, `page`) applies it on the requested page. `delete_group` also removes the group's own `else` lines. The nesting walk shared by the end, else and slot finders is `_block_lines`, which skips note lines via `note_line_indexes` (moved to `util` from `pages.py`, which uses it too); `_find_group_line_index` skips them as well. Covered by `tests/sequence/test_sequence_else.py`.
- Added the add-else gesture to `sequence-group.js` (`startElseAddMode`, `computeElseSlotYs`, a snapping ghost line) and an "Add else" item in the group menu, shown when the group has else slots; `openGroupContextMenu` now takes the group's ordinal (`contextGroupOrdinal`). The group modal's add/rename boolean became `groupModalMode` (`add`/`rename`/`else`), reset only after a successful submit. Covered by `tests/e2e/test_sequence_else.py`.
- `checkIfMessageElement` no longer treats a group's else separator as a message: the separator is styled exactly like a black dashed message, so `isElseSeparator` tells them apart by geometry (it spans a group box's full width, from `groupBoxBounds`).
- Dependabot now uses the `uv` ecosystem instead of `pip`, so its PRs update `uv.lock` along with `pyproject.toml`; previously the stale lock was re-locked by the first `uv run` in CI and failed pre-commit. The test job runs `uv run --locked`, so a stale lock fails with a clear message instead of being silently rewritten.
- Renamed the participant context-menu item Box to Add Box.
- Message-add mode in `sequence-message.js` resolves its destination with the new `findClosestLifeline` (no tolerance) and `clampYToLifeline`, so the ghost arrow and the click agree. The hover/right-click hit test `findNearestLifeline` is renamed `findLifelineAt` and built on `findClosestLifeline`; `sequence-box.js` uses `findClosestLifeline` instead of its duplicate `findNearestParticipantByX`.

## [0.32.0] - 2026-11-12

### External

- Sequence diagrams split with `newpage` now show every page, in the web app and the VS Code panel. Page through them with the new previous/next buttons and "Page N / M" indicator in the diagram toolbar (shown only for multi-page diagrams). Every page is fully interactive, and moving the editor cursor onto a line of another page switches to that page. PNG export saves the page on screen (`diagram-page-N.png`).
- Renaming a sequence-diagram participant to a name containing spaces now works: the participant is given a short alias automatically (`participant "Space Room" as SpaceRoom`) and the messages, notes and activations referring to it follow. Renaming one that already has an alias changes only its label.
- Renaming a sequence-diagram participant to a name containing a dash (`web-server`) now works the same way as a name with spaces: it gets an automatic alias (`participant "web-server" as WebServer`) and its references follow. Previously the dashed name was written as a bare token, which PlantUML can misread as an arrow.
- Renaming a participant no longer rewrites text that merely mentions the old name, such as message text and note bodies; only real references are updated.
- Fixed interactive editing of a sequence-diagram participant whose label is broken over several lines (`participant "a\nb" as ab`): renaming and deleting it did nothing, "add participant left/right" inserted at the end of the file, and hovering it highlighted no editor line. Renaming another participant *to* a multi-line name now works too.
- The participant rename field now accepts multi-line names: Enter inserts a line break, saved as the `\n` escape PlantUML draws as a broken label (`participant "New\nName" as NewName`). Ctrl+Enter submits.
- Fixed adding a participant box around an implicitly-declared participant (one introduced by a message, with no `participant` line): it previously produced broken PlantUML with `end box` above `@startuml` and `box` before `@enduml`. The box gesture now reports a clear message asking you to declare the participant on its own line first.

### Internal

- Added `sequence/pages.py` for `newpage` diagrams: page boundaries (ignoring `newpage` inside notes), and `mask_other_pages`/`unmask`, which hide the other pages' body lines behind `'@@page-mask:N@@` comment sentinels so the existing element modules -- which match the Nth SVG element to the Nth puml line -- see only the current page while keeping global line numbers. Sequence routes that match against the SVG apply it via `_page_view` when the request carries `page`. `/render` and `/renderPNG` accept `page` (rendered with PlantUML's `-pipeimageindex`) and `/render` returns `X-PlantUML-Page-Count`, exposed to the webview through CORS. `/getSequencePositions` also returns `pageBoundaries`. `find_insertion_index` now inserts at the end of the current page rather than before `@enduml`, and `delete_participant` finds the messages to cascade from the source text so it covers every page. Covered by `tests/sequence/test_newpage.py` and `tests/e2e/test_sequence_newpage.py`.
- `Participant.from_svg` now reads a header's label via the new `classes.participant_label`, which walks every `<text>` sibling of the rect rather than only the first, so a broken label no longer comes back as just its first line and matches its declaration again. Comparison goes through `display_names_match`, since the SVG does not record which break escape produced a break. Covered by `tests/sequence/test_participant_multiline_name.py`.
- Added `sequence/rename.py`, which owns participant renaming as pure puml surgery: the three declaration cases, PascalCase alias generation with sanitizing and collision suffixes, and token-aware reference rewriting. A participant with no declaration to rewrite gets one inserted at its first use, and `_normalize_incoming_name` folds a real newline into the literal `\n` escape (each line trimmed, its whitespace collapsed) rather than splitting the declaration. `participant.edit_participant_name` is now just the click-resolution adapter. Covered by `tests/sequence/test_participant_rename_alias.py`, `test_participant_rename_references.py` and `TestRenameParticipant`.
- `rename._needs_alias` now also flags `-`, so a dashed name takes the existing generated-alias path (Case 3), and `_pascal_case` splits words on dashes as well as whitespace (`web-server` -> `WebServer`). No new code path; covered by dash cases in `test_participant_rename_alias.py` and `TestRenameParticipant`.
- Modelled participant declarations in `sequence/classes.py`: `ParticipantDeclaration` and `parse_participant_declaration` split a declaration into displayed name, alias and trailing modifiers, which `PARTICIPANT_DECLARATION_RE` previously discarded. Only the `participant` keyword is parsed; the others are not clickable, and parsing them let an `actor "Alice" as A` claim the line of a separate `participant Alice`. `Participant` gained `alias` and `reference_name`.
- Fixed the displayed-name/alias mismatch in `message.add_message`, `activation.add_activation`/`delete_activation`, `note.add_note` and `participant.delete_participant`: naming a participant by its displayed name emitted the invalid `Space Room -> Bob` for `participant "Space Room" as SpaceRoom`, and left its notes behind on delete. They now use the reference name; the routes still receive displayed names and resolve them server-side, so no frontend change. Covered by `tests/sequence/test_aliased_participant_operations.py`.
- Fixed `extract_participant_rect` in the participant tests, which picked the first `<rect>` regardless of type and so returned an activation bar instead of a participant header.
- Replaced the inline `onclick` attributes on the sequence group/note/box modal submit buttons (`sequence_menus.html`) and the version badge (`index.html`) with JavaScript-attached listeners wired in their existing once-run setup (`groupOperationEventListeners`/`noteOperationEventListeners`/`boxEventListeners`/`buttonEventListeners`), matching how the message and participant submit buttons were already bound. No behavior change in the browser; inline event handlers are refused under a strict Content-Security-Policy (e.g. a webview), where these buttons silently did nothing. Added `tests/e2e/test_sequence_submit_buttons.py`.
- Rewrote `Diagram._assign_participant_indexes` (`sequence/classes.py`) to map each participant to its declaration line by displayed name (quoted or bare, via the new `PARTICIPANT_DECLARATION_RE`/`parse_participant_declaration`) rather than by position. Implicitly-introduced participants correctly keep index `-1` ("no declaration line") instead of shifting every later participant onto the wrong line, and `add_box` now rejects a negative index rather than letting Python's negative indexing invert the box. Added `tests/sequence/test_participant_indexes.py` and implicit-participant cases in `tests/sequence/test_box.py`.
- Moved the app version to three components: `__about__.py` is now `0.31.0`, matching the extension. `scripts/check_app_versions.py` now requires `__about__.py`, `plantuml-extension/package.json` and both version fields of `plantuml-extension/package-lock.json` to carry the same `X.Y.Z`, and names any file out of step; the extension's patch number is no longer free. The extension's runtime check (`EXPECTED_BACKEND_VERSION` in `src/sidecar.js`) is now the extension's full version, compared exactly against `/health`. Covered by `tests/scripts/test_check_app_versions.py` and `test/sidecar.test.js`.
- Added `scripts/bump_version.py patch|minor|major`, run when releasing: it bumps every version file one step and turns `[Unreleased]` in `CHANGELOG.md` into `[X.Y.Z] - <date>` (the extension changelog too, if its `[Unreleased]` has entries). It refuses, writing nothing, when there is nothing to release or the version files disagree. Covered by `tests/scripts/test_bump_version.py`.
- Added the Release workflow (`.github/workflows/release.yml`): when a commit changing the version reaches `main`, it builds the `.vsix` with `scripts/build_release.sh`, tags the commit `vX.Y.Z` and creates a GitHub Release with the `.vsix` and the version's `CHANGELOG.md` section as notes. It refuses when `vX.Y.Z` already exists on another commit, so one version number can never name two different builds. `build_release.sh` no longer tags; it only builds, and copies to a destination if given one.
- Moved the README's Development section into `CONTRIBUTING.md` as contributor instructions: development setup, running the tests, a checklist to follow before opening a pull request (documentation, changelog entries, staging) and how to release (`bump_version.py`, `build_release.sh` and the `vX.Y.Z` tag). The README links to it, and the pre-commit-checklist skill refers to it instead of repeating it, keeping only the agent-specific steering-file updates.

- Removed leftover module-level debug prints from `shared/puml_encoder.py`.
- Added `src/plantuml_gui/serve.py`, an alternative entry point that runs the Flask app on an ephemeral port and announces it as `PLANTUML_GUI_PORT=<n>` on stdout, with optional `PLANTUML_GUI_TOKEN` auth, permissive CORS, and a `PLANTUML_GUI_JAR_OVERRIDE` applied after `render.py`'s `load_dotenv`. Unlike `python -m plantuml_gui` (fixed port 5000, reloader), it is safe to run as a managed child process. Covered by `tests/shared/test_serve.py`.
- Pinned the `Python application` CI job to `ubuntu-24.04`: `ubuntu-latest` moved to 26.04, where Playwright 1.60 cannot install Chromium, so every test run failed before starting.
- Pinned the `pre-commit` CI job to Python 3.13: it used the runner's default, which became 3.15, where `lxml` has no wheel and fails to build, so the local hooks (`uv run ...`) failed before checking anything.

## [0.31] - 2026-07-22

### External

- Added a collapse/expand toggle for the code editor pane to give the diagram more width: click the chevron on the pane divider, or drag the divider past the minimum width, to collapse the editor to a thin strip; expand it back the same way. Editor content and state are preserved while collapsed.
- Added participant boxes for sequence diagrams: right-click a participant → Box, then hover and click another participant to wrap the range in a box. Boxes support nesting, and can be edited (title, background color) or deleted (unwraps, keeping participants) via right-click.
- Added a choice of note type (Note, H Note, R Note) when adding a sequence-diagram note, and support for changing the type when editing an existing note.
- Added color editing for sequence-diagram messages and notes (preset palette or none) via their Edit modals.
- Added bidirectional hover highlighting for sequence diagrams: hovering a message, participant, note, group block, or participant box highlights the matching editor line(s), and vice versa.
- Added editor-to-diagram hover highlighting for activity diagrams, matching the sequence diagram behavior, for all element types.
- Added a visible Import button in the code toolbar to load a `.puml`/`.txt` file into the editor.
- Improved downloaded PNG diagram quality (higher resolution export).

### Internal

- Verified the collapse/expand toggle's hover state (`.divider-toggle:hover`, added with the toggle button itself) and the default-width fallback when collapsing before ever dragging the divider: `collapse()` reads the pane's actual rendered width via `getBoundingClientRect()` rather than its (possibly still-unset) inline `style.width`, so a fresh page load's CSS-driven 40% default is captured and restored correctly. Kept the divider's `cursor: col-resize` in the collapsed state as-is, since dragging the collapsed divider is still a valid way to expand the pane (not disabled). Added `test_divider_toggle_before_any_drag_restores_default_split` to `tests/e2e/test_ribbon.py`.
- Verified and regression-tested the divider's drag behavior while the code editor pane is collapsed: a small drag that never crosses back past the collapse threshold leaves the pane collapsed with no intermediate jump, and rapidly oscillating across the threshold during a single drag ends in whichever state matches the final cursor position without corrupting the remembered expanded width used by a later drag-out. No behavior change; drag-to-collapse/expand was already the intended two-way interaction, so dragging is not separately disabled while collapsed. Added `test_divider_small_drag_while_collapsed_stays_collapsed` and `test_divider_drag_oscillating_across_threshold_ends_in_correct_state` to `tests/e2e/test_ribbon.py`.
- Fixed the collapsed code editor pane showing stray slivers of the code toolbar and Ace editor content (gutter line numbers, buttons) bleeding through the thin 24px strip: hiding them via `visibility: hidden` didn't work because Ace's renderer sets an inline `visibility: visible` style on `#editor` that always overrides a class-based CSS rule, so `.left-pane.collapsed .code-toolbar`/`#editor` now use `opacity: 0` plus `pointer-events: none` instead, which Ace doesn't touch. The Ace instance stays mounted and interactive once expanded again. Added `test_collapsed_pane_hides_editor_content_but_preserves_ace_state` to `tests/e2e/test_ribbon.py`, asserting the toolbar/editor opacity while collapsed and that editor content and cursor position survive a collapse/expand round-trip.
- Added inert markup and base styling for a collapse/expand toggle button on the pane divider (`#divider-toggle` inside `.divider`, `src/plantuml_gui/templates/index.html`), styled via a new `.divider-toggle` rule in `layout.css`. The button is not yet wired to any behavior; it lands ahead of the collapsible code editor pane feature. Added `test_divider_toggle_visible` to `tests/e2e/test_ribbon.py`.
- Fixed the sequence note mouse-out handler in `sequence-operations.js` restoring an uncaptured fill during add-mode gestures. `attachNoteShapeHandlers`' `mouseover` returns early while `isSequenceAddMode()` is true (so `notecolor` stays `""`), but `mouseout` had no matching guard and ran `setAttribute('fill', "")`, blanking the paint attribute (rendered black). Added the same `isSequenceAddMode()` early-return to `mouseout` so the two handlers are symmetric. Added `tests/e2e/test_sequence_note_group_hover.py`, a JS-logic probe that wires a real rnote through `setupNoteHandlers` and asserts hover leaves the fill untouched (and unblanked) in group add mode while still highlighting/restoring in normal mode.
- Added a render-generation token to guard against stale renders (`script.js`): `renderPlantUml` stamps each render with an incrementing `renderId` (`renderGeneration`) passed to `setHandlersForActivityDiagram`/`setHandlersForSequenceDiagram`, which drop their result if a newer render has since started. The sequence handler re-checks the generation after its *second* async hop (`fetchSequencePositions`), not just after the SVG fetch, and `fetchSequencePositions` now *returns* the position tables (participants/messages/notes/groups/boxes) instead of assigning the shared globals itself — so a stale render whose fetch resolves late can't overwrite the current diagram's positions before the guard runs. Regression covered by `tests/e2e/test_render_race.py`.
- Replaced the boolean `toggleLoadingOverlay` with reference-counted `showLoadingOverlay`/`hideLoadingOverlay` (`loadingOverlayCount`, clamped at 0 so an extra hide can't drive it negative). `renderPlantUml` shows on start; both diagram handlers hide on every completion, bail, and `.catch` path, so overlapping renders keep the overlay balanced and an error can't leak the count and wedge it visible.
- Guarded `addActivityEventListeners`/`addSequenceEventListeners` (`script.js`) with one-time `activityListenersAttached`/`sequenceListenersAttached` flags. `checkDiagramType` calls these on every render, but they only wire static (non-SVG) elements — context-menu items, toolbar buttons, and the document-level menu-dismiss click — so re-registering stacked duplicate handlers. They now attach once; per-render SVG element handlers remain in `setHandlersFor*Diagram`.
- Added color editing for sequence messages and notes across the stack. Backend: a shared `resolve_color` helper in `sequence/util.py` (None = keep existing, `""`/`"none"` = clear, else set; leading `#` stripped to match the palette option values) used by both `note.edit_note` and `message.edit_message_text`. `note.py` gained `_NOTE_COLOR_RE`/`_split_prefix_color`/`_note_color_from_line` (the color token is the trailing `#token` before `": "`, requiring a leading space so a `#` inside a participant name is not read as a color), and `get_note_text_and_type` now also returns the color. `message.py` gained `_ARROW_RE`/`_arrow_color_from_line`/`_apply_arrow_color`/`_set_arrow_color` (color inserted after the arrow's first dash, PlantUML's canonical placement), and a `_clicked_message_line` resolver shared by `get_message_text`/`get_message_color`/`get_message_label` (the last resolves once for the `/getMessageText` route, mirroring `get_note_text_and_type`). Routes `getMessageText`/`editMessageText`/`getSeqNoteText`/`editSeqNote` carry the `color` field. Frontend: a reusable `setColorSelect` helper and a Color `<select>` (Box palette) added to `seq-note-modalForm` and `participant-modalForm`, shown only in edit mode. The palette's option list is defined once as a `color_select(select_id)` Jinja macro in `sequence_menus.html` and reused by all three edit modals (box/note/message) so the colors live in a single place. `setColorSelect` matches palette options case-insensitively (so `#red` selects the canonical `Red`) and preserves a color that is not in the preset palette by injecting it as a temporary option (removed/replaced on the next open), and the Box edit handler now calls `setColorSelect` instead of its own inline fallback so all three modals share the behavior.
- Fixed `Diagram._assign_message_indexes`' `is_message_line` (`sequence/classes.py`) not recognizing colored message arrows: it detected messages by the literal `->` substring, but a colored arrow renders as `-[#color]>`. It now strips `[#color]` tokens before the check, so message-to-line index mapping stays correct once messages are colored (this was the root cause of colors landing on the wrong message).
- Tidied the participant-box code after review: moved the shared participant geometry (`participant_header_bounds`, `rect_encloses`) into `sequence/classes.py` (public) so `box.py` and `util.py` depend on the shared data module instead of `util.py` reaching into a `box.py` private; extracted `_resolve_box_line` to remove the duplicated "clicked box → header line" resolution across `get_box_label`/`edit_box`/`delete_box`; fixed `_parse_box_header` mistaking a `#` inside the title (e.g. `box "C#"`) for a color token by searching for the color only outside the quoted title; and split the growing `backgroundContextMenu` into `toggleLifelineMenuItems`/`toggleActivationDeleteItem`/`toggleBoxMenuItems` helpers.
- Updated the Help (`?`) toolbar button's Usage modal text to describe both activity and sequence diagram usage instead of only activity diagrams; added a Sequence Diagram Documentation link alongside the existing Activity Diagram one, moved the documentation links above the support contact with a divider between them, and removed the redundant footer Close button (the modal header's `×` already closes it).
- Hardened the real-click sequence note-menu e2e tests (`tests/e2e/test_sequence_note_menu.py`) against a re-render race that failed only on the very first sequence test (cold PlantUML JAR, slow first render). `_right_click_lifeline` now derives the click point from the rendered participant boxes' `getBoundingClientRect()` (true on-screen position, with the panzoom CSS transform baked in) instead of `svg.getScreenCTM()` math over possibly-stale backend positions, mirroring `_right_click_note`. `_right_click_until_menu` now recomputes coordinates each attempt and treats a `None` result (target not present because the svg is mid-re-render) as a retryable miss rather than throwing, and `_open_sequence_demo` waits for `networkidle` (and re-confirms the lifelines) after switching diagrams so the burst of background render/positions requests — including the activity diagram being replaced still finishing its calls — drains before the first interaction.
- Added `sequence/box.py` and `sequence-box.js` implementing participant boxes. `is_box_rect` identifies a box's `<rect>` by the shared participant-header style (`stroke:#181818;stroke-width:0.5;`) minus rounded corners, plus a solid fill, and — crucially — geometric enclosure of at least one participant header, which is what disambiguates it from an rnote (identical style/fill). `add_box` wraps a contiguous participant range and calls `_needs_teoz_or_raise` to classify the range against existing boxes (disjoint → no pragma, one-contains-the-other → insert `!pragma teoz true` once, partial overlap → `ValueError`); `delete_box`/`index_of_clicked_box` mirror the group ordinal-by-document-order approach with a depth-aware `end box` scan. Routes `/addBox` (400 on crossing) and `/deleteSeqBox`, plus a `boxes` table in `get_sequence_positions`. Frontend `sequence-box.js` owns a horizontal ghost rect and the two-step gesture (mirroring `sequence-group.js` but over participant center-x); `setupBoxHandlers` (`sequence-operations.js`) attaches the delete context menu and hover highlighting via `checkIfBoxRect` (the JS mirror of `is_box_rect`). Editing a box is supported via `get_box_label`/`edit_box` (`/getSeqBoxLabel`, `/editSeqBox`) and the `#seq-box-modalForm` modal (title input + a native color `<select>` whose options are tinted via `background-color`); `_parse_box_header`/`_box_header` round-trip the title (HTML-escape) and color (`#`-prefix) so the add flow stays bare while edits can set both. The box rect has no context-menu handler of its own (it covers the lifeline area and would hijack the lifeline right-click); instead `backgroundContextMenu` hit-tests recorded box bounds via `findEnclosingBox` (innermost wins for nested boxes) and shows Edit Box / Delete Box in the lifeline (`#sequence-menu`) menu — alongside the lifeline actions when over a lifeline, or alone when the click is inside a box off a lifeline. The clicked box is tracked in `contextBoxRect`. `setupNoteHandlers` skips box rects (via the JS `checkIfBoxRect`) so a box is never treated as an rnote.
- Refactored the sequence note lookup helpers (`sequence/note.py`) to remove duplicated "resolve clicked note → puml line" logic that had drifted: `get_note_text` was missing the not-found guard `get_note_type` already had, so an unmatched note silently returned the diagram's last line as text instead of empty. Extracted `_resolve_note_line` (single SVG parse + one place for the `-1`/not-found case) and pure `_note_text_from_line`/`_note_type_from_line` extractors; the public `get_note_text`/`get_note_type` signatures are unchanged. Added `get_note_text_and_type` so the `/getSeqNoteText` route resolves the note once instead of parsing the SVG twice per request. Also listed `tests/e2e/test_sequence_note_menu.py` in `structure.md` (it had been added but not documented).
- Fixed `is_participant_rect` (`sequence/classes.py`) and `checkIfParticipant` (`sequence-operations.js`) matching rnote's `<rect>` as a participant header: both only checked the `stroke-width:0.5` style string, which rnote shares, but participant headers are always rendered with `rx`/`ry` (rounded corners) and rnote never is. Without this, `Diagram.from_svg`/`setupParticipantHandlers` could add a phantom participant (using the note's text as its name) or attach the participant right-click/rename menu to an rnote instead of the note menu. Verified the exact PlantUML layout conditions that make the phantom coincidentally collide with a real participant's `cx` and hide the bug in some cases; regression tests use note text short enough to avoid that coincidence. Added `TestParticipantParsingIgnoresRnote` (Python) and a `checkIfParticipant` regression case (JS, real DOM) covering this.
- Added a Note/H Note/R Note radio selector to `seq-note-modalForm` (`sequence_menus.html`), shown only in Edit mode (the Add flow's type is already chosen via the earlier type submenu, so the selector stays hidden - same `display:none`/`block` toggling already used for the second-participant field). `getModalNoteType()`/`setModalNoteType()` (`sequence-operations.js`) read/preselect the checked radio; `submitNote()` reads it as the source of truth for `noteType` in both modes (in Add mode it's preselected but hidden, from the type submenu's `selectedNoteType`; in Edit mode it's preselected and visible, from `/getSeqNoteText`'s `noteType`).
- Rewrote `setupNoteHandlers` (`sequence-operations.js`) to attach right-click/hover/highlight behavior to hnote and rnote shapes, not just plain notes: added `classifyNoteShape`/`isNoteCandidate` JS equivalents of the Python functions from earlier tasks (tag + shape structure + `stroke-width:0.5`, never fill color), replacing the old `#FEFFDD`-fill-and-`<path>`-only loop. This was a real, separate gap from the backend detection work in earlier tasks - the frontend interaction layer had never been updated, so hnote/rnote notes had no right-click menu, hover highlight, or editor-to-diagram highlighting after being created, even though they were already creatable. Also fixed the same `#FEFFDD`-only assumption in the note-text `pointer-events` exclusion (both in `setupNoteHandlers` and `checkIfMessageElement`), which prevented right-clicks near hnote/rnote text from reaching the shape underneath.
- Updated three existing hover-highlight e2e test fixtures (`test_sequence_hover_highlight.py`) that constructed synthetic `<path>` elements with fill `#FEFFDD` but no real `d`/`style` attributes, relying on the old color-only detection; they now use geometrically valid note-shape data (6-point body path, 4-point fold-corner path, `stroke-width:0.5`) so they exercise the same shape-based detection as production code.
- Extended note editing to detect and expose the current note type (`sequence/note.py`: `get_note_type`, `edit_note` gained an optional `note_type` parameter). `/getSeqNoteText` now also returns `noteType` (detected from the clicked note, falling back to `"note"`); `/editSeqNote` accepts an optional `noteType` that rewrites the note's keyword while preserving its placement clause and any `#color` token, or leaves the keyword unchanged if omitted/unrecognized (existing text-only edit behavior).
- Root cause of the placement-menu regression above: `seq-note-type-menu`'s click handler showed `seq-note-placement-menu` but did not call `e.stopPropagation()`, so the click bubbled to `document`, where Bootstrap 4's dropdown module treats any click as "close open dropdown-menus" (it does not distinguish our manually-shown `.dropdown-menu` elements from ones it manages itself) and hid the placement menu immediately after this code showed it. `seq-addNote`'s handler already had `stopPropagation()` for the same reason; the group type-submenu (`seq-group-type-menu`) never needed it because it transitions straight into ghost-drag mode instead of showing a second `.dropdown-menu`, so it was never exposed to this interaction. Added 2 real-mouse-click e2e tests (`TestSequenceNoteTypeMenuRealClicks` in `test_sequence_note_menu.py`) using Playwright's `page.mouse.click`/`page.click` (not `dispatchEvent`) via a real "Sequence Demo" flow, since `dispatchEvent`-based tests do not bubble to `document` the same way and had missed this regression entirely.
- Wired `selectedNoteType` (from the new type submenu) into the note create request (`sequence-operations.js`: `submitNote()` now sends `noteType: selectedNoteType` to `/addNote`), completing the end-to-end flow from Task 5's menu through Task 4's backend parameterization. H Note and R Note are now genuinely creatable through the UI, not just detectable/creatable via direct API calls. 4 new integration e2e tests in `tests/e2e/test_sequence_note_menu.py` drive the full click sequence (type menu → placement menu → text modal → submit) against the live server and assert on the resulting PlantUML text for each type, plus a reset-after-create check.
- Added the "Add Note" type submenu to the sequence context menu (`seq-note-type-menu` in `sequence_menus.html`, wired in `sequence-operations.js`): clicking "Add Note" now replaces the context menu in place with a Note/H Note/R Note choice, which itself replaces in place with the existing placement menu, mirroring the "Add Group" type-submenu pattern. Stores the choice in `selectedNoteType`, reset to "note" by `cancelNoteAddMode()`. Frontend-only so far - `selectedNoteType` is not yet sent to the backend, so all notes created through the UI are still plain notes regardless of which type is picked; wiring it into the create request is the next step.
- Parameterized sequence note creation with `note_type` (`sequence/note.py`: `add_note`, `_build_note_line`, `_normalize_note_type`; `/addNote` route gained an optional `noteType` request field). All four placement forms and the message-attached shortcut now emit `note`/`hnote`/`rnote` uniformly based on the requested type, defaulting to `note` for a missing or unrecognized value (defensive, since the value comes from the client). Backend-only - the frontend does not yet send `noteType`, so all existing UI flows are unaffected and continue to create plain notes.
- Replaced fill-color-based note detection with shape-based detection in the backend (`sequence/util.py`: `iter_note_shapes`, `_is_note_candidate`; `sequence/note.py`: `index_of_clicked_note`, `_shapes_match`). `extract_note_positions` and `index_of_clicked_note` now identify note/hnote/rnote candidates by tag + shape signature + `stroke-width:0.5`, excluding look-alikes that share a tag or fill with notes (participant header rects via `rx`/`ry`, activation bars and group borders/tabs via `stroke-width`, message arrowheads via point count). This removes the dependency on the literal `#FEFFDD` note fill color in backend detection, ahead of a future note-color-editing feature. The frontend's hover-highlight matching (`sequence-operations.js`) still relies on `#FEFFDD` and is unchanged - only backend Python detection was touched.
- Generalized sequence-diagram note line matching (`sequence/util.py`: `note_line_keyword`, `is_note_line`) to recognize `note`, `hnote`, and `rnote` prefixes uniformly, with an optional `#color` token, instead of only the literal `"note "` prefix. Applied to `_find_note_line_index` and the participant cascade-delete note check in `participant.py`. Not yet wired into SVG-side detection (`extract_note_positions`) - that's the next step.
- Added `classify_note_shape` (`sequence/util.py`): identifies a sequence-diagram note's PlantUML type (`note`/`hnote`/`rnote`) from its SVG shape structure (path/polygon/rect and point count) instead of fill color, laying the groundwork for note-type support without breaking once note colors become user-customizable. Not yet wired into note detection/creation.
- Fixed off-by-one bug in `_nth_ellipse_row` (`activity/positions.py`): `lines[index - 1]` at index 0 wrapped to the last line in Python, silently skipping a `start` on the first line whenever the last line began with "note"; guarded with `index > 0`
- Fixed race condition in `setHandlersForActivityDiagram` (`activity.js`): `fetchActivityPositions` was called without `await`, so the loading overlay could disappear before `activityRowMap` was populated, causing editor-to-diagram hover highlighting to silently do nothing until the fetch completed
- Fixed `test_second_bar_uses_refreshed_message_positions` becoming flaky on slow CI: replaced fixed `wait_for_timeout` calls with `wait_for_function` conditions that wait until `messagePositions` is populated and the puml is updated, matching the approach already used in `TestDeleteActivationFlow`
- Fixed sequence group-box counting mismatch between backend and frontend (`sequence-operations.js`): `get_group_positions` counts only real boxes (those following their `#EEEEEE` tab path, via `_count_group_boxes`), but `setupGroupHandlers` and `highlightSequenceForRow` still advanced their ordinal on every `fill="none"` rect, so PlantUML's invisible layout rect could shift the ordinal and highlight the wrong group; both frontend counters now apply the same tab-pairing rule
- Refactored sequence editor-to-diagram highlighting to the activity diagram pattern (`sequence-operations.js`): the `setup*Handlers` render walk now registers each element into a `sequenceRowMap` (editor row -> elements) via `registerSequenceRow`, and `highlightSequenceForRow` is a map lookup instead of re-walking the whole SVG and re-deriving each element's ordinal on every hover; removes the duplicated ordinal logic that caused the group-count mismatch and matches `highlightActivityForRow`
- Extracted the shared editor-to-diagram hover-highlight core into `static/hover-highlight.js` (pure functions `registerHoverRow`/`highlightHoverRow`/`clearHoverHighlight`/`findActiveHighlight` over a passed-in row map and active list, plus `attributeHighlight`/`stylePropertyHighlight` style factories); both `activity.js` and `sequence-operations.js` now build on it instead of each maintaining its own row-map machinery
- Moved the editor-side hover/cursor dispatch into `hover-highlight.js` (`initEditorHoverHighlighting`, `highlightEditorRow`, `resetEditorHighlight`, `lastEditorHoverRow`), so the mousemove, mouseleave and cursor-change paths share one dispatcher; `script.js` now just calls `initEditorHoverHighlighting(editor)`. Removed the now-redundant `resetActivityHighlight()` from activity's diagram-side element mouseover (the editor mouseleave handler clears the lingering highlight), so both diagram types clear it the same way
- Deduplicated the five hover position-fetchers (participant, message, note, group, activity) behind a shared `fetchDiagramData(endpoint)` helper in `hover-highlight.js` that posts the current puml + SVG and returns the parsed JSON (or null); standardized their error handling to silently disable hover highlighting for that render on failure, where previously `extractLifelinePositions` alone surfaced an error dialog
- Activity diagram-to-editor hover highlighting now reads the cached per-render positions (an element→rows map built in `buildActivityRowMap`, marked via `markEditorForElement`) instead of a per-hover backend fetch; removed the ten `processXLine` functions and their per-hover `getXLine` requests, so hovering a diagram element marks the editor line synchronously, matching how sequence diagrams already work. The `getXLine` activity routes are now unused by the frontend.
- Removed the ten now-unused activity `getXLine` routes (`/getActivityLine`, `/getIfLine`, `/getEllipseLine`, `/getTitleLine`, `/getNoteLine`, `/getGroupLine`, `/getMergeLine`, `/getWhileLine`, `/getConnectorLine`, `/getArrowLine`) and their tests, plus the three orphaned functions `get_note_line`/`get_group_line`/`get_arrow_line` and now-unused imports. The shared line-finders they used stay (still used by `positions.py` and the edit/delete operations).
- Consolidated the four per-render sequence position endpoints (`/getParticipantPositions`, `/getMessagePositions`, `/getSeqNotePositions`, `/getSeqGroupPositions`) into a single `/getSequencePositions` (new `sequence/positions.py` aggregator), matching the activity diagram's one-fetch-per-render pattern; a render now costs one round-trip with one puml+SVG payload instead of four serialized requests each re-sending the payload. The frontend's four fetchers are replaced by one `fetchSequencePositions`; each element type's sub-table keeps its own shape since sequence elements are matched spatially, so the data model is unchanged.
- Fixed the activity ellipse diagram-side hover writing `fill` as `'#818181 '` (trailing space) in `activity.js`: the editor→diagram `ELLIPSE_HIGHLIGHT` applies the space-free `'#818181'`, so during a simultaneous editor+diagram hover the `apply` guard (`old === value`) failed to match, captured the spaced value as the "original", and restored it — the trailing space is removed so both directions use the identical value

## [0.30] - 2026-07-03

### External

- Added group blocks for sequence diagrams (group, alt, opt, loop) with visual two-click range selection
- Added rename and delete for sequence group blocks (delete unwraps the block, keeping its contents)
- Added activation bars for sequence diagrams with visual ghost-bar preview (supports nested activations)
- Added delete activation bar
- Added notes for sequence diagrams with placement options (over, left of, right of, spanning participants)
- Added edit and delete for sequence messages via right-click context menu
- Added visual hover-based "Add Message" interaction with ghost arrow preview and arrow style choice (solid/dashed)
- Added self-message support (send message to same participant)
- Deleting a participant now also deletes any notes referencing that participant
- Fixed note placement incorrectly attaching to a message when clicking outside its horizontal span
- Fixed note near a self-message incorrectly using message-attached syntax

### Internal

- Added /getActivityPositions backend endpoint (activity/positions.py) returning, per element type, the puml rows owned by each element in SVG document order; reuses the existing per-type line finders and counts elements with the same rules as the per-element get*Line routes so frontend registration order matches by ordinal
- Added activityHoverTargets registration in the setHandlersForSvg walk plus buildActivityRowMap/highlightActivityForRow/resetActivityHighlight (activity.js) to resolve editor rows to diagram elements client-side; replaces the old text-matching highlightActivity/resetHighlight/colorqueue mechanism (which only handled plain activity boxes and mismatched on duplicate text)
- Fixed _activity_indices reserving a phantom index slot for a repeat block's backward box even when no backward line exists, which shifted the element-to-line mapping of every activity after the block
- Removed a leftover resetHighlight call from the sequence participant mouseover handler that could corrupt participant fills restored from the editor-highlight bookkeeping
- Added /getSeqNotePositions and /getSeqGroupPositions backend endpoints (get_note_positions, get_group_positions) providing note/group line-index tables for hover highlighting, mirroring the existing /getMessagePositions and /getParticipantPositions pattern
- Added highlightSequenceForRow/resetSequenceHighlight (sequence-operations.js) to resolve editor-row hover/cursor changes to diagram elements client-side, plus the sequenceHighlighted bookkeeping so it can coexist with diagram-side hover highlighting without clobbering restored styles
- Fixed get_group_positions double-counting group boxes when PlantUML's rendering environment causes its invisible per-group layout rect to also carry a literal fill="none" attribute; now pairs each box with its preceding keyword-tab path instead of counting all fill="none" rects
- Added backend logic for sequence group blocks (add_group) wrapping a message range in group/alt/opt/loop...end syntax
- Added /addGroup backend endpoint for sequence group blocks
- Added backend logic for sequence group rename and delete (index_of_clicked_group, get_group_label, rename_group, delete_group); delete unwraps a block by removing only its header and matching `end` line, tracking nesting depth to find the block's own closer
- Added /getSeqGroupLabel, /renameSeqGroup, /deleteSeqGroup backend endpoints for sequence groups (named with a Seq prefix to avoid colliding with the activity diagram's /getGroupLabel-style routes)
- Group context menu only responds to right-clicks on the keyword tab or its header text, not the rest of the box, so messages/notes inside a group keep their own context menus
- Added backend logic and endpoints for sequence group blocks: /addGroup, /getSeqGroupLabel, /renameSeqGroup, /deleteSeqGroup (Seq prefix avoids collision with activity diagram routes)
- Group delete unwraps a block by removing its header and matching `end` line, tracking nesting depth
- Group context menu only responds to right-clicks on the keyword tab or header text, preserving inner element context menus
- Fixed group keyword/label text (bold, font-size 13) being misclassified as message text by checkIfMessageElement
- Fixed seq-group-menu not being hidden by the outside-click handler in addSequenceEventListeners
- Added backend logic and endpoints for activation bars: /addActivation, /getMessagePositions, /deleteActivation
- Activation delete uses stack-paired nesting-aware matching
- Made sequence diagram parsing ignore activation-bar rects so message/participant parsing keeps working
- Cache-busting hash now covers all static JS files, not just script.js
- Added backend logic and endpoints for sequence notes: /addNote, /getSeqNoteText, /editSeqNote, /deleteSeqNote
- Added backend logic and endpoints for sequence messages: edit_message_text, delete_message
- Add message uses y-based insertion to place new messages between existing ones based on click position
- Added /getParticipantPositions endpoint for lifeline position and name extraction
- Fixed reflected XSS in sequence routes by returning `jsonify` instead of raw strings
- Fixed stored XSS in `edit_participant_name` by escaping user input with `html.escape` before writing to puml

## [0.29] - 2026-06-18

### External

- New toolbar interface with zoom in/out/reset controls and resizable divider between code and diagram panes
- Added delete participant for sequence diagrams (right-click on participant, cascade deletes messages)
- Added directional add participant (left/right) from participant context menu
- Added rename participant from participant context menu
- Added divider between add and delete commands in participant context menu
- Fixed undo crash when undoing to first history entry
- Fixed Save button to save content to file
- Made generated PNG copyable
- Added Version History modal showing release notes

### Internal

- Updated README screenshot
- Refactored sequence diagram participant identification to use SVG element matching (same pattern as activity diagrams) instead of coordinate proximity
- Fixed participant number generation to ignore occurrences in comments, notes, and messages
- Restructured HTML layout to ribbon UI shell (global bar + split panes)
- Split styles.css into modular CSS files under static/css/
- Added CSS design tokens for ribbon UI theming
- Updated project URLs to point to official repository (#93)
- Updated author and contact emails (#93)
- Added comments for AbortError handling (#83)

## [0.28] - 2025-08-18

### External

- Added Load and Save buttons
- Added resizable panes with realigning button groups
- Added sequence diagram support with participants and messages

### Internal

- Added diagram type detection function with configurable skip blocks
- Fixed issue where sequence diagram was wrongly identified

## [0.27] - 2025-04-08

### External

- Updated PlantUML syntax highlighter
- Added mailto hyperlink in usage tab
- Fixed error where indentation level went negative

### Internal

- Identifier in plantuml.js (#45)
- Updated scorecard workflow trigger
- Updated upload-action to v4

## [0.26] - 2025-02-04

### External

- Added hashed cache busting for static assets

### Internal

- Resolved #31
- Resolved #33

## [0.25] - 2024-12-04

### External

- Initial versioned release
- Interactive PlantUML activity diagram editing
- Real-time diagram preview
- Diagram sharing via URL
- Context menu on right-click
- Double-click to edit text
- Pan and zoom support
- Line highlighting on hover/click

### Internal
