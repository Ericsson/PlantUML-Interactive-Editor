# VS Code Extension: configuration

## Configuration

| Setting | Meaning |
| --- | --- |
| `plantumlInteractive.pythonPath` | Absolute path to a Python interpreter that has `plantuml-gui` installed. Optional: the extension installs one for itself. |
| `plantumlInteractive.plantumlJar` | Absolute path to `plantuml.jar`. Optional where the shared internal install exists. |

Both are declared `machine-overridable`: they are absolute paths to things installed on one
machine, so they should neither ride Settings Sync to another nor be committed to a
repository's `.vscode/settings.json`.

Each has an environment-variable equivalent — `PLANTUML_GUI_PYTHON` and `PLANTUML_JAR`, the
latter being the same variable the web app reads, so a repo `.env` configures both.

The interpreter has three sources, `resolvePythonPath()` in `sidecar.js` taking them in this
order:

1. the `plantumlInteractive.pythonPath` setting
2. the `PLANTUML_GUI_PYTHON` environment variable
3. the managed venv, passed in by `ensureBackendPython()` — see
   [The managed backend](backend-install.md#the-managed-backend)

The managed venv comes last so that anyone naming their own environment keeps it. Nothing is
searched for on `PATH`: the backend is a package no machine has by default, so an interpreter
found that way almost certainly cannot import it, and spawning it would blame the wrong thing.

Exhausting all three throws `BackendMissingError`, a subclass of `PythonConfigError`. That
distinction is what makes the install possible: it is the one resolution failure with an
automatic answer, and `ensureBackendPython()` acts on it while treating every other failure
as the user's to fix. The jar has three sources, most explicit first: the setting, then
`PLANTUML_JAR`, then the shared internal install path.

`src/settings.js` holds only what more than one file needs: the section name, `normalizePath()`
and `isFile()`. It requires nothing from `vscode`, which is what makes it testable in plain
Node. Each setting's own vocabulary — its key, its dotted id, its environment variable, and
for the jar its fallback path — lives with the code that resolves it, so that reading
`plantumlJar.js` or `sidecar.js` tells the whole story of where that value comes from without
a detour. Each resolver also owns its error type. The ids the tests assert against are
imported from the module that owns them rather than spelled out again.

The two shared functions are shared because they are rules that have to agree across both
settings: what counts as a pasteable path, and what counts as a usable file. Duplicating them
would allow the jar and the interpreter to disagree about a quoted path, silently.

Two properties of the resolution are worth stating because the alternatives are tempting:

- **A source that is set but unusable stops resolution.** It does not fall through to the
  next one. Falling through is how configuration comes to look ignored: the user fixes a
  setting, mistypes it, and the extension renders from something they did not choose. The
  error names the source that supplied the bad path, since the same path means "fix your
  settings" or "fix your `.env`" depending on where it came from.
- **The jar setting's default is empty**, and the shared install path is a constant in
  `plantumlJar.js` instead. `get()` answers with the manifest default whenever a setting is
  untouched, so a path declared there would rank ahead of `PLANTUML_JAR` for everyone who
  never opens Settings.

Values are trimmed, and one matching pair of surrounding quotes is removed, so a path pasted
out of a terminal works. `~`, `${workspaceFolder}` and `${env:...}` are *not* expanded: VS
Code does not expand them in values read with `get()`, and supporting them halfway is worse
than not at all.

Both paths are validated with `statSync().isFile()` — a file, not merely something that
exists, matching `check_jar()` in `serve.py` — before the backend is spawned. For the jar
that avoids a 500 on the first render; for the interpreter it avoids launching a process
just to learn its path was wrong.
