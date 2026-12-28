# Routes

All routes are organized into Blueprints: `shared_bp` (in `shared/routes.py`) for general/render/encode routes, `sequence_bp` (in `sequence/routes.py`) for sequence diagram routes, and `activity_bp` (in `activity/routes.py`) for activity diagram routes. All are mounted at `/`. Unless stated otherwise, every route accepts `Content-Type: application/json` and returns plain text (the modified puml). Routes returning JSON are noted.

## General

- **GET /** — Serves `index.html`. No input. Returns HTML.
- **GET /changelog** — No input. Returns: JSON array of version objects with `version`, `date`, and `entries` (list of strings). Only includes External changelog entries.

## Render

- **POST /render** — Input: `plantuml`, optional `page` (0-based, clamped; default 0). Returns: SVG string of that page, with an `X-PlantUML-Page-Count` header giving the number of pages the diagram's `newpage` lines split it into.
- **POST /renderPNG** — Input: `plantuml`, optional `page` (as for `/render`). Returns: PNG file download (`image/png`) of that page.

## Encode / Decode

- **POST /encode** — Input: `plantuml`. Returns: URL-encoded string.
- **POST /decode** — Input: `hash`. Returns: decoded puml text.

## Activity

- **POST /editText** — Input: `plantuml`, `svg`, `newname`, `svgelement`. Returns: modified puml.
- **POST /getText** — Input: `svg`, `svgelement`. Returns: activity text content.
- **POST /deleteActivity** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /addNoteActivity** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /addToActivity** — Input: `plantuml`, `svg`, `type`, `svgelement`. Returns: modified puml.
- **POST /detachActivity** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /breakActivity** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /checkBackward** — Input: `plantuml`, `svg`, `svgelement`. Returns: result text.
- **POST /getActivityPositions** — Input: `plantuml`, `svg`. Returns: JSON with per-type row lists (`activities`, `polys`, `whiles`, `notes`, `groups`, `ellipses`, `connectors`, `merges`, `arrows` — each a list of row-index lists in SVG document order — plus `title`, a single row list). Called once per render so the frontend can highlight the matching diagram element when the editor cursor/hover lands on a line.
- **POST /addArrowLabel** — Input: `plantuml`, `svg`, `where`, `svgelement`. Returns: modified puml.

## If Statements

- **POST /checkWhatPoly** — Input: `plantuml`, `svg`, `svgelement`. Returns: result indicating polygon type.
- **POST /checkIfRepeatHasBackward** — Input: `plantuml`, `svg`, `svgelement`. Returns: result.
- **POST /addBackwards** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /editTextIf** — Input: `plantuml`, `svg`, `statement`, `branch1`, `branch2`, `svgelement`. Returns: modified puml.
- **POST /getTextPoly** — Input: `plantuml`, `svg`, `svgelement`. Returns: polygon text content.
- **POST /delIf** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /switchAgain** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /addToIf** — Input: `plantuml`, `svg`, `svgelement`, `where`, `type`. Returns: modified puml.
- **POST /detachIf** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.

## Ellipses (Start/Stop/End)

- **POST /addToEllipse** — Input: `plantuml`, `svg`, `where`, `type`, `svgelement`. Returns: modified puml.
- **POST /deleteEllipse** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.

## Title

- **POST /addTitle** — Input: `plantuml`. Returns: modified puml.
- **POST /getTextTitle** — Input: `plantuml`. Returns: title text.
- **POST /editTitle** — Input: `plantuml`, `title`. Returns: modified puml.
- **POST /deleteTitle** — Input: `plantuml`. Returns: modified puml.

## Fork

- **POST /deleteFork** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /forkAgain** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /forkToggle** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /forkToggle2** — Input: `plantuml`, `line` (int). Returns: modified puml.
- **POST /deleteFork2** — Input: `plantuml`, `line` (int). Returns: modified puml.
- **POST /addToFork** — Input: `plantuml`, `line` (int), `type`. Returns: modified puml.

## Note

- **POST /getNoteText** — Input: `plantuml`, `svg`, `svgelement`. Returns: note text.
- **POST /editNote** — Input: `plantuml`, `svg`, `text`, `svgelement`. Returns: modified puml.
- **POST /deleteNote** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /noteToggle** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.

## Group

- **POST /getGroupText** — Input: `plantuml`, `svg`, `svgelement`. Returns: group text.
- **POST /editGroup** — Input: `plantuml`, `svg`, `svgelement`, `text`. Returns: modified puml.
- **POST /deleteGroup** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.

## Merge

- **POST /addToMerge** — Input: `plantuml`, `svg`, `svgelement`, `type`. Returns: modified puml.

## While

- **POST /getTextWhile** — Input: `svg`, `svgelement`. Returns: while text.
- **POST /editTextWhile** — Input: `plantuml`, `svg`, `svgelement`, `whilestatement`, `break`, `loop`. Returns: modified puml.
- **POST /delWhile** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /addToWhile** — Input: `plantuml`, `svg`, `svgelement`, `type`, `where`. Returns: modified puml.

## Connector

- **POST /editCharConnector** — Input: `plantuml`, `svg`, `text`, `svgelement`. Returns: modified puml.
- **POST /getCharConnector** — Input: `plantuml`, `svg`, `svgelement`. Returns: connector character.
- **POST /connectorDelete** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /detachConnector** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /addToConnector** — Input: `plantuml`, `svg`, `svgelement`, `where`, `type`. Returns: modified puml.

## Arrow

- **POST /delArrow** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.
- **POST /checkDuplicateArrow** — Input: `plantuml`, `svg`, `svgelement`. Returns: JSON `{"result": bool, "type": str}`.
- **POST /getArrowText** — Input: `svg`, `svgelement`. Returns: arrow text.
- **POST /editArrow** — Input: `plantuml`, `svg`, `text`, `svgelement`. Returns: modified puml.

## Sequence Diagram (Participants)

- **POST /addParticipant** — Input: `plantuml`, `svg`, `svgelement`, `direction` ('left'/'right'). Returns: modified puml.
- **POST /addMessage** — Input: `plantuml`, `svg`, `message`, `firstcoordinates` ([x,y]), `secondcoordinates` ([x,y]), optional `arrowtype` (default `->`; the message dialog sends `->`, `-->`, `<->` or `<-->`; any other value, or a bidirectional arrow on a self-message, is written as `->`), optional `color`. Returns: modified puml. Y-coordinate determines insertion position between existing messages, notes and group boundaries (a y inside a group's box lands inside the group, see `sequence/insertion.py`). `color` colors the whole message, as `editMessageText` does; omitted, `""` or `"none"` means uncolored.
- **Multi-page sequence diagrams:** the frontend renders one page at a time and sends that page's SVG, so the routes that match the clicked element against the SVG take `page` (0-based, default 0) and first mask the other pages' lines (`sequence/pages.py`). The participant and box routes, `/addActivation` and `/addGroup` take no `page`: what they edit repeats on every page, or they take line indexes. Returned line indexes and puml stay global. `/getSequencePositions` additionally returns `pageBoundaries`: the line indexes of the `newpage` lines.
- **POST /getSequencePositions** — Input: `plantuml`, `svg`, `page`. Returns: JSON `{"participants": [{name, cx, yTop, yBottom, index}, ...], "messages": [{cy, index, text}, ...], "notes": [{cy, index}, ...], "groups": [{headerIndex, endIndex, elseSlots}, ...], "boxes": [{headerIndex, endIndex}, ...], "pageBoundaries": [lineIndex, ...]}`. Called once per render: bundles every sequence element type's position table into a single response so a render costs one round-trip instead of one per type. Each sub-table keeps its own shape (participants carry lifeline bounds, messages/notes carry SVG Y-coordinates) because sequence elements are matched spatially. Powers hover highlighting and the activation/group gestures (which snap to the nearest message and send its line index).
- **POST /getParticipantName** — Input: `plantuml`, `svg`, `svgelement`. Returns: JSON `{"name": participant_name}`.
- **POST /editParticipantName** — Input: `plantuml`, `svg`, `name`, `svgelement`. Returns: modified puml. `name` is the new *displayed* name; each line has its internal whitespace collapsed to single spaces and is trimmed, and the lines are rejoined with the literal `\n` escape PlantUML draws as a line break (a declaration is one line, so a real newline is folded rather than left to split it). A name that is blank on every line returns the puml unchanged. What changes depends on the declaration: an aliased participant (`participant "Old" as ON`) has only its displayed name replaced, since the body refers to the alias; an unaliased one has its declaration and every reference updated; and if the new name cannot be a bare reference token (it contains whitespace, a line break, `#`, `,` or `:`) the participant gains a generated PascalCase alias (`participant "Space Room" as SpaceRoom`) that the references switch to. Only real reference positions are rewritten — message endpoints, `activate`/`deactivate`/`destroy`/`create`, note placement, `ref over` — so message text and note bodies that mention the old name are left alone.
- **POST /deleteParticipant** — Input: `plantuml`, `svg`, `svgelement`. Returns: modified puml.

## Sequence Diagram (Messages)

- **POST /getMessageText** — Input: `plantuml`, `svg`, `svgelement`. Returns: JSON `{"text": message_label, "color": arrow_color, "arrow": arrow, "isSelf": bool, "otherArrow": other_arrow}`. `color` is the message arrow's color with the leading `#` stripped (matching the palette option values), `""` when the arrow is uncolored. `text` has the matching `<color:...>` wrapper removed, so it reads back as typed. `arrow` is the arrow without its color when it is one of `->`, `-->`, `<->`, `<-->` (`MANAGED_ARROWS` in `sequence/message.py`), else `""`. `otherArrow` is that other arrow without its color (e.g. `->o`), shown on the dialog's extra button that keeps it, or `""` when the arrow is managed. `isSelf` is true for a self-message. A click that isn't on a message returns all fields empty and `isSelf` false.
- **POST /editMessageText** — Input: `plantuml`, `svg`, `svgelement`, `text`, optional `color`, optional `arrow`. Returns: JSON `{"plantuml": modified_puml}`. `color` colors the whole message: the arrow as a `[#color]` token and the text as `<color:color>...</color>`, applied per line because the tag does not carry across a `\n` break (e.g. `A -[#red]> B: <color:red>a</color>\n<color:red>b</color>`). Omitting it (or `null`) keeps the existing arrow color and applies it to the new text, while `""`/`"none"` removes it from both. `arrow` replaces the message's arrow (sender and receiver unchanged, the resolved color put after its first dash) only when it is one of the four managed arrows and is not `<->`/`<-->` on a self-message; any other value, or omitting it, keeps the current arrow.
- **POST /deleteMessage** — Input: `plantuml`, `svg`, `svgelement`. Returns: JSON `{"plantuml": modified_puml}`.

`message`/`text` may contain real newlines (multi-line textarea input); since a message is a single-line puml statement, `addMessage`/`editMessageText` escape newlines to a literal `\n`, and `getMessageText`/`getSequencePositions` (through `get_message_positions`) unescape `\n` back to real newlines.

## Sequence Diagram (Activation Bars)

- **POST /addActivation** — Input: `plantuml`, `participant`, `startMessageIndex` (int), `endMessageIndex` (int), `endType` ('deactivate'/'destroy'). Returns: JSON `{"plantuml": modified_puml}`. Inserts a matched `activate <participant>` line just after the message at `startMessageIndex` and a closing `deactivate <participant>` (or `destroy <participant>`) line just after the message at `endMessageIndex`. The indexes are puml line numbers; the frontend obtains them from the `messages` table of `/getSequencePositions`. `endType` defaults to 'deactivate' for any value other than 'destroy'.
- **POST /deleteActivation** — Input: `plantuml`, `svg`, `svgelement` (the clicked activation-bar rect). Returns: JSON `{"plantuml": modified_puml}`. Matches the clicked bar to its `activate`/`deactivate`(or `destroy`) pair — by participant, the message above the `activate` line, and nesting level — and removes both lines, leaving nested or sibling bars intact.

## Sequence Diagram (Notes)

- **POST /addNote** — Input: `plantuml`, `svg`, `participant`, `placement` ('over'/'left'/'right'/'spanning'), `text`, `yPosition`, optional `secondParticipant`, optional `noteType` ('note'/'hnote'/'rnote', defaults to 'note' if missing or unrecognized). Returns: JSON `{"plantuml": modified_puml}`. Y-coordinate determines insertion position, as for `/addMessage`. All three note types support the same placement grammar identically.
- **POST /getSeqNoteText** — Input: `plantuml`, `svg`, `svgelement`. Returns: JSON `{"text": note_text, "noteType": "note"|"hnote"|"rnote", "color": note_color}`. `noteType` is the detected keyword of the clicked note, falling back to `"note"` if detection fails. `color` is the note's background color with the leading `#` stripped (matching the palette option values), `""` when uncolored. Handles both note forms: single-line (`note over A : text`) and block (`note over A` ... `end note`); for a block note the body lines are returned joined by real newlines and the type/color come from the opening line.
- **POST /editSeqNote** — Input: `plantuml`, `svg`, `svgelement`, `text`, optional `noteType` ('note'/'hnote'/'rnote'), optional `color`. Returns: JSON `{"plantuml": modified_puml}`. If `noteType` is omitted or unrecognized, only the text is changed and the note's existing keyword is left as-is. `color` sets the note background color as a `#color` token placed at the end of the placement clause (e.g. `note over A #LightBlue : text`); omitting it (or `null`) leaves any existing color unchanged, while `""`/`"none"` removes it. Works on both single-line and block (`note over A` ... `end note`) notes: for a block note the type/color are applied to the opening line and the incoming (possibly multi-line) text replaces the body, keeping the block form and its `end note` line.
- **POST /deleteSeqNote** — Input: `plantuml`, `svg`, `svgelement`. Returns: JSON `{"plantuml": modified_puml}`. For a block note the whole `note` ... `end note` region is removed, not just the opening line.

Notes are located by shape to a 1-based ordinal, then mapped to the nth note in the puml scanned as line ranges, so single-line and block (`note` ... `end note`) notes are both supported and a body line that happens to start with `note ` is not miscounted. `text` may contain real newlines (multi-line textarea input): a single-line note stores them escaped as a literal `\n` (`addNote`/`editSeqNote` escape on write, `getSeqNoteText` unescapes on read), while a block note keeps them as separate body lines.

## Sequence Diagram (Groups)

- **POST /addGroup** — Input: `plantuml`, `groupType` ('group'/'alt'/'opt'/'loop'), `label`, `startMessageIndex` (int), `endMessageIndex` (int). Returns: JSON `{"plantuml": modified_puml}`. Inserts a `<groupType> <label>` line before the message at the earlier index and an `end` line after the message at the later index. Indexes are puml line numbers obtained from the `messages` table of `/getSequencePositions`. The range is normalized so the order of start/end does not matter. Returns 400 with `{"error": message}` if the group type is invalid.
- **POST /getSeqGroupLabel** — Input: `plantuml`, `svg`, `svgelement`. Returns: JSON `{"type": keyword, "label": label_text}`. `svgelement` is the clicked group's box rect (`fill="none"`); named with a `Seq` prefix to avoid colliding with the activity diagram's `/getGroupText`-style routes.
- **POST /renameSeqGroup** — Input: `plantuml`, `svg`, `svgelement`, `label`. Returns: JSON `{"plantuml": modified_puml}`. Replaces only the text after the keyword on the header line; the keyword itself is never changed.
- **POST /addSeqElse** — Input: `plantuml`, `svg`, `svgelement`, `beforeLineIndex`, `label` (optional), `page`. Returns: JSON `{"plantuml": modified_puml}`, or `{"error": message}` with status 400 if `beforeLineIndex` is not one of the clicked group's `elseSlots`. Inserts `else <label>` (a bare `else` when the label is empty; newlines kept as literal `\n`) before that line, indented like the group header. Works for every group type. An else slot is a message directly in the group (not in a nested group, where the else would belong to that group) or the group's closing `end`, which adds a new last branch; empty branches are allowed, as PlantUML renders them. `getSequencePositions` returns each group's slots as `elseSlots`.
- **POST /deleteSeqGroup** — Input: `plantuml`, `svg`, `svgelement`. Returns: JSON `{"plantuml": modified_puml}`. Unwraps the block: removes the header line, its own `else` lines and its matching `end` line (nesting-depth tracked, so a nested group's `else`/`end` lines are kept), leaving the block's contents in place.

## Sequence Diagram (Participant Boxes)

- **POST /addBox** — Input: `plantuml`, `startParticipantIndex` (int), `endParticipantIndex` (int), optional `title` (default `""`), optional `color` (default `"none"`). Returns: JSON `{"plantuml": modified_puml}`. Wraps the contiguous participant declarations between the two line indexes in a `box ... end box` block (indexes come from the `participants` table of `/getSequencePositions`; order is normalized). Title/color are optional — the current UI sends neither, producing a bare `box`. If the range nests with an existing box, `!pragma teoz true` is inserted once so PlantUML renders the nesting. Returns 400 with `{"error": message}` if the range crosses (partially overlaps) an existing box.
- **POST /deleteSeqBox** — Input: `plantuml`, `svg`, `svgelement`. Returns: JSON `{"plantuml": modified_puml}`. `svgelement` is the clicked box rect (shares the participant-header style but has no `rx`/`ry` and a solid fill, and encloses a participant header — this enclosure is what distinguishes it from an rnote). Unwraps the box: removes the `box` header line and its matching `end box` line (nesting-depth tracked), leaving the participants in place. The teoz pragma, if present, is left untouched.
- **POST /getSeqBoxLabel** — Input: `plantuml`, `svg`, `svgelement`. Returns: JSON `{"title": title_text, "color": color}` for the clicked box, for the Edit Box modal. The title is HTML-unescaped for display and `color` has its leading `#` stripped (so it matches the palette option values); both are `""` when absent.
- **POST /editSeqBox** — Input: `plantuml`, `svg`, `svgelement`, optional `title` (default `""`), optional `color` (default `"none"`). Returns: JSON `{"plantuml": modified_puml}`. Rewrites the clicked box's header line with the new title (HTML-escaped, quoted; empty → bare `box`) and color (`#`-prefixed; `""`/`"none"` → omitted). Contents and nesting are untouched.
