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

"""Regression tests for message-line <-> source-line index mapping.

Reverse arrows (``A <- B``, ``A <[#c]- B``) must be recognized as messages just
like forward ones, so the SVG-parsed message list stays aligned with the puml
source lines. A misalignment here silently breaks delete, editor<->diagram hover
highlighting, and note insertion for any diagram containing a reverse arrow.

These use the real PlantUML render (including ``!pragma teoz true``) so the
alignment is validated against the exact SVG the app parses at runtime.
"""

import pytest
from plantuml_gui.sequence.classes import Diagram, is_message_line, iter_message_shapes
from plantuml_gui.sequence.message import (
    delete_message,
    edit_message_text,
    get_message_label,
    get_message_positions,
    get_message_text,
)
from plantuml_gui.sequence.note import add_note
from plantuml_gui.shared.render import _create_svg_from_uml
from pyquery import PyQuery as Pq
from svg_testing import svg_inner

# A diagram exercising every arrow direction the SVG parser counts: reverse
# (``<-``), forward (``->``), colored reverse/forward (``<[#red]-`` /
# ``-[#red]>``), a self message, and a dotted forward (``-->``). It also puts an
# ``alt``/``else`` block around some messages, whose ``<size:12>`` labels contain
# a ``<`` and a ``:`` and must NOT be miscounted as messages.
PUML = """@startuml
!pragma teoz true
participant Access
participant SMF
participant PCF
autonumber
SMF<-PCF:R1
SMF->PCF:R2
SMF->Access:R3
SMF<[#red]-PCF: R4
SMF-[#red]>PCF: R5
SMF<-Access:R6
SMF -> SMF: 123
SMF->PCF:R8
SMF<-PCF:R9
alt <size:12>a) Rule Update</size>
SMF-[#red]>Access:R10
SMF<[#red]-Access:R11
else <size:12>b) Rule Remove</size>
SMF --> Access: R12
SMF-[#red]>Access:R13
SMF<[#red]-Access:R14
end
@enduml"""

# 0-based source-line index of every message line above, in source order.
EXPECTED_MESSAGE_LINES = [6, 7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 20, 21]


def _svg_inner(puml):
    """Render puml and return the inner content of the top-level <g> element.

    Mirrors what the frontend posts back to the sequence routes (the SVG's
    ``<g>`` innerHTML), so parsing matches runtime behavior.
    """
    svg = _create_svg_from_uml(puml)
    return svg_inner(svg)


def _nth_message_element(svg_inner, message_index):
    """Return the outerHTML of the <text> element of the nth message (0-based).

    Uses the same element grouping as Diagram._parse_messages so the returned
    element resolves back to that message via index_of_clicked_message.
    """
    elements = list(Pq(svg_inner)("*").items())
    for count, shapes in enumerate(iter_message_shapes(elements)):
        if count == message_index:
            return str(shapes.shapes[-1])
    return None


def test_reverse_and_colored_arrows_map_to_correct_source_lines():
    """Every message (any direction) maps to its own puml source line."""
    inner = _svg_inner(PUML)
    diagram = Diagram.from_svg(inner, PUML)

    assert len(diagram.messages) == len(EXPECTED_MESSAGE_LINES)
    assert [m.index for m in diagram.messages] == EXPECTED_MESSAGE_LINES


def test_delete_reverse_arrow_message_removes_that_line():
    """Deleting a reverse-arrow message removes its own line, not another."""
    inner = _svg_inner(PUML)
    # 6th message (0-based index 5) is "SMF<-Access:R6", a reverse arrow.
    element = _nth_message_element(inner, 5)
    result = delete_message(PUML, inner, element)

    assert "SMF<-Access:R6" not in result
    # Neighbors must be untouched.
    assert "SMF-[#red]>PCF: R5" in result
    assert "SMF -> SMF: 123" in result


def test_note_insertion_between_reverse_arrows_lands_at_correct_line():
    """A note dropped between two messages is inserted between their lines."""
    inner = _svg_inner(PUML)
    positions = get_message_positions(PUML, inner)
    # positions are in source order; [0] == R1 (reverse), [1] == R2.
    y = (positions[0]["cy"] + positions[1]["cy"]) / 2

    result = add_note(PUML, inner, "SMF", "over", "MYNOTE", y)
    lines = result.splitlines()
    note_line = next(i for i, ln in enumerate(lines) if "MYNOTE" in ln)
    r1_line = next(i for i, ln in enumerate(lines) if "SMF<-PCF:R1" in ln)
    r2_line = next(i for i, ln in enumerate(lines) if "SMF->PCF:R2" in ln)

    assert r1_line < note_line < r2_line


@pytest.mark.parametrize("line", ["A <--> B: hi", "A <-[#red]-> B: hi"])
def test_bidirectional_arrow_maps_to_its_own_source_line(line):
    """A two-headed message stays aligned with its source line and neighbors."""
    puml = f"@startuml\nA -> B: before\n{line}\nA <- B: after\n@enduml"
    inner = _svg_inner(puml)
    diagram = Diagram.from_svg(inner, puml)

    assert [m.index for m in diagram.messages] == [1, 2, 3]

    # Deleting the bidirectional message removes its own line only.
    result = delete_message(puml, inner, _nth_message_element(inner, 1))
    assert result.splitlines() == [
        "@startuml",
        "A -> B: before",
        "A <- B: after",
        "@enduml",
    ]


# A bidirectional message on page 2 of a ``newpage`` diagram, between two
# one-way messages. Requests on page 2 carry ``page: 1``.
NEWPAGE_PUML = """@startuml
participant A
participant B
A -> B: p1m1
A <-> B: p1m2
newpage
A -> B: p2m1
A <-[#red]-> B: p2bi
A <- B: p2m3
@enduml"""
NEWPAGE_LINES = NEWPAGE_PUML.splitlines()


def _post(client, route, **data):
    response = client.post(route, json=data)
    assert response.status_code == 200, response.data
    return response.get_json()


def _text_element(svg, text):
    for el in Pq(svg)("text").items():
        if el.text() == text:
            return str(el)
    raise AssertionError(f"no <text>{text}</text> in svg")


@pytest.fixture(scope="module")
def newpage_page2_svg():
    return svg_inner(_create_svg_from_uml(NEWPAGE_PUML, 1))


def test_bidirectional_message_on_page_two_maps_to_global_lines(
    client, newpage_page2_svg
):
    data = _post(
        client,
        "/getSequencePositions",
        plantuml=NEWPAGE_PUML,
        svg=newpage_page2_svg,
        page=1,
    )
    assert [m["index"] for m in data["messages"]] == [6, 7, 8]


def test_delete_bidirectional_message_on_page_two(client, newpage_page2_svg):
    data = _post(
        client,
        "/deleteMessage",
        plantuml=NEWPAGE_PUML,
        svg=newpage_page2_svg,
        svgelement=_text_element(newpage_page2_svg, "p2bi"),
        page=1,
    )
    assert data["plantuml"].splitlines() == NEWPAGE_LINES[:7] + NEWPAGE_LINES[8:]


@pytest.mark.parametrize(
    "line",
    [
        "A -> B: hi",  # forward
        "A --> B: hi",  # dotted forward
        "A ->> B: hi",  # thin forward
        "A -x B: hi",  # lost-message head
        "A <- B: hi",  # reverse
        "A <-- B: hi",  # dotted reverse
        "A <-> B: hi",  # bidirectional
        "A <--> B: hi",  # dotted bidirectional
        "A <-[#red]-> B: hi",  # colored dotted bidirectional
        "A -[#red]> B: hi",  # colored forward
        "A <[#red]- B: hi",  # colored reverse
        "A -> A: self",  # self message
        "Web-Server -> Client: hi",  # dash in participant name
    ],
)
def test_is_message_line_accepts_every_arrow_direction(line):
    assert is_message_line(line) is True


@pytest.mark.parametrize(
    "line",
    [
        "alt <size:12>a) Rule Update</size>",  # group label: '<' before ':'
        "else <size:12>b) Rule Remove</size>",
        "note over A : some text",  # note, arrow only in free text
        "note left of A : x -> y",  # arrow after the colon
        "participant Access",
        "autonumber",
        "@startuml",
        "end",
        "group My Group",
    ],
)
def test_is_message_line_rejects_non_messages(line):
    assert is_message_line(line) is False


# Lost messages: an ``x`` head is drawn as two width-2 lines, and without an
# arrowhead polygon a ``->x`` used to match no message pattern. Its source line
# was still counted, so every later message pointed at the line above it.
LOST_ARROWS = [
    "A ->x B",
    "A -->x B",
    "A -[#red]>x B",
    "A x<- B",
    "A x<-- B",
    "A <->x B",
    "A x<-> B",
    "A x<->x B",
    "A ->x A",
    "A <->x A",
    "A x<->x A",
]


def _text_of(inner, label):
    """outerHTML of the message <text> whose content is ``label``."""
    text = next(t for t in Pq(inner)("text").items() if t.text() == label)
    return text.outer_html()


@pytest.mark.parametrize("arrow", LOST_ARROWS)
def test_lost_message_keeps_later_messages_aligned(arrow):
    """A lost message and the messages around it map to their own lines."""
    puml = f"@startuml\nA -> B: before\n{arrow}: lost\nA <- B: after\n@enduml"
    inner = _svg_inner(puml)
    diagram = Diagram.from_svg(inner, puml)

    assert [m.index for m in diagram.messages] == [1, 2, 3]
    assert get_message_text(puml, inner, _text_of(inner, "after")) == "after"
    assert get_message_text(puml, inner, _text_of(inner, "lost")) == "lost"

    result = delete_message(puml, inner, _text_of(inner, "after"))
    assert result.splitlines() == [
        "@startuml",
        "A -> B: before",
        f"{arrow}: lost",
        "@enduml",
    ]


def test_lost_message_endpoints():
    """``A ->x B`` is sent by A towards B; a lost self-message stays on A."""
    puml = "@startuml\nparticipant A\nparticipant B\nA ->x B: l\nB ->x B: s\n@enduml"
    diagram = Diagram.from_svg(_svg_inner(puml), puml)

    lost, lost_self = diagram.messages
    assert (lost.from_participant.name, lost.to_participant.name) == ("A", "B")
    assert (lost_self.from_participant.name, lost_self.to_participant.name) == (
        "B",
        "B",
    )


def test_destroy_marker_is_not_a_message():
    """A destroy ``X`` (also two width-2 lines) doesn't shift the messages."""
    puml = (
        "@startuml\nA -> B: one\nactivate B\nB -> A: two\ndestroy B\n"
        "A -> A: three\nA -> B: four\n@enduml"
    )
    diagram = Diagram.from_svg(_svg_inner(puml), puml)

    assert [m.message for m in diagram.messages] == ["one", "two", "three", "four"]
    assert [m.index for m in diagram.messages] == [1, 3, 5, 6]


# Arrows whose head PlantUML draws as lines, not a polygon (open ``>>`` heads
# and ``\\``/``/`` half heads), plus a half head that is a polygon (``-/``).
LINE_HEAD_ARROWS = [
    "A ->> B",
    "A -->> B",
    "A <<- B",
    "A -[#red]>> B",
    "A <<->> B",
    "A -\\\\ B",
    "A -/ B",
    "A -// B",
    "A \\\\- B",
    "A //-- B",
    "A -//o B",
    "A ->> A",
    "A -\\\\ A",
]


@pytest.mark.parametrize("arrow", LINE_HEAD_ARROWS)
def test_line_head_message_keeps_later_messages_aligned(arrow):
    """Open and half arrowheads are messages too, so later ones stay aligned
    and the message itself can be edited and deleted."""
    puml = f"@startuml\nA -> B: before\n{arrow}: odd\nA <- B: after\n@enduml"
    inner = _svg_inner(puml)
    diagram = Diagram.from_svg(inner, puml)

    assert [m.index for m in diagram.messages] == [1, 2, 3]
    assert get_message_text(puml, inner, _text_of(inner, "odd")) == "odd"
    assert get_message_text(puml, inner, _text_of(inner, "after")) == "after"

    result = delete_message(puml, inner, _text_of(inner, "odd"))
    assert result.splitlines() == [
        "@startuml",
        "A -> B: before",
        "A <- B: after",
        "@enduml",
    ]


def test_open_head_message_endpoints():
    """``A ->> B`` goes from A to B, ``A <<- B`` from B to A."""
    puml = "@startuml\nparticipant A\nparticipant B\nA ->> B: f\nA <<- B: r\n@enduml"
    forward, reverse = Diagram.from_svg(_svg_inner(puml), puml).messages
    assert (forward.from_participant.name, forward.to_participant.name) == ("A", "B")
    assert (reverse.from_participant.name, reverse.to_participant.name) == ("B", "A")


def test_line_head_arrow_is_offered_as_other_arrow():
    """The Edit Message dialog gets the arrow for its fifth button, and an
    edit with no arrow chosen keeps it."""
    puml = "@startuml\nparticipant A\nparticipant B\nA -[#red]>> B: <color:red>odd</color>\n@enduml"
    inner = _svg_inner(puml)
    element = _text_of(inner, "odd")

    label = get_message_label(puml, inner, element)
    assert (label.text, label.arrow, label.other_arrow, label.color) == (
        "odd",
        "",
        "->>",
        "red",
    )
    result = edit_message_text(puml, inner, element, "new", arrow="")
    assert result.splitlines()[3] == "A -[#red]>> B: <color:red>new</color>"
