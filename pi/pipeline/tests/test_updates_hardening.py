"""Apply update must sync hardening/ and run platform scripts on the Pi."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(ROOT))

from app import updates  # noqa: E402


def test_sync_paths_include_hardening():
    assert "hardening" in updates._SYNC_REL_PATHS


def test_apply_platform_hardening_invokes_scripts(tmp_path: Path, monkeypatch):
    calls: list[str] = []

    def fake_run(cmd, **kwargs):  # noqa: ANN001, ARG001
        calls.append(cmd[0])
        return subprocess_completed()

    import subprocess

    monkeypatch.setattr(updates.os, "geteuid", lambda: 0)
    monkeypatch.setattr(updates.subprocess, "run", fake_run)

    root = tmp_path / "opt"
    scripts = root / "pi" / "scripts"
    scripts.mkdir(parents=True)
    for name in ("apply-ssh-hardening.sh", "apply-fail2ban.sh"):
        p = scripts / name
        p.write_text("#!/bin/sh\ntrue\n", encoding="utf-8")
        p.chmod(0o755)

    updates._apply_platform_hardening(root)
    assert len(calls) == 2
    assert calls[0].endswith("apply-ssh-hardening.sh")
    assert calls[1].endswith("apply-fail2ban.sh")


def subprocess_completed():
    class R:
        returncode = 0

    return R()