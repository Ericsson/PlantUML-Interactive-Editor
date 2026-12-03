# VS Code Extension: the managed backend

## The managed backend

A release is one file. The `.vsix` carries the backend wheel in `backend/`, and the
extension installs it into a virtual environment of its own the first time a diagram is
opened, so installing the extension is the whole install.

`scripts/build_release.sh` builds the wheel straight into `plantuml-extension/backend/`,
which is inside the directory `vsce package` zips. The directory is gitignored as the build
product it is, and still ships: `vsce` reads `.vscodeignore` **or** `.gitignore`, never
both, and `.vscodeignore` exists. Excluding `backend/` there — which tidying up a generated
directory would suggest — would ship an extension that cannot install its own backend.

### Who does what

The install is JavaScript, with one exception, and the exception is the interesting part:

> `src/backendInstall.js` performs the install; each interpreter judges itself.

Creating a virtual environment and running pip are two spawns and a rename, all of which Node
does directly. Three questions belong to the interpreter itself — is it new enough, does it
have `venv`, does it have `ensurepip` — so they are put to each candidate as a one-line Python
program on the command line, `PROBE_SOURCE`, which prints the facts and leaves the judgement to
`selectInterpreter()`.

Probing is cheap, so every candidate is asked before anything is built:

| The candidate | What it means | What the extension does |
| --- | --- | --- |
| answers, new enough, has both modules | usable | choose it, and stop looking |
| answers, older than `requires-python` | too old | try the next candidate |
| answers without the marker line | not a Python | try the next candidate |
| cannot be spawned | not installed here | try the next candidate |
| answers, new enough, missing `venv` or `ensurepip` | a good Python, unusable for this | stop, and name what to install |

**"Answers without the marker line"** is what makes the search robust on Windows, where a
`python3` on PATH is usually an App Execution Alias that opens the Microsoft Store. The marker
word is the whole test: anything that answers without it — that alias, a shell reporting 9009,
a wrapper script — sends the search on to the next candidate.

**"Missing `venv` or `ensurepip`"** is the Debian and Ubuntu case, where `ensurepip` ships
separately and a venv would come out with no pip in it. It stops the search, because the
message is the useful outcome: it names the package to install, `python3.12-venv` or whichever
version applies, which it can do because the probe reported the version.

The install then runs once, against an interpreter already known to be suitable, so a failure
of it is a failed install, reported as one. `NoInterpreterError` is a subclass of
`BackendInstallError` so a caller that only wants to say "the install failed" can catch the
base class, while the one message a user can act on differently — install a Python, or point
the setting at one you already have — can be told apart.

### Which interpreters are tried

`PYTHON_CANDIDATES` holds argv prefixes rather than bare names, because the usual way to
reach a chosen Python on Windows takes the version as an argument:

| Platform | Tried, in order | Why |
| --- | --- | --- |
| Linux, macOS | `python3`, then `python3.13` … `python3.10` | `python3` is what the machine calls its Python; the versioned names reach a newer one on a machine whose `python3` is older than 3.10 |
| Windows | `py -3`, then `python` | The launcher ships with every python.org install and already means "the newest Python 3 here", so it needs no version list. `python` reaches an interpreter that is on PATH without one |

### The probe

```
python3 -I -c "import sys, importlib.util as u; print('probe', sys.version_info[0], sys.version_info[1], u.find_spec('venv') is not None, u.find_spec('ensurepip') is not None)"
```

It prints four facts, and `selectInterpreter()` judges them. The version is among them because
the messages quote it: "`python3`: Python 3.9, too old", and the name of the `python3.12-venv`
package to install. `-I` isolates the run from the user site directory, `PYTHONPATH` and
`sitecustomize`, so the answer describes the interpreter itself. The `probe` marker identifies
the line as this program's own output.

Two constraints on editing it, both easy to undo by accident:

- **Single quotes and spaces only.** It crosses `CreateProcess` argv quoting on Windows as one
  argument, and staying inside that character set keeps it there intact. Hence `print(a, b)`
  for the formatting.
- **Python 3.6 syntax.** Python compiles the whole program before running any of it, so the
  syntax has to be old enough for every interpreter the probe is put to. A Python 2 reaching
  it stops at `importlib.util`, which is the answer wanted from a Python 2.

`test/backendInstall.test.js` runs the probe under a real `python3` when the machine has one.
That is the only test that would catch a syntax error in it; everything else uses shell
stand-ins that answer with whatever version a test needs.

### The install itself

Three steps, against the chosen interpreter:

```
<chosen> -m venv --clear <target>.tmp-<pid>
<target>.tmp-<pid>/bin/python -m pip install --no-input --disable-pip-version-check <wheel>
rename <target>.tmp-<pid> -> <target>
```

pip runs through the venv's interpreter, whose path the rename leaves working. The absolute
shebang in `bin/pip` would not survive it, and this package installs no console scripts of its
own, so that shebang is the only one at stake.

The rename is what makes the install atomic, and both reasons matter:

- **Only a finished venv is ever visible.** The extension decides the backend is installed by
  looking for the interpreter inside `<target>`. Building elsewhere and renaming a finished
  result means `<target>` appears complete, with its package installed, the moment it appears
  at all — through a cancelled window, a killed process or a full disk between the two spawns.
- **Two windows racing settle through the filesystem.** Each window is its own extension
  host, so both may find the venv missing and both start building. The pid in the build
  directory's name keeps them apart, and then they race to rename: the loser finds `<target>`
  already a directory, discards its own work, and uses the winner's. Safe precisely because
  of the previous point.

Renaming a venv works because `pyvenv.cfg` records the *base* interpreter's location, and
`sys.prefix` is derived at run time from the path the interpreter was invoked by. Both survive
a move.

A build directory is removed when a step fails. A process killed outright leaves one behind,
where it sits inert, since `<target>` is the only path anything looks for. Stale ones are left
alone, because a live sibling window's build looks exactly the same from outside.

### Where it goes, and updates

`managedVenv()` puts it at `<globalStorageUri>/venv-<version>/`, the directory VS Code
hands each extension for machine-local data. Under Remote-SSH that resolves on the remote
machine, which is where the extension host runs and therefore where the venv has to be.

The version in the directory name is the whole of the update story: after an extension
update the path for the newly bundled wheel does not exist yet, so the install runs again,
and reinstalling an older `.vsix` finds its own venv still beside it. Nothing is upgraded in
place. The version comes from the wheel's filename, so there is no second record of what is
installed.

Each backend version therefore keeps its own environment, at roughly 50 MB apiece, mostly
lxml. They stay where they are for the life of the extension, which is what lets a window
still running an older sidecar carry on with it; removing the extension's global storage
directory clears the lot.

### Platforms

Only two things here depend on the platform: the candidate list above, and the path to the
interpreter inside a venv — `Scripts\python.exe` on Windows, `bin/python` elsewhere.
`venvInterpreter()` in `backendInstall.js` is the only copy of that rule; the install goes
through it for pip, and the sidecar is spawned with it afterwards.

Linux and macOS share every path here, and pip finds a wheel for each of the compiled
dependencies on both. Windows reaches its interpreter through the `py` launcher, keeps the
venv's interpreter in `Scripts`, and wants long paths enabled where a global storage path
plus a venv plus `site-packages` runs close to 260 characters.

`scripts/build_release.sh` is bash, so releases are built on Linux or macOS. The
`plantumlJar` fallback is an internal Linux path; elsewhere that setting names the jar.

### Atomicity

`install()` builds into `<target>.tmp-<pid>` and renames the finished result into
place. Two properties come out of that:

- **A half-built venv is never visible.** The extension decides the backend is installed by
  looking for the interpreter inside the target. Building there directly would mean an
  install interrupted between `-m venv` and pip leaves that interpreter present but
  unable to import `plantuml_gui` — forever, since the directory exists.
- **Two windows racing cannot corrupt each other.** Each extension host is its own process,
  so no in-process guard can help. Both build, both rename, and the filesystem settles it:
  the loser finds the target already a directory, discards its own build, and uses the
  winner's. Safe precisely because of the previous point.

Renaming a venv is sound for the two ways this one is used, though the instinct is that it
cannot be: `pyvenv.cfg` records the *base* interpreter's location, not the venv's own, and
`sys.prefix` is derived at run time from the path the interpreter was invoked by. What a
move breaks is the absolute shebang in `bin/pip` and other console scripts, and neither side
ever runs one — it is `python -m pip` here and `python -m plantuml_gui.serve` there, and
this package installs no console scripts of its own.

Within one window, `installBackendOnce()` in `extension.js` latches the install behind a
promise, the same way `ensureSidecar()` does, so two commands in quick succession raise one
progress notification rather than two.

### Recovery

**PlantUML: Reinstall Backend** deletes the virtual environment and builds it again, for the
state nothing else recovers from: a venv that exists — and is therefore used — but does not
work. It stops the sidecar first, that being the process living in the directory about to be
deleted. Because `install()` leaves an existing target alone, a surviving directory
means an install that does nothing, so the command refuses to run while an install is in
flight, waits for the sidecar to actually exit (awaiting a start still in flight, which owns
no handle to stop yet), and reports a venv it could not remove instead of installing over it.
