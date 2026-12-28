# SPDX-License-Identifier: MIT
#
# MIT License
#
# Copyright (c) 2026 Ericsson
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import re
from typing import Dict, List, NamedTuple

from pyquery import PyQuery as Pq

from ..shared.svg_style import is_bold
from .classes import Diagram, Message, Participant, find_arrow
from .insertion import find_insertion_index
from .util import (
    escape_multiline_text,
    resolve_color,
    unescape_multiline_text,
)

# Arrows the message dialog's arrow buttons can read and write. Any other
# arrow (``->x``, ``->>``, ``<-``, ...) is an Other_Arrow, kept as it is.
MANAGED_ARROWS: tuple[str, ...] = ("->", "-->", "<->", "<-->")
# Managed arrows with a head at both ends; not allowed on a self-message.
BIDIRECTIONAL_ARROWS: frozenset[str] = frozenset({"<->", "<-->"})


def _find_closest_participant(
    participants: List[Participant], target_cx: int
) -> Participant:
    """Find the participant with the closest cx value to the target_cx."""
    min_distance = float("inf")
    closest = participants[0]

    for participant in participants:
        distance = abs(participant.cx - target_cx)
        if distance < min_distance:
            min_distance = distance
            closest = participant

    return closest


def add_message(
    puml: str,
    svg: str,
    message: str,
    firstcoordinates: List[int],
    secondcoordinates: List[int],
    arrow_type: str = "->",
    color: str | None = None,
):
    """Add a message between two participants at the correct y-position.

    ``arrow_type`` is one of ``MANAGED_ARROWS``. Any other value, or a
    bidirectional arrow on a self-message, falls back to ``->``.

    ``color`` (optional, palette value; ``None``/``""``/``"none"`` for the
    default) colors the whole message."""
    first_x, first_y = firstcoordinates
    second_x, _second_y = secondcoordinates

    diagram = Diagram.from_svg(svg, puml)
    sender = _find_closest_participant(diagram.participants, first_x)
    reciever = _find_closest_participant(diagram.participants, second_x)
    is_self = sender is reciever
    if arrow_type not in MANAGED_ARROWS or (
        is_self and arrow_type in BIDIRECTIONAL_ARROWS
    ):
        arrow_type = "->"

    lines = puml.splitlines()
    insert_at = find_insertion_index(diagram.messages, svg, puml, first_y)
    resolved = resolve_color(color, "")
    arrow = _apply_arrow_color(arrow_type, resolved)
    message = _wrap_text_color(escape_multiline_text(message), resolved)
    # Built from reference_name, name may contain spaces, which is invalid in a message endpoint.
    lines.insert(
        insert_at,
        f"{sender.reference_name} {arrow} {reciever.reference_name}: {message}",
    )
    return "\n".join(lines)


def _svg_element_matches(element: Pq, clicked: Pq) -> bool:
    """Check if two SVG elements match by comparing tag and key attributes."""
    tag = element[0].tag
    clicked_tag = clicked[0].tag
    if tag != clicked_tag:
        return False
    if tag == "polygon":
        return element.attr("points") == clicked.attr("points")
    if tag == "line":
        return (
            element.attr("x1") == clicked.attr("x1")
            and element.attr("x2") == clicked.attr("x2")
            and element.attr("y1") == clicked.attr("y1")
            and element.attr("y2") == clicked.attr("y2")
        )
    if tag == "text":
        return element.attr("x") == clicked.attr("x") and element.attr(
            "y"
        ) == clicked.attr("y")
    return False


def _is_continuation_text(element: Pq) -> bool:
    """Return True if an SVG element is a message text continuation line.

    A multi-line message (``A -> B: a\\nb``) renders its text as several
    <text> siblings following the message's shape group. They are plain
    message text (font-size 13, not bold - bold marks a group keyword/label)
    and, unlike the group's first line, aren't part of any tag pattern, so
    they must be explicitly attributed to their message.
    """
    if element[0].tag != "text":
        return False
    return element.attr("font-size") == "13" and not is_bold(
        element.attr("font-weight")
    )


def index_of_clicked_message(svg: str, svgelement: str) -> int:
    """Find the 1-based index of the message containing the clicked SVG element.

    Iterates SVG elements using the same grouping logic as Diagram._parse_messages,
    checking if the clicked element matches any element in each message group.
    Continuation text lines of a multi-line message (rendered as extra <text>
    siblings after the group) are attributed to that same message, so a click on
    any line of the text resolves to it.
    """
    d = Pq(svg)
    clicked = Pq(svgelement)
    elements = list(d("*").items())
    i = 0
    message_index = 0

    while i < len(elements):
        group = elements[i : i + 5]
        tags = [el[0].tag for el in group]

        if tags[:4] == ["polygon", "polygon", "line", "text"]:
            members = list(group[:4])
            j = i + 4
        elif tags[:5] == ["line", "line", "line", "polygon", "text"]:
            members = list(group[:5])
            j = i + 5
        elif tags[:3] == ["polygon", "line", "text"]:
            members = list(group[:3])
            j = i + 3
        else:
            i += 1
            continue

        message_index += 1
        # Attribute any trailing continuation text lines to this message. The
        # next message always starts with a polygon/line and a note with its
        # shape, so a bare <text> here can only be this message's extra line.
        while j < len(elements) and _is_continuation_text(elements[j]):
            members.append(elements[j])
            j += 1
        for el in members:
            if _svg_element_matches(el, clicked):
                return message_index
        i = j

    return -1


def _arrow_color_from_line(line: str) -> str:
    """Extract a message's arrow color from its puml line (``""`` if none).

    Uses the shared ``find_arrow`` (defined in ``classes.py``) so message-line
    detection and color read/rewrite recognize the exact same arrow shapes.
    """
    colon_pos = line.find(": ")
    prefix = line[:colon_pos] if colon_pos != -1 else line
    span = find_arrow(prefix)
    if not span:
        return ""
    color_match = re.search(r"\[#([^\[\]]+)\]", prefix[span[0] : span[1]])
    return color_match.group(1) if color_match else ""


def _strip_color(arrow: str) -> str:
    """Return ``arrow`` without any ``[#...]`` color token (``-[#red]>`` -> ``->``)."""
    return re.sub(r"\[#[^\[\]]*\]", "", arrow)


def _is_decoration_at(prefix: str, pos: int, step: int) -> bool:
    """Return True if ``prefix[pos]`` is a standalone ``x``/``o`` arrow decoration.

    ``step`` is ``1`` for a decoration after the arrow and ``-1`` for one
    before it. The character beyond it (in that direction) must be whitespace
    or the end of ``prefix``, so a participant name such as ``Leo`` or
    ``oscar`` is never taken for a decoration.
    """
    if not 0 <= pos < len(prefix) or prefix[pos] not in "xo":
        return False
    beyond = pos + step
    return not 0 <= beyond < len(prefix) or prefix[beyond].isspace()


def _message_arrow_span(prefix: str) -> tuple[int, int] | None:
    """Return the span of a message's whole arrow in its pre-``": "`` prefix.

    This is the ``find_arrow`` span widened over an ``x``/``o`` decoration
    directly before or after it (``->x``, ``o->``, ``<->o``), which
    ``find_arrow`` leaves out once it has matched a ``>``/``<`` head. Reading
    and rewriting the arrow both use it, so an Other_Arrow such as ``->x`` is
    seen as a whole and never half-replaced.
    """
    span = find_arrow(prefix)
    if not span:
        return None
    start, end = span
    if _is_decoration_at(prefix, end, 1):
        end += 1
    if _is_decoration_at(prefix, start - 1, -1):
        start -= 1
    return start, end


def _arrow_from_line(line: str) -> str:
    """Return a message line's whole arrow with its color stripped.

    Reads the arrow from the pre-``": "`` prefix like ``_arrow_color_from_line``
    does, including any ``x``/``o`` decoration (see ``_message_arrow_span``).
    Returns ``""`` when the line has no arrow.
    """
    colon_pos = line.find(": ")
    prefix = line[:colon_pos] if colon_pos != -1 else line
    span = _message_arrow_span(prefix)
    if not span:
        return ""
    return _strip_color(prefix[span[0] : span[1]])


def _managed_arrow_from_line(line: str) -> str:
    """Return a message line's arrow, color stripped, if it is a managed one.

    Returns ``""`` when the line has no arrow or its arrow isn't in
    ``MANAGED_ARROWS`` (e.g. ``->x``).
    """
    arrow = _arrow_from_line(line)
    return arrow if arrow in MANAGED_ARROWS else ""


def _other_arrow_from_line(line: str) -> str:
    """Return a message line's arrow, color stripped, if it is NOT managed.

    This is the Other_Arrow the message dialog shows on its extra "keep"
    button (e.g. ``->o``). Returns ``""`` for a managed arrow or no arrow.
    """
    arrow = _arrow_from_line(line)
    return "" if arrow in MANAGED_ARROWS else arrow


def _set_arrow(prefix: str, arrow: str, color: str) -> str:
    """Replace the arrow in a message line's pre-``": "`` prefix.

    Only the arrow's span (see ``_message_arrow_span``) is replaced, with
    ``arrow`` colored by ``color`` (see ``_apply_arrow_color``), so sender,
    receiver and spacing stay unchanged. A prefix without an arrow is returned
    as-is.
    """
    span = _message_arrow_span(prefix)
    if not span:
        return prefix
    start, end = span
    return prefix[:start] + _apply_arrow_color(arrow, color) + prefix[end:]


def _apply_arrow_color(arrow: str, color: str) -> str:
    """Return ``arrow`` with its color set to ``color`` (``""`` removes it).

    Any existing ``[#...]`` token is stripped first. A non-empty color is
    re-inserted as ``[#color]`` immediately after the arrow's first dash, which
    is PlantUML's canonical placement (``->`` -> ``-[#red]>``, ``-->`` ->
    ``-[#red]->``, ``<->`` -> ``<-[#red]->``).
    """
    arrow = _strip_color(arrow)
    if not color:
        return arrow
    dash = arrow.find("-")
    if dash == -1:
        return arrow
    return f"{arrow[: dash + 1]}[#{color}]{arrow[dash + 1 :]}"


def _set_arrow_color(prefix: str, color: str) -> str:
    """Rewrite the arrow color in a message line's pre-``": "`` prefix."""
    span = find_arrow(prefix)
    if not span:
        return prefix
    start, end = span
    new_arrow = _apply_arrow_color(prefix[start:end], color)
    return prefix[:start] + new_arrow + prefix[end:]


def _wrap_text_color(text: str, color: str) -> str:
    """Wrap escaped message text in ``<color:color>`` (``""`` leaves it as-is).

    PlantUML's ``<color>`` tag does not carry across a ``\\n`` break, so each
    line of a multi-line text is wrapped separately.
    """
    if not color:
        return text
    return "\\n".join(
        f"<color:{color}>{segment}</color>" for segment in text.split("\\n")
    )


def _unwrap_text_color(text: str, color: str) -> str:
    """Undo ``_wrap_text_color``: remove the ``<color:color>`` tags it added.

    Only tags of the arrow ``color`` are removed, so markup in another color,
    or on an uncolored message, stays.
    """
    if not color:
        return text
    return re.sub(
        rf"<color:{re.escape(color)}>(.*?)</color>", r"\1", text, flags=re.IGNORECASE
    )


def _clicked_message(
    puml: str, svg: str, svgelement: str
) -> tuple[Message, str] | None:
    """Return the clicked ``Message`` and its puml source line, or ``None``.

    Shared by the label/color getters so the SVG is parsed and the clicked
    message resolved in one place. Returns ``None`` when the clicked element
    doesn't resolve to a message (``index_of_clicked_message`` returned -1), so
    callers never index ``messages[-1 - 1]`` and read an unrelated message.
    """
    diagram = Diagram.from_svg(svg, puml)
    idx = index_of_clicked_message(svg, svgelement)
    if idx == -1:
        return None
    message = diagram.messages[idx - 1]
    return message, puml.splitlines()[message.index]


def _clicked_message_line(puml: str, svg: str, svgelement: str) -> str | None:
    """Return the puml source line of the clicked message, or ``None``."""
    clicked = _clicked_message(puml, svg, svgelement)
    return clicked[1] if clicked is not None else None


def _message_text_from_line(line: str) -> str:
    """Extract a message's display text from its puml line (pure).

    The ``<color>`` wrapper added for a colored message is stripped, so the
    text reads back exactly as the user typed it.
    """
    colon_pos = line.find(": ")
    text = line[colon_pos + 2 :] if colon_pos != -1 else ""
    return unescape_multiline_text(
        _unwrap_text_color(text, _arrow_color_from_line(line))
    )


def get_message_text(puml: str, svg: str, svgelement: str) -> str:
    """Get the label text of the clicked message (``""`` if not a message)."""
    line = _clicked_message_line(puml, svg, svgelement)
    return _message_text_from_line(line) if line is not None else ""


def get_message_color(puml: str, svg: str, svgelement: str) -> str:
    """Get the arrow color of the clicked message (``""`` if uncolored/none)."""
    line = _clicked_message_line(puml, svg, svgelement)
    return _arrow_color_from_line(line) if line is not None else ""


class MessageLabel(NamedTuple):
    """What the message dialog shows for the clicked message.

    ``arrow`` is the message's managed arrow without its color, or ``""`` for
    an Other_Arrow. ``other_arrow`` is that Other_Arrow without its color
    (e.g. ``->o``), or ``""`` when the arrow is managed; the dialog shows it
    on an extra button that keeps the arrow. ``is_self`` is True for a
    self-message, on which the bidirectional arrows are disabled.
    """

    text: str
    color: str
    arrow: str
    is_self: bool
    other_arrow: str = ""


def get_message_label(puml: str, svg: str, svgelement: str) -> MessageLabel:
    """Return the clicked message's text, color, arrows and self flag.

    Resolves the message once (parsing the SVG a single time) and derives all
    fields, so the /getMessageText route avoids a redundant parse. Returns
    ``MessageLabel("", "", "", False)`` when the clicked element isn't a
    message.
    """
    clicked = _clicked_message(puml, svg, svgelement)
    if clicked is None:
        return MessageLabel("", "", "", False)
    message, line = clicked
    return MessageLabel(
        text=_message_text_from_line(line),
        color=_arrow_color_from_line(line),
        arrow=_managed_arrow_from_line(line),
        is_self=message.from_participant.name == message.to_participant.name,
        other_arrow=_other_arrow_from_line(line),
    )


def edit_message_text(
    puml: str,
    svg: str,
    svgelement: str,
    text: str,
    color: str | None = None,
    arrow: str | None = None,
) -> str:
    """Edit the label text of the clicked message, optionally its color and arrow.

    color colors the whole message: the arrow as a ``[#color]`` token and the
    text as ``<color:color>`` (see ``_wrap_text_color``). ``None`` keeps the
    existing (arrow) color; an empty value or ``"none"`` removes it; any other
    value replaces it. Named colors and hex both work.

    arrow, when one of ``MANAGED_ARROWS``, replaces the message's arrow. Any
    other value (``None``, ``""``, ``->x``, arbitrary text) keeps the current
    arrow and is never written into the puml, and so is a bidirectional arrow
    on a self-message.
    """
    clicked = _clicked_message(puml, svg, svgelement)
    if clicked is None:
        return puml  # clicked element isn't a message; leave puml unchanged
    message, line = clicked
    lines = puml.splitlines()
    # Replace text after ": "
    colon_pos = line.find(": ")
    if colon_pos == -1:
        return puml
    prefix = line[:colon_pos]
    resolved = resolve_color(color, _arrow_color_from_line(line))
    is_self = message.from_participant.name == message.to_participant.name
    if arrow in MANAGED_ARROWS and not (is_self and arrow in BIDIRECTIONAL_ARROWS):
        prefix = _set_arrow(prefix, arrow, resolved)
    else:
        prefix = _set_arrow_color(prefix, resolved)
    lines[message.index] = (
        prefix + ": " + _wrap_text_color(escape_multiline_text(text), resolved)
    )
    return "\n".join(lines)


def delete_message(puml: str, svg: str, svgelement: str) -> str:
    """Delete the clicked message (no-op if the element isn't a message)."""
    diagram = Diagram.from_svg(svg, puml)
    idx = index_of_clicked_message(svg, svgelement)
    if idx == -1:
        return puml  # clicked element isn't a message; leave puml unchanged
    message = diagram.messages[idx - 1]
    lines = puml.splitlines()
    del lines[message.index]
    return "\n".join(lines)


def get_message_positions(puml: str, svg: str) -> List[Dict[str, object]]:
    """Return message positions for frontend snapping during activation-bar gestures.

    Each entry contains the SVG Y-coordinate (``cy``), the puml line index
    (``index``), and the message label text (``text``).  The frontend stores
    these as ``messagePositions`` and uses them to snap the start/end of an
    activation bar to the nearest message line.
    """
    diagram = Diagram.from_svg(svg, puml)
    lines = puml.splitlines()
    positions = []
    for msg in diagram.messages:
        text = _message_text_from_line(lines[msg.index])
        positions.append({"cy": msg.cy, "index": msg.index, "text": text})
    return positions
