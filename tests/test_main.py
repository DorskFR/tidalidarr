import asyncio
import json
import logging
import sys
import tomllib
from pathlib import Path

import pytest

from tests.fakes import FakeClock
from tidalidarr.__main__ import app, keep_logged_in, version
from tidalidarr.logs import LogfmtFormatter
from tidalidarr.version import VERSION, read_version


def test_version_comes_from_pyproject() -> None:
    with Path("pyproject.toml").open("rb") as file:
        expected = tomllib.load(file)["project"]["version"]

    assert read_version() == VERSION == expected
    response = asyncio.run(version(None))  # type: ignore[arg-type]
    assert json.loads(bytes(response.body)) == {"version": expected}
    assert any(getattr(route, "path", None) == "/version" for route in app.routes)


def _fail() -> None:
    raise ValueError("boom")


def _record(msg: str, *, exc: bool = False) -> logging.LogRecord:
    exc_info = None
    if exc:
        try:
            _fail()
        except ValueError:
            exc_info = sys.exc_info()
    record = logging.LogRecord("tidalidarr.grabs", logging.WARNING, __file__, 1, msg, None, exc_info)
    record.created = 1767225600.5
    return record


def test_logs_are_logfmt() -> None:
    formatter = LogfmtFormatter()

    assert formatter.format(_record("plain")) == (
        "time=2026-01-01T00:00:00.500Z level=warning logger=tidalidarr.grabs msg=plain"
    )
    assert formatter.format(_record('say "hi"\nthere')).endswith(r'msg="say \"hi\"\nthere"')
    assert ' error="Traceback' in formatter.format(_record("failed", exc=True))


class _Client:
    def __init__(self, failures: int) -> None:
        self.failures = failures
        self.is_logged_in = False
        self.logins = 0
        self.resumes = 0

    async def login(self) -> None:
        self.logins += 1
        if self.logins <= self.failures:
            raise RuntimeError("tidal down")
        self.is_logged_in = True

    async def resume_pending(self) -> None:
        self.resumes += 1


class _StopAfter(FakeClock):
    def __init__(self, sleeps: int) -> None:
        super().__init__()
        self.remaining = sleeps

    async def sleep(self, seconds: float) -> None:
        await super().sleep(seconds)
        self.remaining -= 1
        if not self.remaining:
            raise asyncio.CancelledError


def test_login_is_retried_every_minute_and_grabs_resume_once() -> None:
    client = _Client(failures=2)
    clock = _StopAfter(sleeps=5)

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(keep_logged_in(client, clock))  # type: ignore[arg-type]

    assert client.logins == 3
    assert client.resumes == 1
    assert clock.slept == [60] * 5
