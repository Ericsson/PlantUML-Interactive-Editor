# PlantUML Activity Diagrams

PlantUML Activity Diagram documentation: [Activity Diagram (New Syntax) on plantuml.com](https://plantuml.com/activity-diagram-beta)


# Activity diagram features

## Supported Features
### General Features
- Automatic Indentation
- Syntax Highlighting
- Copy / Paste buttons to replace from or copy to clipboard
- Collapsible code editor pane: click the chevron on the pane divider, or drag the divider past its minimum width, to collapse the editor to a thin strip; click the chevron or drag back out to expand it again
- Undo / Redo using buttons or CTRL + X / CTRL + Y
- Syntax and server error popups
- Version History modal showing external changelog



### Creating and editing

- Activities
  - Colored
  - Embedded Link
- If statements
  - Embedded Link
- While statements
- Repeat While Statements
- Fork statements
- Start/Stop/End
- Connectors
- Notes
- Titles
- Detach elements
- Break elements
- Switch Statements
- Bidirectional hover highlighting
  - Hovering an element in the diagram highlights its line(s) in the editor
  - Hovering a line in the editor, or moving the cursor to it, highlights the matching element in the diagram (activities, if/switch/repeat and while statements, notes, partitions, start/stop, connectors, merge markers, arrow labels, forks, title)
  - Shapes are highlighted with a fill color; label texts (partitions, arrow labels) turn bold

## Partially Supported Features

- Groups & Partitions
  - Can be deleted and edited, but cannot be created or moved interactively
- Break is currently only supported for Activities, but could easily be added for more types.
- Arrow labels and switch cases are fully supported as long as they are not identical.
- Split Processing actions are editable and removable but cannot interactively created or deleted.

## Unsupported Features

Unsupported in this context means activity diagram features that cannot be interacted with in the diagram,
but adding them to the PlantUML code should still work.

- Goto and Label Processing
- Swimlanes
- SDL (Specification and Description Language)
- Lines without arrows


# Sequence diagram features

## Supported Features

- Participants
  - Add participant (left or right of existing)
  - Rename participant, including to a name containing spaces or dashes (`-`): the participant is given a short alias automatically (`participant "Space Room" as SpaceRoom`, `participant "web-server" as WebServer`) and the messages, notes and activations that refer to it are updated to match. Renaming a participant that already has an alias changes only its label. Text that merely mentions the old name (message text, note bodies) is left untouched
  - Delete participant (cascades to messages)
- Messages
  - Add message between participants (hover lifeline → right-click → Add Message → ghost arrow → click destination → dialog)
  - The Add and Edit Message dialogs choose the arrow with picture buttons: solid (`->`), dashed (`-->`), and solid (`<->`) or dashed (`<-->`) bidirectional. Add preselects solid, so a plain message needs no extra click; Edit preselects the message's arrow and keeps its color and text when the arrow changes. On a self-message the bidirectional buttons are disabled
  - Edit message text (right-click message → Edit Message)
  - A message with another arrow (`->o`, `->>`, `<-`, ...) shows a fifth button with that arrow, preselected; leaving it selected keeps the arrow
  - Message color, chosen when adding or editing a message (Color dropdown; a preset palette or None); colors both the arrow (`-[#color]>`) and the text (`<color:color>`)
  - Delete message (right-click message → Delete Message)
  - Self-messages supported (same participant as sender and receiver)
  - Lost messages (`->x`, `x<-`, `<->x`, ...), open arrowheads (`->>`, `<<-`) and half arrowheads (`-\\`, `-/`, `//-`, ...) can be edited and deleted like any other message; Edit Message shows their arrow on a fifth button and keeps it
  - Messages inserted at correct vertical position between existing messages
- Notes
  - Add note from lifeline context menu, choosing a type (Note, Hexagonal, or Rectangular) then a placement (over, left of, right of, spanning)
  - Edit note text and/or change its type (right-click note → Edit Note)
  - Both single-line (`note over A : text`) and multi-line block (`note over A` ... `end note`) syntax are supported for editing and deleting
  - Edit note background color (Edit Note modal → Color dropdown; a preset palette or None); works for all three note types
  - Delete note (right-click note → Delete Note)
  - Notes inserted at correct vertical position based on click Y-coordinate
  - Right-click, hover, and editor-to-diagram highlighting work for all three note types (previously note-only)
- Activation bars
  - Activate a participant from the lifeline context menu (hover lifeline → right-click → Activate)
  - Drag down to preview a ghost bar, then left-click and choose Deactivate or Destroy to end it
  - Deactivate ends the bar; Destroy ends the lifeline with an X
  - Nested activations supported (overlapping bars stack)
  - activate/deactivate/destroy lines inserted at the correct vertical position based on click Y-coordinate
  - Delete an activation bar (right-click the bar → Delete activation bar); removes the matched activate + deactivate/destroy pair, leaving nested bars intact
- Group blocks
  - Add group from lifeline context menu (right-click → Add Group → choose type)
  - Supported types: group, alt, opt, loop
  - Two-click gesture to select message range (with live ghost box preview)
  - Ghost box snaps to message positions with padding and can grow/shrink freely
  - Range selection works in both directions (first click can be above or below second click)
  - Label entered via modal dialog after selecting the range
  - Rename a group's title (right-click the keyword tab or its header text → Rename); the keyword (group/alt/opt/loop) itself is unchanged
  - Add an else branch to any group type (right-click the keyword tab or its header text → Add else)
    - A dashed ghost line inside the group snaps to the positions an else can go: before any message directly in the group, or before its `end` (a new last branch), so a group with one or no messages can get one too
    - Positions inside a nested group are not offered, as the else would belong to that group
    - Click a position, then enter an optional label in the modal; an empty label writes a bare `else`
    - Escape cancels
  - Delete a group (right-click the keyword tab or its header text → Delete Group); unwraps the block, removing only the header, its own `else` lines and matching `end` line and keeping its contents in place
- Participant boxes
  - Add a box from the participant context menu (right-click a participant → Add Box)
  - Hover another participant to grow a live ghost box across the range, then click to create it
  - Wraps the selected contiguous participants in a `box ... end box` block (created untitled/uncolored; edit afterwards to add a title or color)
  - Nested boxes supported: when the selected range nests inside or contains an existing box, `!pragma teoz true` is added automatically so PlantUML can render the nesting
  - A range that partially overlaps (crosses) an existing box is rejected with an error, since PlantUML cannot render crossing boxes
  - Edit a box (right-click anywhere inside the box → Edit Box); a modal lets you set a title and pick a background color from a preset palette (or None). Right-clicking a lifeline inside a box shows the normal lifeline actions with Edit Box / Delete Box added; right-clicking inside the box off a lifeline shows just the box options
  - Delete a box (right-click inside the box → Delete Box); unwraps it, removing only the `box` header and matching `end box` line and keeping the participants
- Bidirectional hover highlighting
  - Hovering a message, participant, note, group box, or participant box in the diagram highlights its line(s) in the editor
  - Hovering a line in the editor, or moving the cursor to it, highlights the matching element in the diagram
- Multi-page diagrams (`newpage`)
  - One page is shown at a time; the diagram toolbar's previous/next buttons and "Page N / M" indicator appear when there is more than one page
  - Every editing action above works on every page
  - Moving the editor cursor onto a line of another page switches to that page; hovering an editor line only highlights elements on the page shown
  - PNG export saves the page on screen
