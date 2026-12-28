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


"""E2E tests for the arrow toggle buttons in the message dialog, which Add
Message and Edit Message share."""

import json
import re

from playwright.sync_api import expect

from .test_sequence_message_interactions import _TO_CLIENT_JS, _start_add_message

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

EMPTY_PUML = """@startuml
participant Alice
participant Bob
@enduml"""

MANAGED = ("->", "-->", "<->", "<-->")
LABELS = {
    "->": "Solid",
    "-->": "Dashed",
    "<->": "Solid, both directions",
    "<-->": "Dashed, both directions",
}


def _load(page, puml, marker):
    """Render `puml` and wait until its lifelines (and `marker` text) are in."""
    page.evaluate(f"setPuml({json.dumps(puml)})")
    if marker:
        expect(page.locator("#colb svg")).to_contain_text(marker)
    else:
        page.wait_for_function("() => messagePositions.length === 0")
    page.wait_for_function(
        "() => participantLifelines.map(l => l.name).join() === 'Alice,Bob'"
    )


def _lines(page):
    return page.evaluate("editor.session.getValue()").splitlines()


def _radio(page, value):
    return page.locator(
        f'#participant-modalForm input[name="participant-message-arrow"][value="{value}"]'
    )


def _button(page, arrow):
    return page.locator(f'#participant-modalForm label[title="{LABELS[arrow]}"]')


def _other_button(page):
    return page.locator("#participant-message-arrow-other")


def _selected(page):
    return page.evaluate("() => selectedMessageArrow()")


def _open_edit(page, text):
    page.locator("#colb text", has_text=re.compile(f"^{text}$")).click(button="right")
    expect(page.locator("#message-menu")).to_be_visible()
    page.click("#editMessage")
    expect(page.locator("#participant-modalForm")).to_be_visible()
    expect(page.locator("#participant-message-text")).to_have_value(text)


def _open_add(page, from_index, to_index):
    """Right-click a lifeline, choose Add Message and click the destination."""
    lifelines = page.evaluate("() => participantLifelines")
    origin, dest = lifelines[from_index], lifelines[to_index]
    ox, oy = page.evaluate(_TO_CLIENT_JS, [origin["cx"], origin["yTop"] + 5])
    page.mouse.click(ox, oy, button="right")
    expect(page.locator("#sequence-menu")).to_be_visible()
    _start_add_message(page)
    dx, dy = page.evaluate(_TO_CLIENT_JS, [dest["cx"], dest["yTop"] + 5])
    page.mouse.click(dx, dy)
    expect(page.locator("#participant-modalForm")).to_be_visible()


def _close_modal(page):
    page.click("#participant-modalForm .close")
    expect(page.locator("#participant-modalForm")).to_be_hidden()


def _submit(page, text, expected_line):
    page.fill("#participant-message-text", text)
    page.click("#submit-participant-message")
    page.wait_for_function(
        "(line) => editor.session.getValue().split('\\n').includes(line)",
        arg=expected_line,
        timeout=15000,
    )


class TestArrowButtons:
    def test_each_button_draws_its_arrow(self, app_url, page):
        _load(page, EMPTY_PUML, None)
        _open_add(page, 0, 1)
        for arrow in MANAGED:
            button = _button(page, arrow)
            expect(button).to_be_visible()
            expect(button).to_have_attribute("aria-label", LABELS[arrow])
            heads = button.locator("svg polygon").count()
            assert heads == (2 if arrow.startswith("<") else 1)
            dashed = button.locator("svg line[stroke-dasharray]").count()
            assert dashed == (1 if "--" in arrow else 0)


class TestAddMessageArrow:
    def test_defaults_to_solid(self, app_url, page):
        _load(page, EMPTY_PUML, None)
        _open_add(page, 0, 1)

        assert _selected(page) == "->"
        expect(_button(page, "->")).to_have_class(re.compile(r"\bactive\b"))
        expect(_other_button(page)).to_be_hidden()
        for arrow in MANAGED:
            expect(_radio(page, arrow)).to_be_enabled()

        _submit(page, "plain", "Alice -> Bob: plain")

    def test_one_click_picks_bidirectional(self, app_url, page):
        _load(page, EMPTY_PUML, None)
        _open_add(page, 0, 1)

        _button(page, "<->").click()
        assert _selected(page) == "<->"

        _submit(page, "two way", "Alice <-> Bob: two way")

    def test_self_message_disables_bidirectional(self, app_url, page):
        _load(page, EMPTY_PUML, None)
        _open_add(page, 0, 0)

        expect(_radio(page, "<->")).to_be_disabled()
        expect(_radio(page, "<-->")).to_be_disabled()
        expect(_radio(page, "-->")).to_be_enabled()
        _button(page, "-->").click()

        _submit(page, "think", "Alice --> Alice: think")


class TestEditMessageArrow:
    def test_preselects_each_managed_arrow(self, app_url, page):
        _load(page, ARROWS_PUML, "selfie")
        for text, arrow in [
            ("fwd", "->"),
            ("dash", "-->"),
            ("both", "<->"),
            ("dboth", "<-->"),
        ]:
            _open_edit(page, text)
            assert _selected(page) == arrow
            expect(_button(page, arrow)).to_have_class(re.compile(r"\bactive\b"))
            expect(_other_button(page)).to_be_hidden()
            _close_modal(page)

    def test_other_arrow_gets_its_own_button_and_is_kept(self, app_url, page):
        _load(page, ARROWS_PUML, "selfie")
        _open_edit(page, "circ")

        expect(_other_button(page)).to_be_visible()
        expect(_other_button(page)).to_have_text("->o")
        assert _selected(page) == ""

        _submit(page, "circle", "Alice ->o Bob: circle")

    def test_self_message_disables_bidirectional(self, app_url, page):
        _load(page, ARROWS_PUML, "selfie")
        _open_edit(page, "selfie")
        assert _selected(page) == "->"
        expect(_radio(page, "<->")).to_be_disabled()
        expect(_radio(page, "<-->")).to_be_disabled()
        expect(_radio(page, "-->")).to_be_enabled()
        _close_modal(page)

        # The modal is reused: a non-self message enables them again.
        _open_edit(page, "fwd")
        expect(_radio(page, "<->")).to_be_enabled()
        expect(_radio(page, "<-->")).to_be_enabled()

    def test_changing_selection_rewrites_the_arrow(self, app_url, page):
        _load(page, ARROWS_PUML, "selfie")
        _open_edit(page, "fwd")
        _button(page, "<-->").click()
        _submit(page, "fwd", "Alice <--> Bob: fwd")
        lines = _lines(page)
        assert lines[3] == "Alice <--> Bob: fwd"
        # The other lines are untouched.
        assert lines[4] == "Alice --> Bob: dash"
        assert lines[5] == "Bob <-> Alice: both"

        # And back again, bidirectional to forward.
        expect(page.locator("#colb svg")).to_contain_text("fwd")
        _open_edit(page, "both")
        _button(page, "->").click()
        _submit(page, "both", "Bob -> Alice: both")
