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
"""Tests for the version-tolerant SVG style helpers.

The style strings are verbatim PlantUML output: OLD from 1.2022.5-1.2024.8,
NEW from 1.2026.0-1.2026.6.
"""

import pytest
from plantuml_gui.shared.svg_style import is_bold, parse_style, style_has

OLD_LIFELINE = "stroke:#181818;stroke-width:0.5;stroke-dasharray:5.0,5.0;"
NEW_LIFELINE = "stroke:#181818;stroke-width:0.5;stroke-dasharray:5,5;"
OLD_ARROWHEAD = "stroke:#181818;stroke-width:1.0;"
NEW_ARROWHEAD = (
    "stroke:#181818;stroke-width:1;stroke-linejoin:miter;stroke-miterlimit:10;"
)


class TestParseStyle:
    def test_parses_declarations(self):
        assert parse_style(NEW_LIFELINE) == {
            "stroke": "#181818",
            "stroke-width": "0.5",
            "stroke-dasharray": "5,5",
        }

    @pytest.mark.parametrize("style", [None, "", ";", "garbage"])
    def test_empty_or_malformed(self, style):
        assert parse_style(style) == {}

    def test_tolerates_whitespace_and_case(self):
        assert parse_style(" Stroke : #FFF ; fill:none") == {
            "stroke": "#FFF",
            "fill": "none",
        }


class TestStyleHas:
    @pytest.mark.parametrize("style", [OLD_LIFELINE, NEW_LIFELINE])
    def test_dasharray_matches_in_both_formats(self, style):
        assert style_has(style, stroke_dasharray="5,5")
        assert style_has(style, stroke_dasharray="5.0,5.0")

    @pytest.mark.parametrize("style", [OLD_ARROWHEAD, NEW_ARROWHEAD])
    def test_width_matches_in_both_formats_ignoring_extra_properties(self, style):
        assert style_has(style, stroke="#181818", stroke_width=1)
        assert style_has(style, stroke_width="1.0")

    def test_different_value_does_not_match(self):
        assert not style_has(OLD_LIFELINE, stroke_width=1)
        assert not style_has(NEW_LIFELINE, stroke_dasharray="2,2")

    def test_missing_property_does_not_match(self):
        assert not style_has(OLD_ARROWHEAD, stroke_dasharray="5,5")
        assert not style_has(None, stroke_width=1)

    def test_colors_compare_case_insensitively(self):
        assert style_has("stroke:#FEFFDD;", stroke="#feffdd")

    def test_no_expectations_always_match(self):
        assert style_has(None)


class TestIsBold:
    @pytest.mark.parametrize("weight", ["bold", "BOLD", "bolder", "700", "600", "900"])
    def test_bold(self, weight):
        assert is_bold(weight)

    @pytest.mark.parametrize("weight", [None, "", "normal", "400", "500", "lighter"])
    def test_not_bold(self, weight):
        assert not is_bold(weight)
