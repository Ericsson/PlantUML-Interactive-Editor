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

const assert = require('assert');

const {
	PLANTUML_FILE_GLOB,
	DIAGRAM_SNIFF_LINES,
	firstDiagramStartLine,
	documentKind
} = require('../src/documentKind');

/** @param {string[]} lines */
const md = (...lines) => lines.join('\n');

const DIAGRAM = ['@startuml', 'a -> b', '@enduml'];

/**
 * A document as documentKind reads it. readHead honours the line count, as
 * the real one built on getText(Range) does, and records that it was called.
 */
const doc = (filePath, { languageId = 'plaintext', text = '' } = {}) => {
	const described = {
		languageId,
		path: filePath,
		headRead: false,
		readHead: (lines) => {
			described.headRead = true;
			return text.split('\n').slice(0, lines).join('\n');
		}
	};
	return described;
};

suite('documentKind: which documents hold diagrams', () => {
	test('takes a PlantUML extension at its word, in any case', () => {
		for (const name of ['a.puml', 'a.plantuml', 'a.pu', 'a.iuml', 'a.wsd', 'a.uml', 'A.PUML']) {
			assert.strictEqual(documentKind(doc(`/w/${name}`)), 'plantuml', name);
		}
	});

	test('takes a plantuml language id at its word', () => {
		assert.strictEqual(documentKind(doc('/w/a.dat', { languageId: 'plantuml' })), 'plantuml');
	});

	test('reports Markdown whatever it holds, and reads none of it', () => {
		// Its blocks are the caller's to count, with the whole text.
		const notes = doc('/w/notes.md', { languageId: 'markdown', text: 'prose' });

		assert.strictEqual(documentKind(notes), 'markdown');
		assert.ok(!notes.headRead, 'a Markdown file was sniffed');
	});

	test('decides plain text by a @start line near the top', () => {
		const near = md(...Array(DIAGRAM_SNIFF_LINES - 1).fill('x'), ...DIAGRAM);
		const far = md(...Array(DIAGRAM_SNIFF_LINES).fill('x'), ...DIAGRAM);

		assert.strictEqual(documentKind(doc('/w/a.txt', { text: md(...DIAGRAM) })), 'plaintext');
		assert.strictEqual(documentKind(doc('/w/a.txt', { text: near })), 'plaintext');
		assert.strictEqual(documentKind(doc('/w/a.txt', { text: far })), undefined);
		assert.strictEqual(documentKind(doc('/w/a.txt', { text: 'buy milk' })), undefined);
	});

	test('leaves every other language alone', () => {
		const python = doc('/w/model.py', { languageId: 'python', text: md(...DIAGRAM) });

		assert.strictEqual(documentKind(python), undefined);
		assert.ok(!python.headRead, 'another language was sniffed');
	});

	test('builds the selector glob from the same extensions', () => {
		// The two used to be written out separately; a new extension added to
		// one would have followed the file but given it no link.
		assert.strictEqual(PLANTUML_FILE_GLOB, '**/*.{puml,plantuml,pu,iuml,wsd,uml}');
	});
});

suite('documentKind: the @start rule', () => {
	test('finds the first opening line, of any flavour, indented or not', () => {
		assert.strictEqual(firstDiagramStartLine(md('x', ...DIAGRAM, ...DIAGRAM)), 1);
		assert.strictEqual(firstDiagramStartLine(md('x', '  @startmindmap')), 1);
	});

	test('reads no further than the limit', () => {
		assert.strictEqual(firstDiagramStartLine(md('x', 'y', '@startuml'), 2), undefined);
		assert.strictEqual(firstDiagramStartLine(md('x', 'y', '@startuml'), 3), 2);
	});

	test('does not take a mention of @start for one', () => {
		assert.strictEqual(firstDiagramStartLine('see @startuml in the docs'), undefined);
	});
});
