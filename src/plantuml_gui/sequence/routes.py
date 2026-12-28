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

from typing import Callable, Tuple

from flask import Blueprint, jsonify, request

from .activation import add_activation, delete_activation
from .box import add_box, delete_box, edit_box, get_box_label
from .errors import user_message
from .group import add_else, add_group, delete_group, get_group_label, rename_group
from .message import (
    add_message,
    delete_message,
    edit_message_text,
    get_message_label,
)
from .note import add_note, delete_note, edit_note, get_note_text_and_type
from .pages import clamp_page, mask_other_pages, page_boundaries, unmask
from .participant import (
    add_participant,
    delete_participant,
    edit_participant_name,
    get_participant_name,
)
from .positions import get_sequence_positions

sequence_bp = Blueprint("sequence", __name__)


def _page_view(puml: str, data: dict) -> Tuple[str, Callable[[str], str]]:
    """Narrow ``puml`` to the page the request was made on.

    Element modules match the clicked SVG element to the puml by counting
    elements, and the frontend only sends the current page's SVG, so the other
    pages' lines are masked out (see pages.py). Returns the masked puml and a
    function that restores the hidden lines in the module's edited result.
    A request without ``page`` is matched against the first page.
    """
    masked, originals = mask_other_pages(puml, clamp_page(puml, data.get("page", 0)))
    return masked, lambda result: unmask(result, originals)


@sequence_bp.route("/addParticipant", methods=["POST"])
def addparticipant():
    data = request.get_json()
    puml = data["plantuml"]
    svg = data["svg"]
    svgelement = data["svgelement"]
    direction = data["direction"]
    return jsonify({"plantuml": add_participant(puml, svg, svgelement, direction)})


@sequence_bp.route("/addMessage", methods=["POST"])
def addmessage():
    data = request.get_json()
    puml = data["plantuml"]
    puml, restore = _page_view(puml, data)
    svg = data["svg"]
    message = data["message"]
    firstcoordinates = data["firstcoordinates"]
    secondcoordinates = data["secondcoordinates"]
    arrow_type = data.get("arrowtype", "->")
    color = data.get("color")
    return jsonify(
        {
            "plantuml": restore(
                add_message(
                    puml,
                    svg,
                    message,
                    firstcoordinates,
                    secondcoordinates,
                    arrow_type,
                    color,
                )
            )
        }
    )


@sequence_bp.route("/addActivation", methods=["POST"])
def addactivation():
    data = request.get_json()
    puml = data["plantuml"]
    participant = data["participant"]
    start_index = data["startMessageIndex"]
    end_index = data["endMessageIndex"]
    end_type = data["endType"]
    return jsonify(
        {
            "plantuml": add_activation(
                puml, participant, start_index, end_index, end_type
            )
        }
    )


@sequence_bp.route("/deleteActivation", methods=["POST"])
def deleteactivation():
    data = request.get_json()
    puml = data["plantuml"]
    puml, restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    return jsonify({"plantuml": restore(delete_activation(puml, svg, svgelement))})


@sequence_bp.route("/getParticipantName", methods=["POST"])
def getparticipantname():
    data = request.get_json()
    puml = data["plantuml"]
    svg = data["svg"]
    svgelement = data["svgelement"]
    return jsonify({"name": get_participant_name(puml, svg, svgelement)})


@sequence_bp.route("/editParticipantName", methods=["POST"])
def editparticipantname():
    data = request.get_json()
    puml = data["plantuml"]
    svg = data["svg"]
    name = data["name"]
    svgelement = data["svgelement"]
    return jsonify({"plantuml": edit_participant_name(puml, svg, name, svgelement)})


@sequence_bp.route("/deleteParticipant", methods=["POST"])
def deleteparticipant():
    data = request.get_json()
    puml = data["plantuml"]
    svg = data["svg"]
    svgelement = data["svgelement"]
    return jsonify({"plantuml": delete_participant(puml, svg, svgelement)})


@sequence_bp.route("/getSequencePositions", methods=["POST"])
def getsequencepositions():
    data = request.get_json()
    full_puml = data["plantuml"]
    puml, _restore = _page_view(full_puml, data)
    svg = data["svg"]
    positions = get_sequence_positions(puml, svg)
    # Lets the frontend tell which page an editor line is on (cursor sync).
    positions["pageBoundaries"] = page_boundaries(full_puml)
    return jsonify(positions)


@sequence_bp.route("/getMessageText", methods=["POST"])
def getmessagetext():
    data = request.get_json()
    puml = data["plantuml"]
    puml, _restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    label = get_message_label(puml, svg, svgelement)
    return jsonify(
        {
            "text": label.text,
            "color": label.color,
            "arrow": label.arrow,
            "isSelf": label.is_self,
            "otherArrow": label.other_arrow,
        }
    )


@sequence_bp.route("/editMessageText", methods=["POST"])
def editmessagetext():
    data = request.get_json()
    puml = data["plantuml"]
    puml, restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    text = data["text"]
    color = data.get("color")
    arrow = data.get("arrow")
    return jsonify(
        {
            "plantuml": restore(
                edit_message_text(puml, svg, svgelement, text, color, arrow)
            )
        }
    )


@sequence_bp.route("/deleteMessage", methods=["POST"])
def deletemessage():
    data = request.get_json()
    puml = data["plantuml"]
    puml, restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    return jsonify({"plantuml": restore(delete_message(puml, svg, svgelement))})


@sequence_bp.route("/addNote", methods=["POST"])
def addnote():
    data = request.get_json()
    puml = data["plantuml"]
    puml, restore = _page_view(puml, data)
    svg = data["svg"]
    participant = data["participant"]
    placement = data["placement"]
    text = data["text"]
    y_position = data["yPosition"]
    x_position = data.get("xPosition")
    second_participant = data.get("secondParticipant")
    note_type = data.get("noteType")
    return jsonify(
        {
            "plantuml": restore(
                add_note(
                    puml,
                    svg,
                    participant,
                    placement,
                    text,
                    y_position,
                    second_participant,
                    x_position,
                    note_type,
                )
            )
        }
    )


@sequence_bp.route("/getSeqNoteText", methods=["POST"])
def getseqnotetext():
    data = request.get_json()
    puml = data["plantuml"]
    puml, _restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    text, note_type, color = get_note_text_and_type(puml, svg, svgelement)
    return jsonify(
        {
            "text": text,
            "noteType": note_type,
            "color": color,
        }
    )


@sequence_bp.route("/editSeqNote", methods=["POST"])
def editseqnote():
    data = request.get_json()
    puml = data["plantuml"]
    puml, restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    text = data["text"]
    note_type = data.get("noteType")
    color = data.get("color")
    return jsonify(
        {"plantuml": restore(edit_note(puml, svg, svgelement, text, note_type, color))}
    )


@sequence_bp.route("/deleteSeqNote", methods=["POST"])
def deleteseqnote():
    data = request.get_json()
    puml = data["plantuml"]
    puml, restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    return jsonify({"plantuml": restore(delete_note(puml, svg, svgelement))})


@sequence_bp.route("/addGroup", methods=["POST"])
def addgroup():
    data = request.get_json()
    puml = data["plantuml"]
    group_type = data["groupType"]
    label = data["label"]
    start_message_index = data["startMessageIndex"]
    end_message_index = data["endMessageIndex"]
    try:
        result = add_group(
            puml, group_type, label, start_message_index, end_message_index
        )
    except ValueError as e:
        return jsonify({"error": user_message(e)}), 400
    return jsonify({"plantuml": result})


@sequence_bp.route("/getSeqGroupLabel", methods=["POST"])
def getseqgrouplabel():
    data = request.get_json()
    puml = data["plantuml"]
    puml, _restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    return jsonify(get_group_label(puml, svg, svgelement))


@sequence_bp.route("/renameSeqGroup", methods=["POST"])
def renameseqgroup():
    data = request.get_json()
    puml = data["plantuml"]
    puml, restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    label = data["label"]
    return jsonify({"plantuml": restore(rename_group(puml, svg, svgelement, label))})


@sequence_bp.route("/addSeqElse", methods=["POST"])
def addseqelse():
    data = request.get_json()
    puml = data["plantuml"]
    puml, restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    before_line_index = data["beforeLineIndex"]
    label = data.get("label", "")
    try:
        result = add_else(puml, svg, svgelement, before_line_index, label)
    except ValueError as e:
        return jsonify({"error": user_message(e)}), 400
    return jsonify({"plantuml": restore(result)})


@sequence_bp.route("/deleteSeqGroup", methods=["POST"])
def deleteseqgroup():
    data = request.get_json()
    puml = data["plantuml"]
    puml, restore = _page_view(puml, data)
    svg = data["svg"]
    svgelement = data["svgelement"]
    return jsonify({"plantuml": restore(delete_group(puml, svg, svgelement))})


@sequence_bp.route("/addBox", methods=["POST"])
def addbox():
    data = request.get_json()
    puml = data["plantuml"]
    # Title and color are optional; the current UI creates a bare box.
    title = data.get("title", "")
    color = data.get("color", "none")
    start_index = data["startParticipantIndex"]
    end_index = data["endParticipantIndex"]
    try:
        result = add_box(puml, title, color, start_index, end_index)
    except ValueError as e:
        return jsonify({"error": user_message(e)}), 400
    return jsonify({"plantuml": result})


@sequence_bp.route("/deleteSeqBox", methods=["POST"])
def deleteseqbox():
    data = request.get_json()
    puml = data["plantuml"]
    svg = data["svg"]
    svgelement = data["svgelement"]
    return jsonify({"plantuml": delete_box(puml, svg, svgelement)})


@sequence_bp.route("/getSeqBoxLabel", methods=["POST"])
def getseqboxlabel():
    data = request.get_json()
    puml = data["plantuml"]
    svg = data["svg"]
    svgelement = data["svgelement"]
    return jsonify(get_box_label(puml, svg, svgelement))


@sequence_bp.route("/editSeqBox", methods=["POST"])
def editseqbox():
    data = request.get_json()
    puml = data["plantuml"]
    svg = data["svg"]
    svgelement = data["svgelement"]
    title = data.get("title", "")
    color = data.get("color", "none")
    return jsonify({"plantuml": edit_box(puml, svg, svgelement, title, color)})
