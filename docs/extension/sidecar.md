# VS Code Extension: the sidecar

## The sidecar

### Why `serve.py` and not `__main__.py`

`python -m plantuml_gui` runs `app.run(debug=True)` on port 5000. That is wrong for a child
process on three counts: the fixed port may be taken and we want one server per editor
window; the debug reloader forks a second process the parent cannot cleanly kill; and there
is no way to report the bound port back. `serve.py` is a second entry point onto the *same*
Flask `app` object. Running the web app normally is unaffected.

### Port handshake

The child binds port `0` — "any free port" — via `make_server`, which binds immediately, so
the port is known rather than guessed at or raced for.

Two details in `readPortLine()` are not incidental. It keeps only complete lines, because a
pipe chunk boundary can fall mid-number; and it scans for the prefix rather than reading the
first line, because anything printed during import would otherwise be mistaken for the port.

### Readiness

A bound socket is not a serving one, which is why the parent polls `/health` instead of
trusting the port line — no caller ever sends a real request to a socket that is bound but
not yet answering. `/health` is registered by the sidecar only, so the web app's route table
is unchanged.

### Token authentication

Loopback is not a trust boundary: any local process can reach the server, and every route
rewrites the user's source. `startSidecar()` generates 24 random bytes per launch and passes
them as `PLANTUML_GUI_TOKEN`; `install_token_auth()` rejects any request without a matching
`X-PlantUML-Token` header. No token configured means no check installed, so normal web use
is unaffected.

Two exemptions:

- **`OPTIONS`** — browsers strip custom headers from CORS preflights by design, so a
  preflight cannot carry the token. Rejecting it would fail the preflight and the real
  request would never happen. The preflight response carries no data, and the real request
  that follows is still checked.
- **`GET`/`HEAD` on the `static` endpoint** — `<script src>` and `<link href>` cannot send
  headers, so authenticating them would mean putting the secret in a query string, where it
  would land in werkzeug's request log. These are non-secret read-only files any process
  able to reach loopback could already read off disk. Every source-rewriting route is a POST
  and stays checked. The exemption is matched by *endpoint name*, not URL prefix, so a route
  mounted under `/static` later cannot silently inherit it.

### CORS

The webview's page origin is `vscode-webview://<uuid>`, so every request from it is
cross-origin — unlike the web app, where page and Flask share an origin. The client sends
`Content-Type: application/json` and a token header, neither CORS-safelisted, so the browser
preflights and blocks the real request unless the response permits it.

The allowed origin is `*`, because the webview's uuid changes per panel. That is not a hole:
it grants any page permission to *attempt* a request, while the token check still rejects
anything that cannot produce the secret. `*` also bars the browser from sending cookies, and
this server has no cookie or session state.

### Jar override

`shared/render.py` calls `load_dotenv(..., override=True)` at import time, so a repo-root
`.env` beats the environment the process was launched with. Passing `PLANTUML_JAR` directly
would therefore be silently ignored. Instead the extension passes
`PLANTUML_GUI_JAR_OVERRIDE`, and `apply_jar_override()` assigns `PLANTUML_JAR` itself, after
`.app` has been imported and therefore after `load_dotenv` has run. It works because
`render.py` reads the variable per call rather than at import.

Consequence: the jar enters the child's environment at spawn time, so changing the setting
takes effect on the next backend start, not the next render.

### Failure reporting

The child's stderr is streamed to the output channel and kept in a rolling 8 KB buffer
(capped because werkzeug logs every request there for the life of the process).
`describeStartFailure()` turns it into actionable text: `ENOENT` names the `pythonPath`
setting, `No module named plantuml_gui` says to install the package into that interpreter,
and anything else is reported with the traceback.

That covers startup. A backend that dies later is reported by both runtimes, because neither
can see what the other sees: only the host holds the `ChildProcess`, and only the page knows a
request went nowhere — the webview's traffic does not pass through the host, so werkzeug's
request log just stops, and the frontend's `fetch()` call sites do not handle a rejection.

| Signal | Seen by | Reported as |
| --- | --- | --- |
| The child's `exit` event | `reportBackendExit()` | Output line with the exit code or signal, plus, while a panel is open, one notification: *The PlantUML backend stopped. Run "PlantUML: Open Interactive Diagram" again to restart it.* |
| A rejected `fetch()` | `fetchShim.js` posts `backendUnreachable`, the host logs it | Output line naming the route and the error. No notification — one gesture fires several requests. |

Three details decide the shape of that:

- **`Sidecar.disposing`**, set by `dispose()` *before* `process.kill()`. The `exit` event is
  identical whoever caused it, and `deactivate()` must not report its own shutdown.
- **The panel gate.** The sidecar outlives panels, so a death with none open is logged and
  nothing more.
- **`reportFailuresTo(post)`.** `fetchShim.js` cannot call `acquireVsCodeApi()` — once per
  page, and `webviewInit.js` has it — so the host's `post` is handed in at boot. The rejection
  is rethrown regardless: the shim changes where requests go, not what callers observe.

Recovery is a new panel: the handle is dropped on `exit`, so the next command spawns a fresh
child, and the old page holds the dead child's port and token.
