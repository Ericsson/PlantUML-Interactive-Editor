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

// Decides which documents hold PlantUML diagrams, and how.
//
// The one home of the file extensions, the `@start…` rule and the plain-text
// sniff limit, so the panel, the CodeLens links and the Markdown scan cannot
// disagree. Pure Node: a document is its language id, path and first lines.

const path = require('path');

/** The file extensions that are PlantUML whatever the file holds. */
const PLANTUML_EXTENSIONS = ['.puml', '.plantuml', '.pu', '.iuml', '.wsd', '.uml'];

/** The same extensions as a glob, for a VS Code document selector. */
const PLANTUML_FILE_GLOB = `**/*.{${PLANTUML_EXTENSIONS.map((ext) => ext.slice(1)).join(',')}}`;

/**
 * How far into a plain-text file to look for a `@start…` line. A file that
 * opens with something else is prose mentioning a diagram, or a log of any size.
 */
const DIAGRAM_SNIFF_LINES = 200;

/** A diagram's opening tag, of any flavour (`@startuml`, `@startmindmap`, …). */
const DIAGRAM_START = /^[ \t]*@start\w+/;

/**
 * How a document holds its diagrams:
 *
 *   - 'plantuml': the whole file is the diagram.
 *   - 'markdown': diagrams are ```plantuml blocks. Reported whatever the file
 *     holds; counting blocks needs the whole text, which callers read anyway.
 *   - 'plaintext': the whole file is the diagram, opened near the top.
 *
 * @typedef {'markdown' | 'plantuml' | 'plaintext'} DocumentKind
 */

/**
 * The first line that opens a diagram, within `limit` lines.
 *
 * @param {string} text
 * @param {number} [limit] how many lines to look at; all by default
 * @returns {number | undefined} zero-based
 */
function firstDiagramStartLine(text, limit = Infinity) {
	const lines = text.split('\n');
	const end = Math.min(lines.length, limit);

	for (let line = 0; line < end; line++) {
		if (DIAGRAM_START.test(lines[line])) {
			return line;
		}
	}

	return undefined;
}

/**
 * How `document` holds its diagrams, or undefined when it holds none the
 * panel would show.
 *
 * VS Code has no PlantUML language, and the id a `.puml` gets depends on other
 * installed extensions, so: the extension or a `plantuml` id is taken at its
 * word, Markdown is Markdown, and plain text is judged by its first lines. Any
 * other language is left alone, since the whole document would be rendered.
 *
 * @param {object} document
 * @param {string} document.languageId
 * @param {string} document.path the uri's path, for its extension
 * @param {(lines: number) => string} document.readHead the first `lines`
 *   lines; only called for plain text
 * @returns {DocumentKind | undefined}
 */
function documentKind({ languageId, path: filePath, readHead }) {
	if (languageId === 'plantuml') {
		return 'plantuml';
	}

	if (PLANTUML_EXTENSIONS.includes(path.extname(filePath).toLowerCase())) {
		return 'plantuml';
	}

	if (languageId === 'markdown') {
		return 'markdown';
	}

	if (languageId !== 'plaintext') {
		return undefined;
	}

	const head = readHead(DIAGRAM_SNIFF_LINES);

	return firstDiagramStartLine(head, DIAGRAM_SNIFF_LINES) === undefined ? undefined : 'plaintext';
}

module.exports = {
	PLANTUML_FILE_GLOB,
	DIAGRAM_SNIFF_LINES,
	DIAGRAM_START,
	firstDiagramStartLine,
	documentKind
};
