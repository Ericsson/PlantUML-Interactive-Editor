// SPDX-License-Identifier: MIT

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

// Decides where the "Open Interactive Diagram" CodeLens links go and what
// each one says. One link per diagram the panel can show:
//
//   - Markdown: one per ```plantuml block, on its opening fence.
//   - PlantUML file: one above the first `@start…` line, or on line 0 when
//     there is none (an empty `.puml` is a diagram being started).
//   - Plain text: one above the first `@start…` line, if it is near the top.
//
// Pure Node; line numbers are zero-based.

const { findPlantUmlBlocks } = require('./markdownBlocks');
const { DIAGRAM_SNIFF_LINES, firstDiagramStartLine } = require('./documentKind');

/** The link's text on every diagram but the one the panel is showing. */
const OPEN_TITLE = 'Open Interactive Diagram';

/** The link's text on the diagram the panel is showing. */
const SHOWING_TITLE = 'Showing in Diagram Panel';

/**
 * Where one link goes and what clicking it asks for.
 *
 * @typedef {object} LensTarget
 * @property {number} line the line the link is drawn above
 * @property {number} targetLine the line handed to the command; a content
 *   line for Markdown, since blockToShow does not match the fence
 * @property {number} [fenceLine] identifies a Markdown block; absent for a
 *   whole-document diagram
 */

/**
 * The links a document should carry, in document order.
 *
 * @param {string} text the whole document
 * @param {import('./documentKind').DocumentKind | undefined} kind
 * @returns {LensTarget[]}
 */
function diagramLensTargets(text, kind) {
	if (kind === 'markdown') {
		return findPlantUmlBlocks(text).map((block) => ({
			line: block.fenceLine,
			targetLine: block.startLine,
			fenceLine: block.fenceLine
		}));
	}

	if (kind === 'plantuml') {
		// A PlantUML file with no `@start…` yet still gets its link.
		const line = firstDiagramStartLine(text) ?? 0;
		return [{ line, targetLine: line }];
	}

	if (kind === 'plaintext') {
		const line = firstDiagramStartLine(text, DIAGRAM_SNIFF_LINES);
		return line === undefined ? [] : [{ line, targetLine: line }];
	}

	return [];
}

/**
 * What the diagram panel is showing.
 *
 * @typedef {object} ShownDiagram
 * @property {string} uri the document's uri, as a string
 * @property {number} [fenceLine] the Markdown block's fence; LINE_GONE once
 *   an edit rewrote it
 */

/**
 * Whether `target` in the document at `uri` is the diagram on screen.
 *
 * @param {LensTarget} target
 * @param {string} uri
 * @param {ShownDiagram | undefined} shown undefined while no panel is open
 * @returns {boolean}
 */
function isShown(target, uri, shown) {
	if (!shown || shown.uri !== uri) {
		return false;
	}

	// A rewritten fence (LINE_GONE) matches no link, so all of them say "Open".
	return target.fenceLine === shown.fenceLine;
}

/**
 * The link's text.
 *
 * @param {LensTarget} target
 * @param {string} uri
 * @param {ShownDiagram | undefined} shown
 * @returns {string}
 */
function lensTitle(target, uri, shown) {
	return isShown(target, uri, shown) ? SHOWING_TITLE : OPEN_TITLE;
}

module.exports = {
	OPEN_TITLE,
	SHOWING_TITLE,
	diagramLensTargets,
	lensTitle
};
