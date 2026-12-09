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
"""SVG helpers shared by the backend tests.

The frontend never posts the full SVG to the backend: it sends the innerHTML
of the root ``<g>`` (see fetchDiagramData in hover-highlight.js). Tests that
call the backend with a rendered SVG must send the same thing, or they test a
shape of input the app never produces.
"""

import re

# Greedy on purpose: from the root <g> to the last </g>. PlantUML >= 1.2026
# nests <g> elements (participant heads, lifelines, messages, the title), so a
# non-greedy match stops at the first nested </g> and silently drops most of
# the diagram.
_ROOT_G = re.compile(r"<g>(.*)</g>", re.DOTALL)


def svg_inner(svg: str) -> str:
    """Return the root ``<g>``'s inner markup, as the frontend posts it."""
    match = _ROOT_G.search(svg)
    assert match, "expected a root <g> element in the rendered SVG"
    return match.group(1)


def svg_g(svg: str) -> str:
    """Return the root ``<g>`` element itself (its inner markup re-wrapped)."""
    return f"<g>{svg_inner(svg)}</g>"
