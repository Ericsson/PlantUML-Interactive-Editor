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

// The "Open Interactive Diagram" CodeLens links, as VS Code sees them.
//
// diagramLenses.js decides where the links go and what they say; this turns
// that into vscode.CodeLens objects. It knows nothing of the panel: what is on
// screen comes from the injected `showing`, and the panel calls `refresh`.

const vscode = require('vscode');
const { PLANTUML_FILE_GLOB } = require('./documentKind');
const { diagramLensTargets, lensTitle } = require('./diagramLenses');

/**
 * The documents the links are offered in, before documentKind looks at
 * content. The glob covers PlantUML files another extension gave a language.
 *
 * @type {vscode.DocumentSelector}
 */
const LENS_SELECTOR = [
	{ language: 'markdown' },
	{ language: 'plaintext' },
	{ language: 'plantuml' },
	{ pattern: PLANTUML_FILE_GLOB }
];

/**
 * The links for `document`, one per diagram.
 *
 * @param {vscode.TextDocument} document
 * @param {object} deps
 * @param {string} deps.command the command each link runs, with
 *   `[document.uri, line]`
 * @param {(document: vscode.TextDocument) =>
 *   import('./documentKind').DocumentKind | undefined} deps.documentKind
 * @param {() => import('./diagramLenses').ShownDiagram | undefined} deps.showing
 *   what the panel shows, or undefined while there is no panel
 * @returns {vscode.CodeLens[]}
 */
function provideDiagramLenses(document, { command, documentKind, showing }) {
	const kind = documentKind(document);

	if (!kind) {
		return [];
	}

	const uri = document.uri.toString();
	const shown = showing();

	return diagramLensTargets(document.getText(), kind).map(
		(target) =>
			new vscode.CodeLens(new vscode.Range(target.line, 0, target.line, 0), {
				title: lensTitle(target, uri, shown),
				command,
				arguments: [document.uri, target.targetLine]
			})
	);
}

/**
 * Register the links for the life of the extension.
 *
 * VS Code re-asks for links on every edit, but not when the panel opens,
 * closes or switches diagram; `refresh` covers that.
 *
 * @param {vscode.ExtensionContext} context
 * @param {Parameters<typeof provideDiagramLenses>[1]} deps
 * @returns {{ refresh: () => void }}
 */
function registerDiagramLenses(context, deps) {
	const changed = new vscode.EventEmitter();

	context.subscriptions.push(
		changed,
		vscode.languages.registerCodeLensProvider(LENS_SELECTOR, {
			onDidChangeCodeLenses: changed.event,
			provideCodeLenses: (document) => provideDiagramLenses(document, deps)
		})
	);

	return { refresh: () => changed.fire() };
}

module.exports = {
	provideDiagramLenses,
	registerDiagramLenses
};
