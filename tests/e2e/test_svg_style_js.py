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
"""Tests for static/svg-style.js, the frontend mirror of shared/svg_style.py.

Same cases as tests/shared/test_svg_style.py, so the two implementations can't
drift apart. Style strings are verbatim PlantUML output (OLD: <= 1.2024,
NEW: >= 1.2026).
"""

import pytest

OLD_LIFELINE = "stroke:#181818;stroke-width:0.5;stroke-dasharray:5.0,5.0;"
NEW_LIFELINE = "stroke:#181818;stroke-width:0.5;stroke-dasharray:5,5;"
OLD_ARROWHEAD = "stroke:#181818;stroke-width:1.0;"
NEW_ARROWHEAD = (
    "stroke:#181818;stroke-width:1;stroke-linejoin:miter;stroke-miterlimit:10;"
)


def _style_has(page, style, expected):
    return page.evaluate("([s, e]) => styleHas(s, e)", [style, expected])


class TestParseStyle:
    def test_parses_declarations(self, app_url, page):
        assert page.evaluate("s => parseStyle(s)", NEW_LIFELINE) == {
            "stroke": "#181818",
            "stroke-width": "0.5",
            "stroke-dasharray": "5,5",
        }

    @pytest.mark.parametrize("style", [None, "", ";", "garbage"])
    def test_empty_or_malformed(self, app_url, page, style):
        assert page.evaluate("s => parseStyle(s)", style) == {}


class TestStyleHas:
    @pytest.mark.parametrize("style", [OLD_LIFELINE, NEW_LIFELINE])
    def test_dasharray_matches_in_both_formats(self, app_url, page, style):
        assert _style_has(page, style, {"stroke-dasharray": "5,5"})
        assert _style_has(page, style, {"stroke-dasharray": "5.0,5.0"})

    @pytest.mark.parametrize("style", [OLD_ARROWHEAD, NEW_ARROWHEAD])
    def test_width_matches_in_both_formats_ignoring_extra_properties(
        self, app_url, page, style
    ):
        assert _style_has(page, style, {"stroke": "#181818", "stroke-width": 1})
        assert _style_has(page, style, {"stroke-width": "1.0"})

    def test_different_or_missing_value_does_not_match(self, app_url, page):
        assert not _style_has(page, OLD_LIFELINE, {"stroke-width": 1})
        assert not _style_has(page, NEW_LIFELINE, {"stroke-dasharray": "2,2"})
        assert not _style_has(page, OLD_ARROWHEAD, {"stroke-dasharray": "5,5"})
        assert not _style_has(page, None, {"stroke-width": 1})

    def test_reads_the_style_attribute_of_an_element(self, app_url, page):
        assert page.evaluate(
            """s => {
                const el = document.createElementNS('http://www.w3.org/2000/svg', 'line');
                el.setAttribute('style', s);
                return styleHas(el, {'stroke-width': 1});
            }""",
            NEW_ARROWHEAD,
        )


class TestIsBold:
    @pytest.mark.parametrize("weight", ["bold", "BOLD", "bolder", "700", "600", "900"])
    def test_bold(self, app_url, page, weight):
        assert page.evaluate("w => isBold(w)", weight)

    @pytest.mark.parametrize("weight", [None, "", "normal", "400", "500", "lighter"])
    def test_not_bold(self, app_url, page, weight):
        assert not page.evaluate("w => isBold(w)", weight)

    def test_reads_the_font_weight_of_an_element(self, app_url, page):
        assert page.evaluate(
            """() => {
                const el = document.createElementNS('http://www.w3.org/2000/svg', 'text');
                el.setAttribute('font-weight', '700');
                return isBold(el);
            }"""
        )
