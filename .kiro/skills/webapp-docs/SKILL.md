---
name: webapp-docs
description: Index of the web app docs. Read before working in src/plantuml_gui/ or tests/ - the editor itself (Flask backend + JS frontend), which runs both in the browser and inside the VS Code extension.
---

# Web app docs

Read the doc that matches the task, not all of them.

| Doc | Read when |
| --- | --- |
| `docs/webapp/architecture.md` | Understanding the layers, blueprints, modules and frontend files |
| `docs/webapp/routes.md` | Adding or changing a route |
| `docs/webapp/frontend_backend_contract.md` | Changing a request or response between the JS and Flask |
| `docs/webapp/element_pattern.md` | Adding or changing a diagram element module |
| `docs/webapp/setup.md` | Environment, running the app and tests, PlantUML JAR invocation |
| `docs/webapp/glossary.md` | A domain or class term is unclear |

The extension runs this code unchanged. Before changing frontend DOM, `fetch()` calls, Ace usage or `serve.py`, read "Cross-runtime contracts" in `docs/extension/interfaces.md`.
