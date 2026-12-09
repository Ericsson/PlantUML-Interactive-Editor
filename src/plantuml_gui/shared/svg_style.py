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

"""Compare SVG style values in a way that works across PlantUML versions.

PlantUML >= 1.2026 writes ``stroke-width:1;`` instead of ``1.0;``, appends
extra properties to polygons, and writes bold as ``700``. Use these helpers
instead of comparing style strings. Mirrored in ``static/svg-style.js``.
"""

from typing import Dict, List, Optional, Union

StyleValue = Union[str, int, float]


def parse_style(style: Optional[str]) -> Dict[str, str]:
    """Parse a ``style`` attribute into ``{property: value}``."""
    declarations: Dict[str, str] = {}
    for declaration in (style or "").split(";"):
        name, sep, value = declaration.partition(":")
        if sep:
            declarations[name.strip().lower()] = value.strip()
    return declarations


def _tokens(value: StyleValue) -> List[Union[float, str]]:
    """Comparable tokens: numbers as floats, the rest lower-case (``5,5`` -> [5, 5])."""
    tokens: List[Union[float, str]] = []
    for raw in str(value).replace(",", " ").split():
        try:
            tokens.append(float(raw))
        except ValueError:
            tokens.append(raw.lower())
    return tokens


def style_has(style: Optional[str], **expected: StyleValue) -> bool:
    """Whether ``style`` has every expected value, e.g. ``stroke_width=1``.

    Underscores stand for dashes. Numbers compare by value (``1 == "1.0"``);
    other properties in ``style`` are ignored.
    """
    declarations = parse_style(style)
    for name, value in expected.items():
        actual = declarations.get(name.replace("_", "-"))
        if actual is None or _tokens(actual) != _tokens(value):
            return False
    return True


# CSS numeric weights at or above this are bold (``bold`` itself is 700).
_BOLD_WEIGHT = 600


def is_bold(font_weight: Optional[str]) -> bool:
    """Whether a ``font-weight`` value renders bold (``bold``, ``700``, ...)."""
    weight = (font_weight or "").strip().lower()
    if weight in ("bold", "bolder"):
        return True
    try:
        return float(weight) >= _BOLD_WEIGHT
    except ValueError:
        return False
