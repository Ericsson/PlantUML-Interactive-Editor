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


"""Unit tests for the pure arrow helpers in sequence/message.py (no JAR)."""

import pytest
from plantuml_gui.sequence.message import (
    BIDIRECTIONAL_ARROWS,
    MANAGED_ARROWS,
    _apply_arrow_color,
    _managed_arrow_from_line,
    _set_arrow,
    _strip_color,
)


def test_bidirectional_arrows_are_managed():
    assert BIDIRECTIONAL_ARROWS <= set(MANAGED_ARROWS)


@pytest.mark.parametrize(
    "arrow, expected",
    [
        ("-[#red]>", "->"),
        ("<-[#red]->", "<-->"),
        ("-[#00ff00]->", "-->"),
        ("->x", "->x"),
    ],
)
def test_strip_color(arrow, expected):
    assert _strip_color(arrow) == expected


@pytest.mark.parametrize(
    "line, expected",
    [
        ("A -> B: hi", "->"),
        ("A --> B: hi", "-->"),
        ("A <-> B: hi", "<->"),
        ("A <-[#red]-> B: hi", "<-->"),
        ("A -[#red]> B: <color:red>hi</color>", "->"),
        ("A ->x B: hi", ""),
        ("A ->> B: hi", ""),
        ("A ->o B: hi", ""),
        ("A o-> B: hi", ""),
        ("A <->x B: hi", ""),
        ("A <- B: hi", ""),
        ("Leo -> oscar: hi", "->"),
        ("Leo->oscar: hi", "->"),
        ("Web-Server -> DB: a -> b", "->"),
        ("no arrow here", ""),
    ],
)
def test_managed_arrow_from_line(line, expected):
    assert _managed_arrow_from_line(line) == expected


@pytest.mark.parametrize(
    "prefix, arrow, color, expected",
    [
        ("A -> B", "<->", "", "A <-> B"),
        ("A <-> B", "->", "", "A -> B"),
        ("A -[#red]> B", "<-->", "red", "A <-[#red]-> B"),
        ("Web-Server -> DB", "<->", "", "Web-Server <-> DB"),
        ('"Web Server"  -->   DB', "<-->", "", '"Web Server"  <-->   DB'),
        ("A ->x B", "<->", "", "A <-> B"),
        ("Leo->oscar", "<-->", "", "Leo<-->oscar"),
        ("no arrow", "<->", "", "no arrow"),
    ],
)
def test_set_arrow(prefix, arrow, color, expected):
    assert _set_arrow(prefix, arrow, color) == expected


def test_apply_arrow_color_still_strips_existing_color():
    assert _apply_arrow_color("-[#red]->", "blue") == "-[#blue]->"
    assert _apply_arrow_color("-[#red]->", "") == "-->"
