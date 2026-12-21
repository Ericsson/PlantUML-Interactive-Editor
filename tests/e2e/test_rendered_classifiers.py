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
"""Frontend element classifiers on real renders.

Runs the classifiers over the SVG the installed PlantUML actually produced, so
a change in its output format shows up here (run with PLANTUML_JAR_TEST to
check another jar). Unit tests with hand-written SVG only cover the format
they were captured from.
"""

import json

import pytest

ACTIVITY = """@startuml
start
:a;
if (c?) then (yes)
  :b;
else (no)
  :d;
endif
-> labelled;
:e;
repeat
  :f;
repeat while (more?)
stop
@enduml"""

SEQUENCE = """@startuml
participant a
participant b
a -> b: m1
b --> a: m2
alt cond
a -> b: m3
end
@enduml"""


def _render(page, puml, marker, diagram_type):
    """Render puml and wait until it (not the startup demo) is displayed."""
    for _ in range(12):
        page.evaluate(f"setPuml({json.dumps(puml)})")
        page.wait_for_timeout(1500)
        if page.evaluate(
            """([marker, type]) => currentDiagramType === type && Array.from(
                document.querySelectorAll('#colb svg text'))
                .some(t => t.textContent === marker)""",
            [marker, diagram_type],
        ):
            return
    raise AssertionError("diagram never rendered")


class TestActivityClassifiers:
    @pytest.fixture()
    def elements(self, app_url, page):
        _render(page, ACTIVITY, "labelled", "activity")
        return "Array.from(document.querySelector('#colb svg g').querySelectorAll('*'))"

    def _count(self, page, elements, predicate):
        return page.evaluate(
            f"""() => {{
                const els = {elements};
                return els.filter((el, i) => {predicate}).map(el => el.textContent);
            }}"""
        )

    def test_if_diamonds(self, page, elements):
        # The if and the repeat-while diamond (checkIfWhile only covers while).
        ifs = self._count(
            page,
            elements,
            "checkIfCorrectPoly(els, i) && !checkIfWhile(els, i) "
            "&& !checkIfMergePoly(els, i)",
        )
        assert len(ifs) == 2

    def test_merge_polygons(self, page, elements):
        # endif and the repeat start.
        assert len(self._count(page, elements, "checkIfMergePoly(els, i)")) == 2

    def test_arrow_label(self, page, elements):
        assert self._count(page, elements, "checkIfArrowLabel(els, i)") == ["labelled"]

    def test_arrow_label_keeps_pointer_events(self, page, elements):
        # Other text gets pointer-events:none so it doesn't steal clicks;
        # arrow labels must stay clickable.
        assert (
            page.evaluate(
                f"() => {elements}.find(e => e.textContent === 'labelled')"
                ".style.pointerEvents"
            )
            != "none"
        )


class TestSequenceClassifiers:
    @pytest.fixture()
    def probe(self, app_url, page):
        _render(page, SEQUENCE, "m3", "sequence")
        return page.evaluate(
            """() => {
                const g = document.querySelector('#colb svg g');
                const bounds = groupBoxBounds(g.querySelectorAll('*'));
                const texts = Array.from(g.querySelectorAll('text'));
                return {
                    shapes: Array.from(g.querySelectorAll('line, polygon'))
                        .filter(e => checkIfMessageElement(e, bounds)).length,
                    groupHeaders: texts.filter(checkIfGroupHeaderText)
                        .map(t => t.textContent),
                    messageTexts: texts.filter(t => checkIfMessageElement(t, bounds))
                        .map(t => t.textContent),
                };
            }"""
        )

    def test_message_lines_and_arrowheads(self, probe):
        # One line and one arrowhead per message.
        assert probe["shapes"] == 6

    def test_group_header_text(self, probe):
        assert probe["groupHeaders"] == ["alt", "[cond]"]

    def test_group_label_is_not_message_text(self, probe):
        assert probe["messageTexts"] == ["m1", "m2", "m3"]
