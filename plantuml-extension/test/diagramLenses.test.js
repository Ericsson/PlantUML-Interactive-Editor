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
	OPEN_TITLE,
	SHOWING_TITLE,
	diagramLensTargets,
	lensTitle
} = require('../src/diagramLenses');
const { DIAGRAM_SNIFF_LINES } = require('../src/documentKind');
const { blockToShow } = require('../src/markdownBlocks');
const { LINE_GONE } = require('../src/sourceRegion');

/** @param {string[]} lines */
const md = (...lines) => lines.join('\n');

const DIAGRAM = ['@startuml', 'a -> b', '@enduml'];

suite('diagramLenses: where the links go in Markdown', () => {
	test('puts no link in a file without a block', () => {
		assert.deepStrictEqual(diagramLensTargets(md('# Notes', '', 'Prose.'), 'markdown'), []);
		assert.deepStrictEqual(diagramLensTargets('', 'markdown'), []);
	});

	test('puts one link on the fence of each block', () => {
		const text = md(
			'# Notes',
			'```plantuml',
			...DIAGRAM,
			'```',
			'prose',
			'```python',
			'@startuml',
			'```',
			'- item',
			'  ```plantuml',
			'  @startuml',
			'  x -> y',
			'  @enduml',
			'  ```',
			'```plantuml',
			...DIAGRAM,
			'```'
		);

		// The python fence holds a @startuml and is still not a diagram; the
		// indented one inside the list item is.
		assert.deepStrictEqual(
			diagramLensTargets(text, 'markdown').map((target) => target.line),
			[1, 11, 16]
		);
	});

	test('hands the command a line inside the block, not its fence', () => {
		// blockToShow picks by content lines, and the fence is not one of
		// them: a link handing over its own line would open the first block
		// in the file whichever one it was drawn above.
		const text = md(
			'```plantuml',
			...DIAGRAM,
			'```',
			'```plantuml',
			'@startuml',
			'second',
			'@enduml',
			'```'
		);

		const targets = diagramLensTargets(text, 'markdown');

		assert.deepStrictEqual(
			targets.map(({ fenceLine, targetLine }) => [fenceLine, targetLine]),
			[
				[0, 1],
				[5, 6]
			]
		);
		for (const target of targets) {
			assert.strictEqual(blockToShow(text, target.targetLine).fenceLine, target.fenceLine);
		}
	});
});

suite('diagramLenses: where the link goes in a PlantUML file', () => {
	test('goes above the first @start line', () => {
		const text = md("' a comment", '', ...DIAGRAM);

		assert.deepStrictEqual(diagramLensTargets(text, 'plantuml'), [{ line: 2, targetLine: 2 }]);
	});

	test('goes on the first line of a file with no @start yet', () => {
		// An empty .puml is a diagram being started, and the panel opens it.
		assert.deepStrictEqual(diagramLensTargets('', 'plantuml'), [{ line: 0, targetLine: 0 }]);
	});

	test('is one link however many diagrams the file holds', () => {
		// The panel shows the file whole, so more links would all open the
		// same thing.
		const text = md(...DIAGRAM, ...DIAGRAM);

		assert.strictEqual(diagramLensTargets(text, 'plantuml').length, 1);
	});

	test('counts any flavour of @start, indented or not', () => {
		assert.strictEqual(diagramLensTargets('\n  @startmindmap\n* a', 'plantuml')[0].line, 1);
	});
});

suite('diagramLenses: where the link goes in plain text', () => {
	test('goes above a @start line near the top', () => {
		const text = md('notes', '', '', '', '', ...DIAGRAM);

		assert.deepStrictEqual(diagramLensTargets(text, 'plaintext'), [{ line: 5, targetLine: 5 }]);
	});

	test('is left out of plain text that is not a diagram', () => {
		assert.deepStrictEqual(diagramLensTargets('buy milk\n', 'plaintext'), []);
		assert.deepStrictEqual(diagramLensTargets('', 'plaintext'), []);
	});

	test('is left out when the diagram is further down than the sniff reads', () => {
		// The same limit decides whether the panel follows the file, and a
		// link offering what the panel would refuse is a link that lies.
		const far = md(...Array(250).fill('log line'), ...DIAGRAM);
		const last = md(...Array(DIAGRAM_SNIFF_LINES - 1).fill('log line'), ...DIAGRAM);

		assert.deepStrictEqual(diagramLensTargets(far, 'plaintext'), []);
		assert.strictEqual(diagramLensTargets(last, 'plaintext')[0].line, DIAGRAM_SNIFF_LINES - 1);
	});

	test('puts no link in a document the panel does not show', () => {
		assert.deepStrictEqual(diagramLensTargets(md(...DIAGRAM), undefined), []);
	});
});

suite('diagramLenses: what the link says', () => {
	const NOTES = 'file:///w/notes.md';
	const FLOW = 'file:///w/flow.puml';
	const block = (fenceLine) => ({ line: fenceLine, targetLine: fenceLine + 1, fenceLine });
	const whole = { line: 0, targetLine: 0 };

	test('offers to open while no panel is open', () => {
		assert.strictEqual(lensTitle(block(3), NOTES, undefined), OPEN_TITLE);
		assert.strictEqual(lensTitle(whole, FLOW, undefined), OPEN_TITLE);
	});

	test('says so on the block the panel is showing, and only that one', () => {
		const shown = { uri: NOTES, fenceLine: 3 };

		assert.strictEqual(lensTitle(block(3), NOTES, shown), SHOWING_TITLE);
		assert.strictEqual(lensTitle(block(9), NOTES, shown), OPEN_TITLE);
	});

	test('says so on a whole-document diagram the panel is showing', () => {
		assert.strictEqual(lensTitle(whole, FLOW, { uri: FLOW }), SHOWING_TITLE);
	});

	test('offers to open a diagram in another file', () => {
		assert.strictEqual(lensTitle(whole, FLOW, { uri: NOTES, fenceLine: 0 }), OPEN_TITLE);
		assert.strictEqual(lensTitle(block(3), NOTES, { uri: FLOW }), OPEN_TITLE);
	});

	test('offers to open every block once the shown one lost its fence', () => {
		// trackLine reports a rewritten fence as gone; the panel keeps its
		// diagram on screen, but none of the file's blocks is that diagram.
		const shown = { uri: NOTES, fenceLine: LINE_GONE };

		assert.strictEqual(lensTitle(block(3), NOTES, shown), OPEN_TITLE);
		assert.strictEqual(lensTitle(block(0), NOTES, shown), OPEN_TITLE);
	});
});
