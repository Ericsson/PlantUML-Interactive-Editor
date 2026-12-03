---
name: extension-docs
description: Index of the VS Code extension docs. Read before working in plantuml-extension/ or src/plantuml_gui/serve.py - the VS Code host, sidecar, webview, shims and managed backend install.
---

# Extension docs

Read the doc that matches the task, not all of them.

| Doc | Read when |
| --- | --- |
| `docs/extension/overview.md` | First orientation: the four runtimes and the component map |
| `docs/extension/interfaces.md` | Changing anything that crosses host, sidecar, webview or document; cross-runtime contracts |
| `docs/extension/startup.md` | Activation order, version compatibility between extension and backend |
| `docs/extension/backend-install.md` | Interpreter probing, venv install, updates, recovery |
| `docs/extension/sidecar.md` | `serve.py`: port handshake, readiness, token auth, CORS, jar override, failure reporting |
| `docs/extension/webview.md` | The webview page, CSP, browser libraries, the shims, message protocol |
| `docs/extension/features.md` | Worked example of a write-back, saving a PNG, highlighting |
| `docs/extension/configuration.md` | Settings and environment variables |
| `docs/extension/development.md` | Running and testing the extension, troubleshooting |

The extension runs the web app unchanged. For routes, rendering or frontend behaviour, also use the webapp-docs skill.
