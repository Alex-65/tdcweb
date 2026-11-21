"""
wsgi.py development entry point: bind and debug defaults.

`python wsgi.py` must bind to loopback only and must enable the Werkzeug
debugger (which executes arbitrary code for anyone who can reach it) only
when FLASK_DEBUG is exactly '1'.

The module is executed with runpy as __main__; Flask.run is replaced by a
recorder so no server starts, and app.create_app is replaced by a bare
Flask factory so the run does not touch the database pool.
"""
from __future__ import annotations

import runpy
from pathlib import Path

import pytest
from flask import Flask

WSGI_PATH = Path(__file__).resolve().parent.parent / "wsgi.py"


@pytest.fixture
def run_wsgi(monkeypatch):
    """Execute wsgi.py as __main__ and return the kwargs passed to Flask.run."""
    calls: list[dict] = []

    def _record_run(self, *args, **kwargs):
        calls.append({"args": args, **kwargs})

    monkeypatch.setattr(Flask, "run", _record_run)
    monkeypatch.setattr("app.create_app", lambda *a, **kw: Flask("wsgi-test"))

    def _run() -> dict:
        calls.clear()
        runpy.run_path(str(WSGI_PATH), run_name="__main__")
        assert len(calls) == 1, f"Flask.run called {len(calls)} times"
        return calls[0]

    return _run


def test_wsgi_binds_loopback_without_debug_by_default(run_wsgi, monkeypatch):
    monkeypatch.delenv("FLASK_DEBUG", raising=False)
    monkeypatch.setenv("FLASK_PORT", "9599")
    kwargs = run_wsgi()
    assert kwargs["host"] == "127.0.0.1"
    assert kwargs["debug"] is False
    assert kwargs["port"] == 9599


def test_wsgi_enables_debug_only_when_flask_debug_is_1(run_wsgi, monkeypatch):
    monkeypatch.setenv("FLASK_DEBUG", "1")
    kwargs = run_wsgi()
    assert kwargs["debug"] is True
    assert kwargs["host"] == "127.0.0.1"


@pytest.mark.parametrize("value", ["0", "true", "yes", ""])
def test_wsgi_keeps_debug_off_for_other_flask_debug_values(run_wsgi, monkeypatch, value):
    monkeypatch.setenv("FLASK_DEBUG", value)
    assert run_wsgi()["debug"] is False
