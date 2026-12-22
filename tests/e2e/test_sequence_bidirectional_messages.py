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

"""E2E tests for adding bidirectional messages through the lifeline menu and
for the arrow selector in the Edit Message dialog."""

import json
import re

from playwright.sync_api import expect

from .test_sequence_message_interactions import _choose_arrow
from .test_sequence_note_menu import _open_sequence_demo, _right_click_lifeline

# One message per arrow kind. `->o` stands in for an Other_Arrow: `->x` isn't
# clickable in the diagram because of a parser limitation outside this feature.
ARROWS_PUML = """@startuml
participant Alice
participant Bob
Alice -> Bob: fwd
Alice --> Bob: dash
Bob <-> Alice: both
Alice <--> Bob: dboth
Alice ->o Bob: circ
Alice -> Alice: selfie
@enduml"""


def _load(page, puml):
    page.evaluate(f"setPuml({json.dumps(puml)})")
    expect(page.locator("#colb svg")).to_contain_text("selfie")


def _lines(page):
    return page.evaluate("editor.session.getValue()").splitlines()


def _open_edit(page, text):
    page.locator("#colb text", has_text=re.compile(f"^{text}$")).click(button="right")
    expect(page.locator("#message-menu")).to_be_visible()
    page.click("#editMessage")
    expect(page.locator("#participant-message-text")).to_have_value(text)
    expect(page.locator("#participant-message-arrow-group")).to_be_visible()


def _close_modal(page):
    page.click("#participant-modalForm .close")
    expect(page.locator("#participant-modalForm")).to_be_hidden()


def _option(page, value):
    return page.locator(f'#participant-message-arrow-select option[value="{value}"]')


class TestAddBidirectionalMessage:
    def test_add_solid_bidirectional_through_modal(self, app_url, page):
        _open_sequence_demo(page)
        _right_click_lifeline(page, lifeline_index=0)
        _choose_arrow(page, "#addMessageBidirectional")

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

        # The arrow selector belongs to the edit flow only.
        expect(page.locator("#participant-message-arrow-group")).to_be_hidden()

        page.fill("#participant-message-text", "two way")
        page.click("#submit-participant-message")
        page.wait_for_function(
            "() => editor.session.getValue().includes('two way')", timeout=15000
        )
        assert "Alice <-> Bob: two way" in _lines(page)


class TestEditMessageArrowSelector:
    def test_preselects_each_managed_arrow(self, app_url, page):
        _load(page, ARROWS_PUML)
        select = page.locator("#participant-message-arrow-select")
        for text, arrow in [
            ("fwd", "->"),
            ("dash", "-->"),
            ("both", "<->"),
            ("dboth", "<-->"),
        ]:
            _open_edit(page, text)
            expect(select).to_have_value(arrow)
            # "Keep current" is only offered for an Other_Arrow.
            assert _option(page, "").evaluate("o => o.hidden") is True
            _close_modal(page)

    def test_other_arrow_shows_keep_current_and_keeps_arrow(self, app_url, page):
        _load(page, ARROWS_PUML)
        _open_edit(page, "circ")
        expect(page.locator("#participant-message-arrow-select")).to_have_value("")
        assert _option(page, "").evaluate("o => o.hidden") is False

        page.fill("#participant-message-text", "circle")
        page.click("#submit-participant-message")
        page.wait_for_function("editor.session.getValue().includes(': circle')")
        assert "Alice ->o Bob: circle" in _lines(page)

    def test_self_message_disables_bidirectional_options(self, app_url, page):
        _load(page, ARROWS_PUML)
        _open_edit(page, "selfie")
        expect(page.locator("#participant-message-arrow-select")).to_have_value("->")
        expect(_option(page, "<->")).to_be_disabled()
        expect(_option(page, "<-->")).to_be_disabled()
        expect(_option(page, "-->")).to_be_enabled()
        _close_modal(page)

        # The modal is reused: a non-self message re-enables them.
        _open_edit(page, "fwd")
        expect(_option(page, "<->")).to_be_enabled()
        expect(_option(page, "<-->")).to_be_enabled()

    def test_changing_selection_rewrites_the_arrow(self, app_url, page):
        _load(page, ARROWS_PUML)
        _open_edit(page, "fwd")
        page.select_option("#participant-message-arrow-select", "<-->")
        page.click("#submit-participant-message")
        page.wait_for_function(
            "editor.session.getValue().includes('Alice <--> Bob: fwd')"
        )
        lines = _lines(page)
        assert lines[3] == "Alice <--> Bob: fwd"
        # The other lines are untouched.
        assert lines[4] == "Alice --> Bob: dash"
        assert lines[5] == "Bob <-> Alice: both"

        # And back again, bidirectional to forward.
        expect(page.locator("#colb svg")).to_contain_text("fwd")
        _open_edit(page, "both")
        page.select_option("#participant-message-arrow-select", "->")
        page.click("#submit-participant-message")
        page.wait_for_function(
            "editor.session.getValue().includes('Bob -> Alice: both')"
        )
        assert _lines(page)[5] == "Bob -> Alice: both"
