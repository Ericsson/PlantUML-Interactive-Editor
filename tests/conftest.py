# SPDX-License-Identifier: MIT
#
# MIT License
#
# Copyright (c) 2026 Ericsson
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

import os

import pytest
from _pytest.assertion import truncate
from plantuml_gui.app import app

# Run the suite against a specific PlantUML jar, e.g. to check both SVG formats
# (<= 1.2024 and >= 1.2026):  PLANTUML_JAR_TEST=/path/to/plantuml.jar pytest
# PLANTUML_JAR itself can't be used for this: shared.render loads .env with
# override=True at import time, replacing it. Render reads os.environ per call,
# so setting it here, after that import, wins (the same trick serve.py uses).
if os.environ.get("PLANTUML_JAR_TEST"):
    os.environ["PLANTUML_JAR"] = os.environ["PLANTUML_JAR_TEST"]

truncate.DEFAULT_MAX_LINES = 9999
truncate.DEFAULT_MAX_CHARS = 9999


@pytest.fixture()
def client():
    return app.test_client()
