// MIT License

// Copyright (c) 2026 Ericsson

// Permission is hereby granted, free of charge, to any person obtaining a copy
// of this software and associated documentation files (the "Software"), to deal
// in the Software without restriction, including without limitation the rights
// to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
// copies of the Software, and to permit persons to whom the Software is
// furnished to do so, subject to the following conditions:

// The above copyright notice and this permission notice shall be included in all
// copies or substantial portions of the Software.

// THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
// IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
// FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
// AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
// LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
// OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
// SOFTWARE.

// Compare SVG style values across PlantUML versions. Loaded before the other app scripts.

// Parse a style string into {property: value}.
function parseStyle(style) {
    const declarations = {};
    for (const declaration of (style || '').split(';')) {
        const colon = declaration.indexOf(':');
        if (colon === -1) continue;
        const name = declaration.slice(0, colon).trim().toLowerCase();
        declarations[name] = declaration.slice(colon + 1).trim();
    }
    return declarations;
}

// Comparable tokens: numbers as numbers, the rest lower-cased ("5,5" -> [5, 5]).
function styleValueTokens(value) {
    return String(value).replace(/,/g, ' ').split(/\s+/).filter(Boolean)
        .map((raw) => {
            const number = Number(raw);
            return Number.isNaN(number) ? raw.toLowerCase() : number;
        });
}

// Whether an element (or style string) has every expected value, e.g.
// styleHas(el, {'stroke-width': 1}). Numbers compare by value (1 == "1.0").
function styleHas(elementOrStyle, expected) {
    const style = (elementOrStyle && typeof elementOrStyle.getAttribute === 'function')
        ? elementOrStyle.getAttribute('style')
        : elementOrStyle;
    const declarations = parseStyle(style);
    return Object.entries(expected).every(([name, value]) => {
        const actual = declarations[name.toLowerCase()];
        if (actual === undefined) return false;
        const a = styleValueTokens(actual);
        const b = styleValueTokens(value);
        return a.length === b.length && a.every((token, i) => token === b[i]);
    });
}

// CSS numeric weights at or above this are bold ("bold" itself is 700).
const BOLD_FONT_WEIGHT = 600;

// Whether an element (or font-weight value) is bold: "bold", "700", ...
function isBold(elementOrWeight) {
    const weight = (elementOrWeight && typeof elementOrWeight.getAttribute === 'function')
        ? elementOrWeight.getAttribute('font-weight')
        : elementOrWeight;
    const normalized = String(weight || '').trim().toLowerCase();
    if (normalized === 'bold' || normalized === 'bolder') return true;
    const number = Number(normalized);
    return normalized !== '' && !Number.isNaN(number) && number >= BOLD_FONT_WEIGHT;
}
