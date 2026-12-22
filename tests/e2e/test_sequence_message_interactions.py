# SPDX-License-Identifier: MIT
#
# MIT License
#
# Copyright (c) 2026 Ericsson

"""End-to-end probes for sequence message hover and context-menu behavior."""

import pytest
from playwright.sync_api import expect

from .test_sequence_box import SETUP_BOX
from .test_sequence_note_menu import _open_sequence_demo, _right_click_lifeline


def _choose_arrow(page, entry):
    """Pick an arrow from the open lifeline menu: "Add Message", then `entry`."""
    page.click("#seq-addMessage")
    page.click(entry)


def _probe_message_interaction(page, mode):
    return page.evaluate(
        """(mode) => {
            isAddMessageActive = false;
            isAddActivationActive = false;
            isAddGroupActive = false;
            isAddNoteActive = false;
            lastclickedsvgelement = 'unchanged';
            document.getElementById('message-menu').style.display = 'none';

            if (mode === 'message') {
                isAddMessageActive = true;
            } else if (mode === 'activation') {
                isAddActivationActive = true;
            } else if (mode === 'group') {
                isAddGroupActive = true;
            } else if (mode === 'note') {
                isAddNoteActive = true;
            }

            const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
            const message = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            message.setAttribute('style', 'stroke:#181818;stroke-width:1.0;');
            message.setAttribute('y1', '40');
            svg.appendChild(message);
            // The diagram-side hover bolds the whole message via sequenceRowMap,
            // which setupMessageHandlers builds from messagePositions (always
            // populated before setup in a real render). Reset the shared hover
            // state so leftover entries from other tests can't leak in.
            messagePositions = [{cy: 40, index: 1, text: 'm'}];
            sequenceRowMap = new Map();
            sequenceHighlighted = [];
            sequenceDiagramHover = [];
            setupMessageHandlers([message], svg);

            const initialState = {
                fontWeight: message.style.fontWeight,
                strokeWidth: message.style.strokeWidth
            };

            message.dispatchEvent(new MouseEvent('mouseover', {bubbles: true}));
            const hoverState = {
                fontWeight: message.style.fontWeight,
                strokeWidth: message.style.strokeWidth
            };

            message.dispatchEvent(new MouseEvent('contextmenu', {
                bubbles: true,
                cancelable: true,
                pageX: 10,
                pageY: 20
            }));

            const menuDisplay = document.getElementById('message-menu').style.display;
            const lastClickedChanged = lastclickedsvgelement === message;

            message.dispatchEvent(new MouseEvent('mouseout', {bubbles: true}));
            const afterMouseout = {
                fontWeight: message.style.fontWeight,
                strokeWidth: message.style.strokeWidth
            };

            isAddMessageActive = false;
            isAddActivationActive = false;
            isAddGroupActive = false;
            isAddNoteActive = false;

            return {
                sequenceAddMode: isSequenceAddMode(),
                initialState,
                hoverState,
                afterMouseout,
                menuDisplay,
                lastClickedChanged
            };
        }""",
        mode,
    )


class TestSequenceMessageInteractions:
    def test_normal_mode_enables_hover_and_context_menu(self, app_url, page):
        result = _probe_message_interaction(page, "normal")

        assert result["hoverState"]["fontWeight"] == "bold"
        assert result["hoverState"]["strokeWidth"] == "2"
        assert result["menuDisplay"] == "block"
        assert result["lastClickedChanged"] is True
        # Mouseout restores the original style attribute (stroke-width:1.0),
        # which the CSSOM serializes as "1"
        assert result["afterMouseout"]["fontWeight"] == ""
        assert result["afterMouseout"]["strokeWidth"] == "1"

    def test_message_add_mode_disables_message_hover_and_context_menu(
        self, app_url, page
    ):
        result = _probe_message_interaction(page, "message")

        assert result["hoverState"] == result["initialState"]
        assert result["menuDisplay"] == "none"
        assert result["lastClickedChanged"] is False

    def test_activation_add_mode_disables_message_hover_and_context_menu(
        self, app_url, page
    ):
        result = _probe_message_interaction(page, "activation")

        assert result["hoverState"] == result["initialState"]
        assert result["menuDisplay"] == "none"
        assert result["lastClickedChanged"] is False

    def test_group_add_mode_disables_message_hover_and_context_menu(
        self, app_url, page
    ):
        result = _probe_message_interaction(page, "group")

        assert result["hoverState"] == result["initialState"]
        assert result["menuDisplay"] == "none"
        assert result["lastClickedChanged"] is False

    def test_note_add_mode_disables_message_hover_and_context_menu(self, app_url, page):
        result = _probe_message_interaction(page, "note")

        assert result["hoverState"] == result["initialState"]
        assert result["menuDisplay"] == "none"
        assert result["lastClickedChanged"] is False

    def test_context_menu_returns_after_add_mode_is_cancelled(self, app_url, page):
        result = page.evaluate("""() => {
            isAddMessageActive = true;
            lastclickedsvgelement = 'unchanged';
            document.getElementById('message-menu').style.display = 'none';

            const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
            const message = document.createElementNS('http://www.w3.org/2000/svg', 'line');
            message.setAttribute('style', 'stroke:#181818;stroke-width:1.0;');
            message.setAttribute('y1', '40');
            svg.appendChild(message);
            // The diagram-side hover bolds the whole message via sequenceRowMap,
            // which setupMessageHandlers builds from messagePositions (always
            // populated before setup in a real render). Reset the shared hover
            // state so leftover entries from other tests can't leak in.
            messagePositions = [{cy: 40, index: 1, text: 'm'}];
            sequenceRowMap = new Map();
            sequenceHighlighted = [];
            sequenceDiagramHover = [];
            setupMessageHandlers([message], svg);

            cancelMessageAddMode();
            message.dispatchEvent(new MouseEvent('mouseover', {bubbles: true}));
            message.dispatchEvent(new MouseEvent('contextmenu', {
                bubbles: true,
                cancelable: true,
                pageX: 10,
                pageY: 20
            }));

            return {
                fontWeight: message.style.fontWeight,
                strokeWidth: message.style.strokeWidth,
                menuDisplay: document.getElementById('message-menu').style.display,
                lastClickedChanged: lastclickedsvgelement === message
            };
        }""")

        assert result["fontWeight"] == "bold"
        assert result["strokeWidth"] == "2"
        assert result["menuDisplay"] == "block"
        assert result["lastClickedChanged"] is True


class TestSequenceGroupLockedY:
    def test_group_type_selection_immediately_locks_start_and_shows_ghost(
        self, app_url, page
    ):
        result = page.evaluate("""() => {
            groupOperationEventListeners();
            document.getElementById('colb').innerHTML =
                '<svg viewBox="0 0 300 200"><g></g></svg>';
            messagePositions = [
                {cy: 40, index: 3, text: 'm1'},
                {cy: 80, index: 4, text: 'm2'},
                {cy: 120, index: 5, text: 'm3'}
            ];
            firstClickCoordinates = [100, 76];
            messageOrigin = {cx: 100, y: 76, name: 'Alice'};
            cancelGroupAddMode();

            document.querySelector('#seq-group-type-menu [data-group-type="loop"]')
                .dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true}));

            return {
                active: isAddGroupActive,
                origin: groupOrigin,
                type: selectedGroupType,
                ghostAttached: Boolean(ghostGroupBox && ghostGroupBox.parentNode),
                ghostY: ghostGroupBox && ghostGroupBox.getAttribute('y'),
                ghostHeight: ghostGroupBox && ghostGroupBox.getAttribute('height')
            };
        }""")

        assert result["active"] is True
        assert result["origin"] == {"startMessageIndex": 4, "startCy": 80}
        assert result["type"] == "loop"
        assert result["ghostAttached"] is True
        assert result["ghostY"] == "55"
        assert result["ghostHeight"] == "50"

    def test_group_mousemove_keeps_start_locked_and_updates_current_end(
        self, app_url, page
    ):
        result = page.evaluate("""() => {
            document.getElementById('colb').innerHTML =
                '<svg viewBox="0 0 300 200"><g></g></svg>';
            const svg = document.querySelector('#colb svg');
            messagePositions = [
                {cy: 40, index: 3, text: 'm1'},
                {cy: 80, index: 4, text: 'm2'},
                {cy: 120, index: 5, text: 'm3'}
            ];
            firstClickCoordinates = [100, 76];
            messageOrigin = {cx: 100, y: 76, name: 'Alice'};
            cancelGroupAddMode();
            startGroupAddModeFromContext('alt');

            handleGroupMouseMove(svg, 122);
            const expanded = {
                origin: groupOrigin,
                y: ghostGroupBox.getAttribute('y'),
                height: ghostGroupBox.getAttribute('height')
            };

            handleGroupMouseMove(svg, 42);
            const shrunkBack = {
                origin: groupOrigin,
                y: ghostGroupBox.getAttribute('y'),
                height: ghostGroupBox.getAttribute('height')
            };
            cancelGroupAddMode();
            return {expanded, shrunkBack};
        }""")

        assert result["expanded"]["origin"] == {"startMessageIndex": 4, "startCy": 80}
        assert result["expanded"]["y"] == "55"
        assert result["expanded"]["height"] == "90"
        assert result["shrunkBack"]["origin"] == {"startMessageIndex": 4, "startCy": 80}
        assert result["shrunkBack"]["y"] == "15"
        assert result["shrunkBack"]["height"] == "90"

    def test_group_click_confirms_current_range_and_opens_label_modal(
        self, app_url, page
    ):
        result = page.evaluate("""() => {
            document.getElementById('colb').innerHTML =
                '<svg viewBox="0 0 300 200"><g></g></svg>';
            messagePositions = [
                {cy: 40, index: 3, text: 'm1'},
                {cy: 80, index: 4, text: 'm2'},
                {cy: 120, index: 5, text: 'm3'}
            ];
            firstClickCoordinates = [100, 76];
            messageOrigin = {cx: 100, y: 76, name: 'Alice'};
            cancelGroupAddMode();
            startGroupAddModeFromContext('alt');

            handleGroupClick(new MouseEvent('click'), 122);
            const submit = document.getElementById('seq-submit-group');
            const state = {
                active: isAddGroupActive,
                origin: groupOrigin,
                ghostAttached: Boolean(ghostGroupBox && ghostGroupBox.parentNode),
                title: document.querySelector('#seq-group-modalForm .modal-title').textContent,
                startIndex: submit.dataset.startIndex,
                endIndex: submit.dataset.endIndex,
                type: selectedGroupType
            };
            $('#seq-group-modalForm').modal('hide');
            selectedGroupType = '';
            return state;
        }""")

        assert result["active"] is False
        assert result["origin"] is None
        assert result["ghostAttached"] is False
        assert result["title"] == "Add alt"
        assert result["startIndex"] == "4"
        assert result["endIndex"] == "5"
        assert result["type"] == "alt"

    def test_escape_clears_group_add_mode_and_ghost(self, app_url, page):
        result = page.evaluate("""() => {
            groupOperationEventListeners();
            document.getElementById('colb').innerHTML =
                '<svg viewBox="0 0 300 200"><g></g></svg>';
            messagePositions = [{cy: 80, index: 4, text: 'm2'}];
            firstClickCoordinates = [100, 76];
            messageOrigin = {cx: 100, y: 76, name: 'Alice'};
            cancelGroupAddMode();
            startGroupAddModeFromContext('group');

            document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape'}));

            return {
                active: isAddGroupActive,
                origin: groupOrigin,
                type: selectedGroupType,
                ghostAttached: Boolean(ghostGroupBox && ghostGroupBox.parentNode)
            };
        }""")

        assert result["active"] is False
        assert result["origin"] is None
        assert result["type"] == ""
        assert result["ghostAttached"] is False

    def test_group_type_selection_without_context_does_not_enter_add_mode(
        self, app_url, page
    ):
        result = page.evaluate("""() => {
            document.getElementById('colb').innerHTML =
                '<svg viewBox="0 0 300 200"><g></g></svg>';
            messagePositions = [{cy: 80, index: 4, text: 'm2'}];
            firstClickCoordinates = null;
            messageOrigin = null;
            cancelGroupAddMode();

            const started = startGroupAddModeFromContext('opt');

            return {
                started: started,
                active: isAddGroupActive,
                origin: groupOrigin,
                type: selectedGroupType,
                ghostAttached: Boolean(ghostGroupBox && ghostGroupBox.parentNode)
            };
        }""")

        assert result["started"] is False
        assert result["active"] is False
        assert result["origin"] is None
        assert result["type"] == ""
        assert result["ghostAttached"] is False


class TestAddMessageColor:
    """The Add message modal offers the color selector (not only Edit), and a
    chosen color is applied to both the arrow and the text."""

    def test_add_message_with_color(self, app_url, page):
        _open_sequence_demo(page)
        _right_click_lifeline(page, lifeline_index=0)
        _choose_arrow(page, "#addMessageSolid")

        # Click Bob's lifeline just below his header box (on-screen rect, so
        # panzoom's transform is already accounted for).
        x, y = page.evaluate(
            """() => {
                const cx = participantLifelines[1].cx;
                const box = Array.from(document.querySelectorAll('#colb svg rect'))
                    .filter(r => r.hasAttribute('rx') && Math.abs(
                        parseFloat(r.getAttribute('x')) +
                        parseFloat(r.getAttribute('width')) / 2 - cx) <= 3)
                    .map(r => r.getBoundingClientRect())
                    .sort((a, b) => a.top - b.top)[0];
                return [box.x + box.width / 2, box.bottom + 15];
            }"""
        )
        page.mouse.click(x, y)
        page.wait_for_selector("#participant-modalForm.show", timeout=15000)

        assert page.is_visible("#participant-message-color-select")
        assert page.input_value("#participant-message-color-select") == "none"

        page.select_option("#participant-message-color-select", "Red")
        page.fill("#participant-message-text", "colored")
        page.click("#submit-participant-message")
        page.wait_for_function(
            "() => editor.session.getValue().includes('colored')", timeout=15000
        )
        assert (
            "Alice -[#Red]> Bob: <color:Red>colored</color>"
            in page.evaluate("editor.session.getValue()").splitlines()
        )


# A long message label pushes Bob far from Alice, so points between the
# lifelines are well outside LIFELINE_TOLERANCE.
_WIDE_PUML = (
    "@startuml\\nparticipant Alice\\nparticipant Bob\\n"
    "Alice -> Bob: a deliberately long message label to spread the lifelines\\n"
    "@enduml"
)

# Maps a diagram (svg user-space) point to client coordinates.
_TO_CLIENT_JS = """([x, y]) => {
    const svg = document.querySelector('#colb svg');
    const pt = svg.createSVGPoint();
    pt.x = x; pt.y = y;
    const s = pt.matrixTransform(svg.getScreenCTM());
    return [s.x, s.y];
}"""


class _WideDiagramHelpers:
    def _load_wide_diagram(self, page):
        # The default demo renders once on load and can clobber our diagram;
        # retry until the two lifelines and the one message are present.
        for _ in range(12):
            page.evaluate(f"() => editor.session.setValue('{_WIDE_PUML}')")
            page.wait_for_timeout(2500)
            ready = page.evaluate("""() =>
                participantLifelines.map(l => l.name).join() === 'Alice,Bob'
                && messagePositions.length === 1""")
            if ready:
                break
        else:
            raise AssertionError("wide sequence diagram never rendered")
        alice, bob = page.evaluate("() => participantLifelines")
        # Guard the test premise: the lifelines are far apart.
        assert bob["cx"] - alice["cx"] > 100
        return alice, bob

    def _move_to(self, page, x, y):
        cx, cy = page.evaluate(_TO_CLIENT_JS, [x, y])
        page.mouse.move(cx, cy)

    def _enter_add_message_mode(self, page, alice, entry="#addMessageSolid"):
        mid_y = (alice["yTop"] + alice["yBottom"]) / 2
        cx, cy = page.evaluate(_TO_CLIENT_JS, [alice["cx"], mid_y])
        page.mouse.click(cx, cy, button="right")
        _choose_arrow(page, entry)
        assert page.evaluate("() => isAddMessageActive") is True

    def _ghost_state(self, page):
        return page.evaluate("""() => {
            const attached = (el) => Boolean(el && el.parentNode);
            // x of the first polygon point, i.e. the arrowhead tip.
            const tipX = (el) => el && parseFloat(el.getAttribute('points'));
            return {
                line: attached(ghostLine),
                self: attached(ghostSelfPath),
                head: attached(ghostArrow),
                tail: attached(ghostArrowTail),
                headTipX: tipX(ghostArrow),
                tailTipX: tipX(ghostArrowTail),
                dash: ghostLine && ghostLine.getAttribute('stroke-dasharray'),
                x1: ghostLine && parseFloat(ghostLine.getAttribute('x1')),
                x2: ghostLine && parseFloat(ghostLine.getAttribute('x2')),
                y1: ghostLine && parseFloat(ghostLine.getAttribute('y1'))
            };
        }""")


class TestGhostMessageSnapsToClosestLifeline(_WideDiagramHelpers):
    def test_ghost_snaps_to_far_lifeline(self, app_url, page):
        alice, bob = self._load_wide_diagram(page)
        self._enter_add_message_mode(page, alice)

        # 70% of the way to Bob: far from both lifelines, but closer to Bob.
        x = alice["cx"] + 0.7 * (bob["cx"] - alice["cx"])
        self._move_to(page, x, (bob["yTop"] + bob["yBottom"]) / 2)

        ghost = self._ghost_state(page)
        assert ghost["line"] is True
        assert ghost["x1"] == alice["cx"]
        assert ghost["x2"] == bob["cx"]

    def test_ghost_is_self_message_when_origin_is_closest(self, app_url, page):
        alice, bob = self._load_wide_diagram(page)
        self._enter_add_message_mode(page, alice)

        x = alice["cx"] + 0.3 * (bob["cx"] - alice["cx"])
        self._move_to(page, x, (alice["yTop"] + alice["yBottom"]) / 2)

        ghost = self._ghost_state(page)
        assert ghost["self"] is True
        assert ghost["line"] is False

    def test_ghost_y_is_clamped_above_lifeline(self, app_url, page):
        alice, bob = self._load_wide_diagram(page)
        self._enter_add_message_mode(page, alice)

        self._move_to(page, bob["cx"] - 40, bob["yTop"] - 10)

        ghost = self._ghost_state(page)
        assert ghost["line"] is True
        assert ghost["x2"] == bob["cx"]
        assert ghost["y1"] == bob["yTop"]

    def test_normal_mode_indicator_keeps_tolerance(self, app_url, page):
        alice, bob = self._load_wide_diagram(page)

        x = alice["cx"] + 0.5 * (bob["cx"] - alice["cx"])
        self._move_to(page, x, (alice["yTop"] + alice["yBottom"]) / 2)

        attached = page.evaluate(
            "() => Boolean(indicatorCircle && indicatorCircle.parentNode)"
        )
        assert attached is False

    def test_click_far_from_lifeline_adds_message_to_ghost_target(self, app_url, page):
        alice, bob = self._load_wide_diagram(page)
        self._enter_add_message_mode(page, alice)

        y = (bob["yTop"] + bob["yBottom"]) / 2
        x = alice["cx"] + 0.7 * (bob["cx"] - alice["cx"])
        cx, cy = page.evaluate(_TO_CLIENT_JS, [x, y])
        page.mouse.move(cx, cy)
        page.mouse.click(cx, cy)

        page.wait_for_selector("#participant-modalForm", state="visible")
        state = page.evaluate("""() => ({
            title: document.querySelector('#participant-modalForm .modal-title').textContent,
            second: secondClickCoordinates,
            first: firstClickCoordinates
        })""")
        assert state["title"] == "Add message from Alice to Bob"
        assert state["second"][0] == bob["cx"]
        assert state["first"][0] == alice["cx"]
        assert bob["yTop"] <= state["second"][1] <= bob["yBottom"]

        page.fill("#participant-message-text", "far click")
        page.click("#submit-participant-message")
        page.wait_for_function(
            "() => editor.session.getValue().includes('Alice -> Bob: far click')",
            timeout=15000,
        )


_ARROW_ENTRIES = (
    "addMessageSolid",
    "addMessageDashed",
    "addMessageBidirectional",
    "addMessageBidirectionalDashed",
)
_LIFELINE_ENTRIES = (
    "seq-addMessage",
    "seq-addActivation",
    "seq-addNote",
    "seq-addGroup",
)


def _display(page, element_id):
    return page.evaluate(
        "(id) => document.getElementById(id).style.display", element_id
    )


class TestAddMessageMenu:
    def test_lifeline_menu_has_one_add_message_entry(self, app_url, page):
        _open_sequence_demo(page)
        _right_click_lifeline(page, lifeline_index=0)

        entries = page.locator("#sequence-menu a.dropdown-item", has_text="Message")
        expect(entries).to_have_count(1)
        expect(entries).to_have_id("seq-addMessage")
        expect(entries).to_be_visible()
        for entry in _ARROW_ENTRIES:
            expect(page.locator(f"#sequence-menu #{entry}")).to_have_count(0)

    def test_add_message_opens_arrow_menu_in_place(self, app_url, page):
        _open_sequence_demo(page)
        _right_click_lifeline(page, lifeline_index=0)
        page.click("#seq-addMessage")

        expect(page.locator("#seq-message-type-menu")).to_be_visible()
        expect(page.locator("#sequence-menu")).to_be_hidden()
        ids = page.evaluate("""() => Array.from(
            document.querySelectorAll('#seq-message-type-menu a.dropdown-item')
        ).map((a) => a.id)""")
        assert ids == list(_ARROW_ENTRIES)
        # Forward icons have one arrowhead, bidirectional ones one at each end.
        heads = page.evaluate("""() => Array.from(
            document.querySelectorAll('#seq-message-type-menu a.dropdown-item')
        ).map((a) => [a.textContent.includes('\\u25C0'),
                      a.textContent.includes('\\u25B6')])""")
        assert heads == [[False, True], [False, True], [True, True], [True, True]]
        position = page.evaluate("""() => {
            const seq = document.getElementById('sequence-menu').style;
            const typ = document.getElementById('seq-message-type-menu').style;
            return [seq.left, seq.top, typ.left, typ.top];
        }""")
        assert position[:2] == position[2:]
        assert page.evaluate("() => isAddMessageActive") is False

    def test_lifeline_entries_hide_inside_box_off_lifeline(self, app_url, page):
        displays = page.evaluate(
            """([setup, ids]) => {
                const {svg, boxRect} = eval('(' + setup + ')')();
                setupBoxHandlers(document.querySelectorAll('#colb svg *'));
                participantLifelines = [];  // no lifeline near the click

                // A point inside the box (x[10..70], y[6..126]); stub the
                // screen->svg transform.
                const realTransform = svgPointFromEvent;
                svgPointFromEvent = () => ({x: 40, y: 60});
                try {
                    backgroundContextMenu(
                        {preventDefault() {}, target: boxRect, pageX: 5, pageY: 5},
                        svg);
                } finally {
                    svgPointFromEvent = realTransform;
                }
                return Object.fromEntries(ids.map((id) => [
                    id, document.getElementById(id).closest('li').style.display
                ]));
            }""",
            [SETUP_BOX, list(_LIFELINE_ENTRIES)],
        )

        assert displays == {entry: "none" for entry in _LIFELINE_ENTRIES}


class TestArrowMenuDismiss(_WideDiagramHelpers):
    def _open_arrow_menu(self, page, alice):
        mid_y = (alice["yTop"] + alice["yBottom"]) / 2
        cx, cy = page.evaluate(_TO_CLIENT_JS, [alice["cx"], mid_y])
        page.mouse.click(cx, cy, button="right")
        page.click("#seq-addMessage")
        expect(page.locator("#seq-message-type-menu")).to_be_visible()

    def _assert_not_in_add_mode(self, page, alice, bob):
        assert _display(page, "seq-message-type-menu") == "none"
        assert page.evaluate("() => isAddMessageActive") is False
        # Moving toward Bob would draw the ghost arrow in message-add mode.
        x = alice["cx"] + 0.7 * (bob["cx"] - alice["cx"])
        self._move_to(page, x, (bob["yTop"] + bob["yBottom"]) / 2)
        ghost = self._ghost_state(page)
        assert ghost["line"] is False
        assert ghost["self"] is False
        assert ghost["head"] is False

    def test_escape_closes_arrow_menu(self, app_url, page):
        alice, bob = self._load_wide_diagram(page)
        self._open_arrow_menu(page, alice)

        page.keyboard.press("Escape")

        self._assert_not_in_add_mode(page, alice, bob)

    def test_outside_click_closes_arrow_menu(self, app_url, page):
        alice, bob = self._load_wide_diagram(page)
        self._open_arrow_menu(page, alice)

        # The code editor is outside the diagram, so the menu can't cover it.
        page.click("#editor")

        self._assert_not_in_add_mode(page, alice, bob)


class TestBidirectionalGhostArrow(_WideDiagramHelpers):
    def _move_toward_bob(self, page, alice, bob, fraction):
        x = alice["cx"] + fraction * (bob["cx"] - alice["cx"])
        self._move_to(page, x, (bob["yTop"] + bob["yBottom"]) / 2)

    @pytest.mark.parametrize(
        ("entry", "dash"),
        [
            ("#addMessageBidirectional", "none"),
            ("#addMessageBidirectionalDashed", "4,4"),
        ],
    )
    def test_bidirectional_ghost_has_two_heads(self, app_url, page, entry, dash):
        alice, bob = self._load_wide_diagram(page)
        self._enter_add_message_mode(page, alice, entry)
        self._move_toward_bob(page, alice, bob, 0.7)

        ghost = self._ghost_state(page)
        assert ghost["line"] is True
        assert ghost["dash"] == dash
        assert ghost["head"] is True
        assert ghost["tail"] is True
        assert ghost["headTipX"] == bob["cx"]
        assert ghost["tailTipX"] == alice["cx"]

        page.keyboard.press("Escape")

        ghost = self._ghost_state(page)
        assert page.evaluate("() => isAddMessageActive") is False
        assert ghost["line"] is False
        assert ghost["head"] is False
        assert ghost["tail"] is False

    @pytest.mark.parametrize(
        ("entry", "dash"),
        [("#addMessageSolid", "none"), ("#addMessageDashed", "4,4")],
    )
    def test_forward_ghost_keeps_one_head(self, app_url, page, entry, dash):
        alice, bob = self._load_wide_diagram(page)
        self._enter_add_message_mode(page, alice, entry)
        self._move_toward_bob(page, alice, bob, 0.7)

        ghost = self._ghost_state(page)
        assert ghost["line"] is True
        assert ghost["dash"] == dash
        assert ghost["head"] is True
        assert ghost["headTipX"] == bob["cx"]
        assert ghost["tail"] is False

    def test_ghost_hidden_and_click_ignored_over_origin(self, app_url, page):
        alice, bob = self._load_wide_diagram(page)
        self._enter_add_message_mode(page, alice, "#addMessageBidirectional")

        # First show the two-headed ghost, then move back over Alice.
        self._move_toward_bob(page, alice, bob, 0.7)
        assert self._ghost_state(page)["tail"] is True
        self._move_toward_bob(page, alice, bob, 0.3)

        ghost = self._ghost_state(page)
        assert ghost["line"] is False
        assert ghost["self"] is False
        assert ghost["head"] is False
        assert ghost["tail"] is False

        x = alice["cx"] + 0.3 * (bob["cx"] - alice["cx"])
        cx, cy = page.evaluate(
            _TO_CLIENT_JS, [x, (alice["yTop"] + alice["yBottom"]) / 2]
        )
        page.mouse.click(cx, cy)
        page.wait_for_timeout(500)

        assert page.is_visible("#participant-modalForm") is False
        assert page.evaluate("() => isAddMessageActive") is True
        page.keyboard.press("Escape")
