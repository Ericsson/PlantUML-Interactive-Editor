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
import re
from datetime import datetime

import pytest
from plantuml_gui import serve
from plantuml_gui.shared.visits import (
    COOKIE_MAX_AGE,
    VISIT_LOG_ENV,
    VISITOR_COOKIE,
)

VALID_ID = "0123456789abcdef0123456789abcdef"


@pytest.fixture()
def visit_log(tmp_path, monkeypatch):
    """Turn tracking on, logging to a not-yet-existing file in a new folder."""
    path = tmp_path / "logs" / "visits.log"
    monkeypatch.setenv(VISIT_LOG_ENV, str(path))
    return path


@pytest.fixture(autouse=True)
def tracking_off_by_default(monkeypatch):
    monkeypatch.delenv(VISIT_LOG_ENV, raising=False)


def log_lines(path):
    return path.read_text(encoding="utf-8").splitlines()


def set_cookie_header(response):
    headers = response.headers.getlist("Set-Cookie")
    return next((h for h in headers if h.startswith(f"{VISITOR_COOKIE}=")), None)


def test_not_tracked_when_env_var_unset(client, tmp_path):
    response = client.get("/")

    assert response.status_code == 200
    assert set_cookie_header(response) is None
    assert list(tmp_path.iterdir()) == []


def test_one_line_per_index_get(client, visit_log):
    client.get("/")
    client.get("/")
    client.get("/?SyfFKj2rKt3CoKnELR1Io4ZDoSa70000")

    assert len(log_lines(visit_log)) == 3


def test_line_format_is_timestamp_tab_visitor_id(client, visit_log):
    client.get("/?SyfFKj2rKt3CoKnELR1Io4ZDoSa70000")

    (line,) = log_lines(visit_log)
    timestamp, visitor_id = line.split("\t")
    assert datetime.fromisoformat(timestamp).tzinfo is not None
    assert re.fullmatch(r"[0-9a-f]{32}", visitor_id)


def test_cookie_set_on_first_visit_and_reused(client, visit_log):
    first = client.get("/")
    second = client.get("/")

    assert set_cookie_header(first) is not None
    assert set_cookie_header(second) is None
    first_id, second_id = (line.split("\t")[1] for line in log_lines(visit_log))
    assert first_id == second_id == client.get_cookie(VISITOR_COOKIE).value


def test_cookie_attributes(client, visit_log):
    header = set_cookie_header(client.get("/"))

    assert "HttpOnly" in header
    assert "SameSite=Lax" in header
    assert f"Max-Age={COOKIE_MAX_AGE}" in header
    assert "Secure" not in header


@pytest.mark.parametrize(
    "kwargs",
    [
        {"headers": {"X-Forwarded-Proto": "https"}},
        {"headers": {"X-Forwarded-Proto": "https, http"}},
        {"base_url": "https://localhost"},
    ],
)
def test_cookie_secure_over_https(client, visit_log, kwargs):
    assert "Secure" in set_cookie_header(client.get("/", **kwargs))


def test_malformed_cookie_is_replaced(client, visit_log):
    client.set_cookie(VISITOR_COOKIE, "evil\tvalue")

    response = client.get("/")

    assert set_cookie_header(response) is not None
    (line,) = log_lines(visit_log)
    assert re.fullmatch(r"[^\t]+\t[0-9a-f]{32}", line)


def test_valid_cookie_is_kept(client, visit_log):
    client.set_cookie(VISITOR_COOKIE, VALID_ID)

    response = client.get("/")

    assert set_cookie_header(response) is None
    assert log_lines(visit_log)[0].endswith(f"\t{VALID_ID}")


def test_head_is_not_a_visit(client, visit_log):
    assert client.head("/").status_code == 200
    assert not visit_log.exists()


def test_non_index_routes_do_not_write(client, visit_log):
    client.post("/encode", json={"plantuml": "@startuml\na -> b\n@enduml"})
    client.post("/decode", json={"hash": "SyfFKj2rKt3CoKnELR1Io4ZDoSa70000"})
    client.get("/changelog")
    client.get("/static/script.js")

    assert not visit_log.exists()


def test_unwritable_log_path_still_serves_page(client, tmp_path, monkeypatch):
    # The parent "folder" is a regular file, so creating the log fails for any
    # user, root included.
    blocker = tmp_path / "not-a-dir"
    blocker.write_text("")
    monkeypatch.setenv(VISIT_LOG_ENV, str(blocker / "visits.log"))

    response = client.get("/")

    assert response.status_code == 200
    assert "<html" in response.get_data(as_text=True).lower()


def test_sidecar_disables_tracking(monkeypatch, tmp_path):
    monkeypatch.setenv(VISIT_LOG_ENV, str(tmp_path / "visits.log"))

    serve.disable_visit_tracking()

    assert VISIT_LOG_ENV not in os.environ
