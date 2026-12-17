"""Regression: metrics health fetch stays LAN-only http(s)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(ROOT))

from app.system_ops import _fetch_json, health_url_from_source  # noqa: E402


def test_health_url_from_source_http():
    assert health_url_from_source("http://127.0.0.1:8080/raw.jpg") == "http://127.0.0.1:8080/health"
    assert health_url_from_source("https://home-webcam.local:8080/raw.jpg").endswith("/health")


def test_fetch_json_rejects_non_http_schemes(monkeypatch):
    calls: list[str] = []

    def fake_urlopen(req, timeout=0):  # noqa: ARG001
        calls.append(req.full_url)
        raise AssertionError("should not open")

    import urllib.request

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    assert _fetch_json("file:///etc/passwd") is None
    assert _fetch_json("gopher://127.0.0.1/health") is None
    assert calls == []


def test_fetch_json_accepts_http(monkeypatch):
    payload = {"status": "ok"}

    class Resp:
        def read(self):
            return json.dumps(payload).encode()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    import urllib.request

    def fake_urlopen(req, timeout=0):  # noqa: ARG001
        assert req.full_url.startswith("http://127.0.0.1:8090/")
        return Resp()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    out = _fetch_json("http://127.0.0.1:8090/health")
    assert out == payload