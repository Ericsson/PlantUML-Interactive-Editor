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
const vscode = require('vscode');

const extension = require('../extension');

const COMMAND_ID = 'plantuml-interactive-editor.openDiagram';

suite('extension: activation', () => {
	suiteSetup(async () => {
		// Contributed commands are not in getCommands() until the extension
		// has been activated, and nothing in a test run triggers that. Find it
		// by manifest name: there is no publisher field, so the extension id is
		// not stable enough to look up directly.
		const self = vscode.extensions.all.find(
			(candidate) => candidate.packageJSON.name === 'plantuml-editor'
		);
		assert.ok(self, 'the extension under test was not loaded');
		await self.activate();
	});

	test('exports the lifecycle hooks VS Code calls', () => {
		assert.strictEqual(typeof extension.activate, 'function');
		assert.strictEqual(typeof extension.deactivate, 'function');
	});

	test('registers the declared command', async () => {
		// The manifest promises it; a rename on one side and not the other
		// leaves an entry in the palette that does nothing.
		const declared = require('../package.json').contributes.commands.map((c) => c.command);
		assert.ok(declared.includes(COMMAND_ID), `not in package.json: ${declared}`);

		const registered = await vscode.commands.getCommands(true);
		assert.ok(registered.includes(COMMAND_ID), 'command was not registered');
	});

	test('can dispatch the action offered on configuration errors', async () => {
		// The Open Settings button runs a built-in command by name; a rename or
		// a typo would leave a button that does nothing.
		const registered = await vscode.commands.getCommands(true);

		assert.ok(
			registered.includes('workbench.action.openSettings'),
			'workbench.action.openSettings is not available'
		);
	});

	test('does not render in Node', () => {
		// The single-renderer invariant: rendering happens in the sidecar, via
		// shared/render.py. A second java invocation on this side would drift
		// from the one whose SVG the backend's ~71 routes parse.
		for (const [relative, source] of readSources()) {
			assert.ok(!/spawn\(\s*['"]java['"]/.test(source), `${relative} spawns java`);
		}
	});

	test('does not build the webview page in Node', () => {
		// The single-page invariant, and the reason this extension carries no
		// copy of the frontend: serve.py renders the whole document from the
		// same templates and static files the web app uses. A document built
		// here is a document that can go stale against them.
		const fs = require('fs');
		const path = require('path');
		const root = path.join(__dirname, '..');

		for (const [relative, source] of readSources()) {
			assert.ok(!/<!DOCTYPE|<\/html>/i.test(source), `${relative} builds a document`);
		}

		const templates = fs
			.readdirSync(path.join(root, 'src'))
			.filter((name) => name.endsWith('.html'));
		assert.deepStrictEqual(templates, [], 'src/ should hold no HTML template');
	});
});

suite('extension: message protocol', () => {
	test('handles every message type the webview posts', () => {
		// The two ends live in different packages and are kept in step by
		// hand; this is the check that they still are. See "Cross-runtime
		// contracts" in docs/extension/interfaces.md. It matters because the channel has
		// no acks and both handlers are if/else-if chains, so a type the page
		// posts and the host misses is dropped in silence -- the button simply
		// does nothing.
		const posted = new Set();

		for (const source of readWebviewShims()) {
			for (const [, type] of source.matchAll(/post(?:Message)?\(\{\s*type:\s*'([^']+)'/g)) {
				posted.add(type);
			}
		}

		const [, extensionSource] = readSources().find(([relative]) => relative === 'extension.js');
		const handled = new Set(
			[...extensionSource.matchAll(/message\.type === '([^']+)'/g)].map(([, type]) => type)
		);

		assert.ok(posted.has('savePng'), 'the shims no longer post savePng');
		assert.ok(posted.has('undo') && posted.has('redo'), 'the shims no longer post undo/redo');
		assert.deepStrictEqual(
			[...posted].filter((type) => !handled.has(type)),
			[],
			'posted by the webview, not handled by the host'
		);
	});

	test('reports a backend that stops on its own', () => {
		// Regression: the exit handler only dropped the sidecar handle, so
		// killing the Python process left no trace anywhere -- the open panel
		// kept accepting gestures, the output channel simply stopped growing,
		// and the user had nothing to go on.
		//
		// Source-checked because the host end needs a running sidecar, a panel
		// and a real webview to exercise. What reportBackendExit then does with
		// the exit is covered for real in sidecar.test.js, through dispose() and
		// an emitted exit event.
		const [, source] = readSources().find(([relative]) => relative === 'extension.js');

		const exitIndex = source.indexOf("process.on('exit'");
		assert.notStrictEqual(exitIndex, -1, 'nothing listens for the backend exiting');
		assert.notStrictEqual(
			source.indexOf('reportBackendExit', exitIndex),
			-1,
			'the backend can exit without anything being reported'
		);

		assert.ok(
			readWebviewShims().some((shim) => shim.includes('backendUnreachable')),
			'the webview no longer reports requests that did not reach the backend'
		);
	});

	test('sends the first document only once the webview says it is ready', () => {
		// Regression: the initial documentChanged was posted immediately after
		// panel.webview.html was set, before the page had registered its
		// `message` listener. A message posted then is dropped in silence, so
		// the panel opened with a toolbar and no diagram, and stayed that way
		// until the next document change happened to post again.
		//
		// Checked in the source because the host end of this is unreachable
		// from a test: it needs a running sidecar, a panel and a real webview.
		const [, source] = readSources().find(([relative]) => relative === 'extension.js');

		const listenerIndex = source.indexOf('panel.webview.onDidReceiveMessage');
		assert.notStrictEqual(listenerIndex, -1, 'the webview message listener is gone');

		// Only a post at the top level of the open could beat `ready`: the
		// calls inside the listener callbacks -- the active-editor switch, the
		// document change -- cannot run until the page is up and gesturing.
		assert.doesNotMatch(
			source,
			/\n\tpostDocument\(\)/,
			'the document is posted before the webview can listen for it'
		);

		const readyIndex = source.indexOf("message.type === 'ready'");
		assert.notStrictEqual(readyIndex, -1, 'the host no longer handles ready');
		assert.notStrictEqual(
			source.indexOf('postDocument()', readyIndex),
			-1,
			'nothing sends the first document once the webview is ready'
		);
	});
});

suite('extension: which document the panel shows', () => {
	// The panel follows the active editor, so these decide what it switches to
	// and what it leaves it on. A document is stood in for by the fields the
	// rules read; getText ignores the range it is given, the real one clamping
	// it to the document.
	const doc = (filePath, { languageId = 'plaintext', text = '' } = {}) => ({
		languageId,
		uri: vscode.Uri.file(filePath),
		fileName: filePath,
		getText: () => text
	});

	const DIAGRAM = '@startuml\nBob -> Alice: hi\n@enduml\n';

	test('follows the PlantUML file extensions', () => {
		// Taken at their word: an empty one is a diagram being started.
		for (const name of ['a.puml', 'a.plantuml', 'a.pu', 'a.iuml', 'a.wsd', 'a.uml']) {
			assert.ok(
				extension.isPlantUmlDocument(doc(`/w/${name}`)),
				`${name} is not followed`
			);
		}
	});

	test('follows an extension whatever its case', () => {
		// The extensions come from the filesystem, which on Windows and macOS
		// preserves whatever the author typed.
		assert.ok(extension.isPlantUmlDocument(doc('/w/A.PUML')));
	});

	test('follows a document the editor calls plantuml', () => {
		// VS Code registers no language for PlantUML, so the id depends on
		// which other extension the user has; when one does set it, honour it
		// even for a name this would not otherwise recognise.
		assert.ok(extension.isPlantUmlDocument(doc('/w/diagram.dat', { languageId: 'plantuml' })));
	});

	test('follows a plain-text file that opens a diagram', () => {
		// Diagrams kept in .txt, and any other extension VS Code hands to
		// plaintext, are recognised by their content.
		assert.ok(extension.isPlantUmlDocument(doc('/w/notes.txt', { text: DIAGRAM })));
		assert.ok(
			extension.isPlantUmlDocument(doc('/w/mind.txt', { text: '@startmindmap\n* a\n' })),
			'only @startuml is recognised'
		);
		assert.ok(
			extension.isPlantUmlDocument(doc('/w/indented.txt', { text: `  ${DIAGRAM}` })),
			'a leading blank is not tolerated'
		);
	});

	test('leaves the panel alone for plain text that is not a diagram', () => {
		// The reason .txt is decided on content: a notes or log file is not a
		// request to render it.
		assert.ok(!extension.isPlantUmlDocument(doc('/w/todo.txt', { text: 'buy milk\n' })));
		assert.ok(!extension.isPlantUmlDocument(doc('/w/empty.txt')));
	});

	test('leaves the panel alone for another language quoting a diagram', () => {
		// The whole document is the source, so rendering a .py that documents
		// a diagram would render the Python around it too.
		const python = doc('/w/model.py', {
			languageId: 'python',
			text: `"""\n${DIAGRAM}"""\n`
		});

		assert.ok(!extension.isPlantUmlDocument(python));
	});

	test('follows a Markdown file that holds a diagram', () => {
		// A Markdown file holds diagrams and is followed for them: the panel
		// shows one fenced block of it, so the renderer is handed a diagram and
		// the prose stays where it is.
		const notes = doc('/w/notes.md', {
			languageId: 'markdown',
			text: `# Notes\n\n\`\`\`plantuml\n${DIAGRAM}\`\`\`\n\nAfter.\n`
		});

		assert.ok(extension.isPlantUmlDocument(notes));
	});

	test('follows a Markdown file whose diagram is far down it', () => {
		// The whole file is read, where DIAGRAM_SNIFF_LINES bounds the
		// plain-text sniff: prose is exactly what the top of a documentation
		// file is for.
		const long = doc('/w/guide.md', {
			languageId: 'markdown',
			text: `${'Prose.\n'.repeat(400)}\`\`\`plantuml\n${DIAGRAM}\`\`\`\n`
		});

		assert.ok(extension.isPlantUmlDocument(long));
	});

	test('leaves the panel alone for Markdown with no diagram', () => {
		// A block is what the panel has to show, and the panel keeps the diagram
		// the user was looking at until it finds one.
		for (const [name, text] of [
			['prose.md', '# Notes\n\nProse.\n'],
			['code.md', '```python\nprint("hi")\n```\n'],
			['fragment.md', '```plantuml\na -> b\n```\n'],
			['empty.md', '']
		]) {
			assert.ok(
				!extension.isPlantUmlDocument(doc(`/w/${name}`, { languageId: 'markdown', text })),
				`${name} is followed`
			);
		}
	});

	test('names the file it is showing', () => {
		// The one place a user can see which of several open diagrams the panel
		// is pointed at.
		assert.strictEqual(extension.panelTitle(doc('/w/test2.puml')), 'PlantUML: test2.puml');
	});

	test('names the block it is showing, by its fence', () => {
		// A Markdown file can hold several diagrams, so the title carries the
		// fence line to say which one is live. One-based, as the gutter is.
		const block = { fenceLine: 11, startLine: 12, endLine: 14, indent: '' };

		assert.strictEqual(
			extension.panelTitle(doc('/w/notes.md', { languageId: 'markdown' }), block),
			'PlantUML: notes.md:12'
		);
	});

	test('sorts documents by how they hold their diagrams', () => {
		// The one reading of file types, shared by the following above and by
		// the CodeLens links, so a link is never offered on a file the panel
		// would not show.
		assert.strictEqual(extension.documentKind(doc('/w/a.puml')), 'plantuml');
		assert.strictEqual(
			extension.documentKind(doc('/w/a.dat', { languageId: 'plantuml' })),
			'plantuml'
		);
		assert.strictEqual(
			extension.documentKind(doc('/w/notes.md', { languageId: 'markdown' })),
			'markdown',
			'a Markdown file is Markdown whatever it holds; its blocks decide the rest'
		);
		assert.strictEqual(extension.documentKind(doc('/w/notes.txt', { text: DIAGRAM })), 'plaintext');
		assert.strictEqual(extension.documentKind(doc('/w/todo.txt', { text: 'buy milk\n' })), undefined);
		assert.strictEqual(
			extension.documentKind(doc('/w/model.py', { languageId: 'python', text: DIAGRAM })),
			undefined
		);
	});
});

suite('extension: what the command is run on', () => {
	const fs = require('fs');
	const os = require('os');
	const path = require('path');

	let dir;

	setup(() => {
		dir = fs.mkdtempSync(path.join(os.tmpdir(), 'plantuml-target-'));
	});

	teardown(() => {
		fs.rmSync(dir, { recursive: true, force: true });
	});

	const editorOn = (document, line) => ({ document, selection: { active: { line } } });

	test('means the active editor and its caret when run from the palette', async () => {
		const document = { uri: vscode.Uri.file('/w/a.puml') };

		const target = await extension.resolveTarget(undefined, undefined, editorOn(document, 4));

		assert.strictEqual(target.document, document);
		assert.strictEqual(target.line, 4);
		assert.strictEqual(target.fromLink, false, 'the palette would keep focus off the panel');
	});

	test('has nothing to run on without a uri or an editor', async () => {
		assert.strictEqual(await extension.resolveTarget(undefined, undefined, undefined), undefined);
	});

	test('means the document and line a link hands it, wherever the caret is', async () => {
		// What a CodeLens link sends. The active editor is somewhere else
		// entirely, which is the case the arguments exist for.
		const file = path.join(dir, 'notes.md');
		fs.writeFileSync(file, '```plantuml\n@startuml\na -> b\n@enduml\n```\n');
		const elsewhere = editorOn({ uri: vscode.Uri.file('/w/other.puml') }, 0);

		const target = await extension.resolveTarget(vscode.Uri.file(file), 2, elsewhere);

		assert.strictEqual(target.document.uri.fsPath, vscode.Uri.file(file).fsPath);
		assert.strictEqual(target.line, 2);
		// What keeps focus in the editor, so VS Code does not drop the refresh
		// that moves "Showing in Diagram Panel" to this block.
		assert.strictEqual(target.fromLink, true);
	});

	test('ignores arguments that are not a uri and a line', async () => {
		// A menu can run a command with arguments of its own choosing.
		const document = { uri: vscode.Uri.file('/w/a.puml') };
		const file = path.join(dir, 'a.puml');
		fs.writeFileSync(file, '@startuml\n@enduml\n');

		const fromObject = await extension.resolveTarget({ path: file }, 3, editorOn(document, 1));
		assert.strictEqual(fromObject.document, document, 'a uri-like object was opened');

		const badLine = await extension.resolveTarget(vscode.Uri.file(file), '3', undefined);
		assert.strictEqual(badLine.line, undefined);
	});
});

suite('extension: the links above each diagram', () => {
	const fs = require('fs');
	const os = require('os');
	const path = require('path');
	const { OPEN_TITLE } = require('../src/diagramLenses');

	const DIAGRAM = '@startuml\nBob -> Alice: hi\n@enduml\n';
	const FILES = {
		'notes.md': `# Notes\n\n\`\`\`plantuml\n${DIAGRAM}\`\`\`\n\nProse.\n\n\`\`\`plantuml\n${DIAGRAM}\`\`\`\n`,
		'flow.puml': `' a comment\n${DIAGRAM}`,
		'diagram.txt': `notes first\n\n${DIAGRAM}`,
		'todo.txt': 'buy milk\n',
		'model.py': `"""\n${DIAGRAM}"""\n`
	};

	let dir;

	suiteSetup(async () => {
		const self = vscode.extensions.all.find(
			(candidate) => candidate.packageJSON.name === 'plantuml-editor'
		);
		await self.activate();

		dir = fs.mkdtempSync(path.join(os.tmpdir(), 'plantuml-lens-'));
		for (const [name, content] of Object.entries(FILES)) {
			fs.writeFileSync(path.join(dir, name), content);
		}
	});

	suiteTeardown(async () => {
		await vscode.commands.executeCommand('workbench.action.closeAllEditors');
		fs.rmSync(dir, { recursive: true, force: true });
	});

	/**
	 * This extension's links in a file, as VS Code would draw them. Other
	 * extensions in the test instance may add their own, hence the filter.
	 *
	 * @param {string} name
	 * @returns {Promise<vscode.CodeLens[]>}
	 */
	async function lensesIn(name) {
		const uri = vscode.Uri.file(path.join(dir, name));
		await vscode.window.showTextDocument(await vscode.workspace.openTextDocument(uri));

		const lenses = await vscode.commands.executeCommand(
			'vscode.executeCodeLensProvider',
			uri,
			// Resolve them all, so the commands come back filled in.
			100
		);

		return lenses.filter((lens) => lens.command?.command === COMMAND_ID);
	}

	test('activates on the documents the links are offered in', () => {
		// Without these the extension sleeps until the command is run, and the
		// links -- whose point is not having to run it -- never appear.
		const events = require('../package.json').activationEvents;

		for (const event of ['onLanguage:markdown', 'onLanguage:plaintext', 'onLanguage:plantuml']) {
			assert.ok(events.includes(event), `${event} is not an activation event`);
		}
	});

	test('puts a link on the fence of every block in a Markdown file', async () => {
		const lenses = await lensesIn('notes.md');

		assert.deepStrictEqual(
			lenses.map((lens) => lens.range.start.line),
			[2, 9]
		);
		// The line handed over is inside each block, which is what picks it.
		assert.deepStrictEqual(
			lenses.map((lens) => lens.command.arguments[1]),
			[3, 10]
		);
	});

	test('puts one link above the diagram in a PlantUML file', async () => {
		const lenses = await lensesIn('flow.puml');

		assert.deepStrictEqual(
			lenses.map((lens) => lens.range.start.line),
			[1]
		);
	});

	test('puts one link above the diagram in a plain-text file', async () => {
		const lenses = await lensesIn('diagram.txt');

		assert.deepStrictEqual(
			lenses.map((lens) => lens.range.start.line),
			[2]
		);
	});

	test('puts no link in a file that is not a diagram', async () => {
		assert.deepStrictEqual(await lensesIn('todo.txt'), []);
		assert.deepStrictEqual(await lensesIn('model.py'), []);
	});

	test('runs the command on its own document', async () => {
		const name = 'flow.puml';
		const [lens] = await lensesIn(name);
		const [uri, line] = lens.command.arguments;

		assert.ok(uri instanceof vscode.Uri, 'the link does not hand over a uri');
		assert.strictEqual(uri.fsPath, vscode.Uri.file(path.join(dir, name)).fsPath);
		assert.strictEqual(line, 1);
	});

	test('offers to open every diagram while no panel is open', async () => {
		// Which link says "Showing" needs a panel, so a backend; that rule is
		// tested in diagramLenses.test.js.
		const titles = (await lensesIn('notes.md')).map((lens) => lens.command.title);

		assert.deepStrictEqual(titles, [OPEN_TITLE, OPEN_TITLE]);
	});

	test('a link is not undone by the editor taking focus back', () => {
		// Regression: clicking a link while the panel has focus refocuses the
		// editor, and the active-editor event carries the caret, not the link.
		// When the active-editor listener also took the caret as a request, the
		// panel went back to the caret's block after the link moved it, so
		// "Showing in Diagram Panel" stayed on the first block clicked.
		// Source-checked: the order of the two events needs a real panel.
		const [, source] = readSources().find(([relative]) => relative === 'extension.js');
		const listener = source.slice(
			source.indexOf('vscode.window.onDidChangeActiveTextEditor'),
			source.indexOf('vscode.workspace.onDidChangeTextDocument')
		);
		const showDocument = source.slice(
			source.indexOf('const showDocument = '),
			source.indexOf('const showTarget = ')
		);

		assert.match(listener, /showDocument\(/, 'the listener no longer follows files');
		assert.doesNotMatch(listener, /showTarget|followCaretIntoBlock/);
		assert.doesNotMatch(
			showDocument,
			/followCaretIntoBlock/,
			'showDocument switches blocks in the file on screen'
		);
		assert.match(source, /show: showTarget/, 'the command does not switch blocks');
	});

	test('keeps focus in the editor when a link reveals the panel', () => {
		// Regression: the panel was revealed with focus, and the editor cancels
		// a pending CodeLens refresh when it loses focus (onDidBlurEditorText in
		// VS Code's codelensController). The refresh fired on the switch was
		// dropped, so "Showing in Diagram Panel" stayed on the first block
		// opened. Source-checked: it needs a real panel and a real editor.
		const [, source] = readSources().find(([relative]) => relative === 'extension.js');
		const body = source.slice(
			source.indexOf("if (open && action === 'reveal')"),
			source.indexOf("if (open && action === 'replace')")
		);

		assert.match(body, /reveal\(undefined, Boolean\(target\?\.fromLink\)\)/);
		assert.ok(
			body.indexOf('.reveal(') < body.indexOf('open.show('),
			'the switch, and its refresh, comes before the focus has settled'
		);
	});
});

suite('extension: exporting one page of a newpage diagram', () => {
	test('names the file after the page only when there are several', () => {
		assert.strictEqual(extension.pngFileName('flow', 0, 1), 'flow.png');
		assert.strictEqual(extension.pngFileName('flow', 1, 3), 'flow-page-2.png');
	});
});

suite('extension: running the command a second time', () => {
	// Regression: every invocation called createWebviewPanel, so running the
	// command again -- the natural thing to do when the diagram is not in front
	// of you -- stacked up a second panel on the same file, each with its own
	// listeners writing to the same document.
	const panelFor = (sidecar) => ({
		panel: { reveal() {}, dispose() {} },
		sidecar,
		show() {}
	});

	test('opens a panel when the window has none', () => {
		assert.strictEqual(extension.panelAction(undefined), 'open');
	});

	test('reveals the open panel instead of opening another', () => {
		assert.strictEqual(extension.panelAction(panelFor({ isRunning: true })), 'reveal');
	});

	test('replaces a panel whose backend has died', () => {
		// The recovery reportBackendExit tells the user about: the page holds
		// the dead child's address and token, so revealing it would bring
		// forward a diagram that cannot render anything.
		assert.strictEqual(extension.panelAction(panelFor({ isRunning: false })), 'replace');
	});

	test('opens through the guard that keeps two invocations to one panel', () => {
		// The window's handle is only set once the page has loaded, several
		// awaits into the open, so without this two runs in quick succession
		// both get past the reuse check. Source-checked because the open it
		// guards needs a backend, a panel and a real webview.
		const [, source] = readSources().find(([relative]) => relative === 'extension.js');

		const guardIndex = source.indexOf('if (!diagramPanelOpening)');
		const callIndex = source.indexOf('createDiagramPanel(context, target)');

		assert.notStrictEqual(callIndex, -1, 'nothing opens the panel');
		assert.notStrictEqual(guardIndex, -1, 'the open in flight is not tracked');
		assert.ok(
			guardIndex < callIndex,
			'a second invocation can open a second panel while the first is opening'
		);
	});
});

suite('extension: reinstalling the backend', () => {
	// The repair command for a venv that exists and does not work. Its two
	// hazards are the same one seen twice: install() treats an existing
	// target as a finished install, so anything that leaves the old directory
	// standing turns "reinstalled" into a claim that is simply untrue.
	const fs = require('fs');
	const os = require('os');
	const path = require('path');

	/** @type {string} */
	let temp;

	setup(() => {
		temp = fs.mkdtempSync(path.join(os.tmpdir(), 'plantuml-reinstall-'));
	});

	teardown(() => {
		fs.rmSync(temp, { recursive: true, force: true });
	});

	/** @returns {string} a venv directory, with something in it */
	const venvWithContents = () => {
		const dir = path.join(temp, 'venv-0.31');
		fs.mkdirSync(path.join(dir, 'bin'), { recursive: true });
		fs.writeFileSync(path.join(dir, 'bin', 'python'), '');
		return dir;
	};

	test('removes the venv, contents and all', async () => {
		const venv = venvWithContents();

		await extension.removeManagedVenv(venv);

		assert.ok(!fs.existsSync(venv), 'the venv is still there');
	});

	test('a venv that was never there is not a failure', async () => {
		// The first-run case, and the state the caller wanted anyway.
		await extension.removeManagedVenv(path.join(temp, 'venv-0.31'));
	});

	test('retries a delete that fails while the interpreter is still going', async () => {
		// Why the retry: Windows will not unlink a running executable's image,
		// and the child's exit event is not a promise that its handles have
		// been released. Locking a directory is not something a test can do on
		// every platform this runs on, hence the injected delete.
		const venv = venvWithContents();
		let attempts = 0;

		await extension.removeManagedVenv(venv, {
			remove: async (uri) => {
				attempts += 1;
				if (attempts < 3) {
					throw Object.assign(new Error('EBUSY: resource busy'), { code: 'EBUSY' });
				}
				fs.rmSync(uri.fsPath, { recursive: true });
			}
		});

		assert.strictEqual(attempts, 3, 'gave up on the first failure');
		assert.ok(!fs.existsSync(venv));
	});

	test('reports a venv it could not remove, rather than installing over it', async () => {
		// The regression that matters: swallowing this failure meant an install
		// that did nothing -- install() leaves an existing target alone --
		// followed by "The PlantUML backend was reinstalled".
		const venv = venvWithContents();

		await assert.rejects(
			() =>
				extension.removeManagedVenv(venv, {
					timeoutMs: 50,
					remove: async () => {
						throw new Error('EBUSY: resource busy');
					}
				}),
			(err) => {
				assert.ok(err.message.includes(venv), err.message);
				assert.ok(err.message.includes('EBUSY'), err.message);
				return true;
			}
		);

		assert.ok(fs.existsSync(venv), 'the venv should have been left alone');
	});

	test('a delete that reports success but leaves the venv is not believed', async () => {
		// Existence is what the removal waits on, not the delete's own answer:
		// a partial removal that resolves would otherwise pass for a clean one.
		const venv = venvWithContents();

		await assert.rejects(
			() => extension.removeManagedVenv(venv, { timeoutMs: 50, remove: async () => {} }),
			(err) => {
				assert.ok(err.message.includes(venv), err.message);
				return true;
			}
		);
	});

	test('refuses to run while an install is already in flight', () => {
		// installBackendOnce latches the install behind a promise, so awaiting
		// it after the delete would join the install that started *before* it
		// -- one that may already have decided the venv was fine and returned.
		// The reinstall would then report success having deleted the backend
		// and installed nothing.
		//
		// Source-checked, as with the other host-only paths in this file:
		// reinstallBackend needs a bundled wheel, a global storage directory
		// and a user answering notifications to exercise for real.
		const body = reinstallSource();

		assert.ok(/if \(backendInstalling\)/.test(body), 'an install in flight is not checked');
		assert.ok(
			body.indexOf('backendInstalling') < body.indexOf('removeManagedVenv'),
			'the check comes after the venv has already been deleted'
		);
	});

	test('waits for the backend to stop before deleting its directory', () => {
		// Not disposeSidecar(): that returns as soon as the signal is sent, and
		// reaches nothing at all while a start is in flight, since `sidecar` is
		// assigned only once startSidecar resolves. The child would then arrive
		// running out of a directory that had since been deleted, with no
		// handle left anywhere to stop it.
		const body = reinstallSource();

		assert.ok(
			body.includes('await stopSidecarForReinstall()'),
			'the reinstall no longer waits for the backend to stop'
		);
		assert.ok(
			body.indexOf('stopSidecarForReinstall') < body.indexOf('removeManagedVenv'),
			'the venv is deleted before the backend has been stopped'
		);

		const [, source] = readSources().find(([relative]) => relative === 'extension.js');
		const stop = source.slice(source.indexOf('async function stopSidecarForReinstall'));

		assert.ok(
			/await sidecarStarting/.test(stop),
			'a start in flight is neither awaited nor refused'
		);
		assert.ok(
			/\.stop\(SIDECAR_STOP_TIMEOUT_MS\)/.test(stop),
			'the wait for the child to exit is unbounded'
		);
	});

	/** @returns {string} the body of reinstallBackend, up to its closing brace */
	function reinstallSource() {
		const [, source] = readSources().find(([relative]) => relative === 'extension.js');
		const start = source.indexOf('async function reinstallBackend(');
		assert.notStrictEqual(start, -1, 'reinstallBackend is gone');

		const end = source.indexOf('\n}\n', start);
		assert.notStrictEqual(end, -1, 'could not find the end of reinstallBackend');

		return source.slice(start, end);
	}
});

suite('extension: undo and redo from the panel', () => {
	// Saved files on disk: closing a dirty editor would prompt, and closing an
	// untitled one discards its undo stack.
	const fs = require('fs');
	const os = require('os');
	const path = require('path');

	const BEFORE = '@startuml\nBob -> Alice: hi\n@enduml\n';
	const AFTER = '@startuml\nBob -> Alice: hello\n@enduml\n';

	let dir;

	setup(() => {
		dir = fs.mkdtempSync(path.join(os.tmpdir(), 'plantuml-undo-'));
	});

	teardown(async () => {
		// Revert first so closing doesn't prompt.
		for (const editor of vscode.window.visibleTextEditors) {
			if (editor.document.isDirty) {
				await vscode.window.showTextDocument(editor.document);
				await vscode.commands.executeCommand('workbench.action.files.revert');
			}
		}
		await vscode.commands.executeCommand('workbench.action.closeAllEditors');
		fs.rmSync(dir, { recursive: true, force: true });
	});

	/**
	 * @param {string} name
	 * @param {string} content
	 * @returns {Promise<vscode.TextDocument>} the file, open in an editor
	 */
	async function openFile(name, content) {
		const file = path.join(dir, name);
		fs.writeFileSync(file, content);
		const document = await vscode.workspace.openTextDocument(file);
		await vscode.window.showTextDocument(document);
		return document;
	}

	/** A file holding AFTER, saved, one undoable edit away from BEFORE. */
	async function editedDocument() {
		const document = await openFile('diagram.puml', BEFORE);

		// One WorkspaceEdit, like applyPuml.
		const edit = new vscode.WorkspaceEdit();
		edit.replace(document.uri, new vscode.Range(0, 0, document.lineCount, 0), AFTER);
		assert.ok(await vscode.workspace.applyEdit(edit), 'the edit was not applied');
		assert.ok(await document.save(), 'the edit was not saved');
		assert.strictEqual(document.getText(), AFTER);

		return document;
	}

	/** @param {vscode.TextDocument} document */
	const isOnScreen = (document) =>
		vscode.window.visibleTextEditors.some(
			(editor) => editor.document.uri.toString() === document.uri.toString()
		);

	test('undoes and redoes a document whose editor does not have focus', async () => {
		const document = await editedDocument();

		// Focus elsewhere, as the panel would take it.
		const other = await openFile('other.puml', 'other');
		await vscode.window.showTextDocument(other, vscode.ViewColumn.Beside);

		const undone = await extension.runDocumentCommand(document, 'undo');
		assert.strictEqual(undone, document, 'an open document came back as another object');
		assert.strictEqual(document.getText(), BEFORE, 'undo did not reach the document');
		assert.strictEqual(other.getText(), 'other', 'undo reached the focused document');

		await extension.runDocumentCommand(document, 'redo');
		assert.strictEqual(document.getText(), AFTER, 'redo did not reach the document');
	});

	test('reopens a document whose tab was closed, and undoes it', async () => {
		const document = await editedDocument();

		await vscode.commands.executeCommand('workbench.action.closeAllEditors');
		assert.ok(!isOnScreen(document), 'the document is still on screen');

		const undone = await extension.runDocumentCommand(document, 'undo');

		assert.strictEqual(undone.uri.toString(), document.uri.toString());
		assert.strictEqual(undone.getText(), BEFORE, 'undo did not reach the document');
		assert.ok(isOnScreen(document), 'the document was not reopened');
	});

	test('runs nothing but undo and redo', async () => {
		const document = await editedDocument();

		await extension.runDocumentCommand(document, 'editor.action.selectAll');
		await extension.runDocumentCommand(document, 'undo-ish');

		assert.strictEqual(document.getText(), AFTER);
	});
});

/**
 * @returns {string[]} the contents of the webview-side shims, which live in
 *   the Python package rather than here; see the header of fetchShim.js.
 */
function readWebviewShims() {
	const fs = require('fs');
	const path = require('path');
	const shims = path.join(__dirname, '..', '..', 'src', 'plantuml_gui', 'static', 'vscode');

	return fs
		.readdirSync(shims)
		.filter((name) => name.endsWith('.js'))
		.map((name) => fs.readFileSync(path.join(shims, name), 'utf-8'));
}

/**
 * @returns {[string, string][]} every source file the extension ships, as
 *   [path relative to the extension root, contents].
 */
function readSources() {
	const fs = require('fs');
	const path = require('path');
	const root = path.join(__dirname, '..');

	return ['extension.js']
		.concat(
			fs
				.readdirSync(path.join(root, 'src'))
				.filter((name) => name.endsWith('.js'))
				.map((name) => path.join('src', name))
		)
		.map((relative) => [relative, fs.readFileSync(path.join(root, relative), 'utf-8')]);
}
