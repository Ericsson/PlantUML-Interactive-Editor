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

"""Opt-in visit counting for the deployed web app.

One visit is one GET of the main page. Each is appended to the plain-text file
named by PLANTUML_VISIT_LOG as ``<ISO-8601 timestamp>\\t<visitor id>\\n``, where
the visitor id is a random value kept in a cookie. Nothing else about the
request is recorded: no IP address, user agent or diagram.

With the variable unset this module does nothing at all, which is the case for
local development, the tests and the VS Code sidecar (serve.py removes it).
"""

import os
import re
import uuid
from datetime import datetime

from flask import Request, Response
from loguru import logger

VISIT_LOG_ENV = "PLANTUML_VISIT_LOG"

VISITOR_COOKIE = "pu_vid"

COOKIE_MAX_AGE = 365 * 24 * 60 * 60

# The shape of uuid4().hex. A cookie is client input and ends up verbatim in the
# log, so anything else (tabs, newlines, junk) is replaced by a fresh id rather
# than written.
_VISITOR_ID_PATTERN = re.compile(r"[0-9a-f]{32}")


def visit_log_path() -> str | None:
    """The configured log file, or None when tracking is off.

    Read per call rather than at import, so serve.py can switch tracking off
    after `.env` has been loaded and tests can set it with monkeypatch.
    """
    return os.environ.get(VISIT_LOG_ENV) or None


def existing_visitor_id(request: Request) -> str | None:
    """The visitor id from the request's cookie, if it is a well-formed one."""
    value = request.cookies.get(VISITOR_COOKIE, "")
    return value if _VISITOR_ID_PATTERN.fullmatch(value) else None


def is_https(request: Request) -> bool:
    """Whether the client reached us over HTTPS, also behind a TLS-ending proxy."""
    forwarded = request.headers.get("X-Forwarded-Proto", "")
    # A proxy chain may send a comma-separated list; the first is the client's.
    first_hop = forwarded.split(",")[0].strip().lower()
    return request.is_secure or first_hop == "https"


def format_visit_line(timestamp: datetime, visitor_id: str) -> str:
    return f"{timestamp.isoformat(timespec='seconds')}\t{visitor_id}\n"


def append_line(path: str, line: str) -> None:
    """Append `line` to `path` with a single write(2) on an O_APPEND descriptor.

    Several WSGI workers may append at once. O_APPEND makes each write land at
    the current end of file, and one short write per line keeps lines whole, so
    no locking or read-modify-write is needed.
    """
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, line.encode("utf-8"))
    finally:
        os.close(fd)


def track_visit(request: Request, response: Response) -> None:
    """Record a main-page visit and set the visitor cookie, if tracking is on.

    Never raises: a broken log path must not cost the user the page, so a
    failure is logged as a warning and the response goes out unchanged.
    """
    path = visit_log_path()
    if path is None or request.method != "GET":
        return

    try:
        visitor_id = existing_visitor_id(request)
        if visitor_id is None:
            visitor_id = uuid.uuid4().hex
            response.set_cookie(
                VISITOR_COOKIE,
                visitor_id,
                max_age=COOKIE_MAX_AGE,
                httponly=True,
                samesite="Lax",
                secure=is_https(request),
            )
        timestamp = datetime.now().astimezone()
        append_line(path, format_visit_line(timestamp, visitor_id))
    # Deliberately broad: tracking is a side feature and must never break the page.
    except Exception as error:
        logger.warning(f"Could not record visit in {path}: {error}")
