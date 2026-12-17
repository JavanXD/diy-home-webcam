"""Config posture: fail CI if hardened settings are weakened or crawlers blocked."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

# 40-char lowercase hex (GitHub Action full SHAs)
_ACTION_SHA = re.compile(
    r"uses:\s*[\w./-]+@([0-9a-f]{40})\s*(?:#\s*v\d+)?",
    re.IGNORECASE,
)
_SYSTEMD_UNITS = [
    "pi/camera/systemd/webcam-camera.service",
    "pi/pipeline/systemd/webcam-pipeline.service",
    "pi/stream/systemd/webcam-stream.service",
    "pi/host/systemd/webcam-captive-redirect.service",
    "pi/host/systemd/webcam-update-check.service",
]

_REQUIRED_SYSTEMD = (
    "NoNewPrivileges=true",
    "ProtectSystem=strict",
    "ProtectHome=true",
)


def _read(repo_root: Path, rel: str) -> str:
    return (repo_root / rel).read_text(encoding="utf-8")


def _strip_jsonc(text: str) -> str:
    out: list[str] = []
    i = 0
    while i < len(text):
        if text[i : i + 2] == "//":
            while i < len(text) and text[i] != "\n":
                i += 1
            continue
        if text[i] == '"':
            out.append(text[i])
            i += 1
            while i < len(text):
                c = text[i]
                out.append(c)
                if c == "\\":
                    i += 1
                    if i < len(text):
                        out.append(text[i])
                elif c == '"':
                    break
                i += 1
            i += 1
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def _load_wrangler(repo_root: Path, rel: str) -> dict:
    raw = _read(repo_root, rel)
    return json.loads(_strip_jsonc(raw))


def test_wrangler_workers_dev_and_preview_off(repo_root: Path) -> None:
    for rel in ("webhosting/wrangler.jsonc", "examples/webhosting/wrangler.jsonc"):
        cfg = _load_wrangler(repo_root, rel)
        assert cfg.get("workers_dev") is False, rel
        assert cfg.get("preview_urls") is False, rel
        blob = json.dumps(cfg).lower()
        assert "workers.dev" not in blob
        assert "pages.dev" not in blob


def test_wrangler_limits_and_observability(repo_root: Path) -> None:
    cfg = _load_wrangler(repo_root, "webhosting/wrangler.jsonc")
    limits = cfg.get("limits") or {}
    assert limits.get("cpu_ms") == 50
    assert limits.get("subrequests") == 16
    obs = cfg.get("observability") or {}
    assert obs.get("enabled") is True
    assert obs.get("redact_query_string") is True


def test_wrangler_run_worker_first_and_no_plaintext_vars(repo_root: Path) -> None:
    cfg = _load_wrangler(repo_root, "webhosting/wrangler.jsonc")
    assets = cfg.get("assets") or {}
    rwf = assets.get("run_worker_first") or []
    assert "/robots.txt" in rwf
    assert "/sitemap.xml" in rwf
    assert "/example-live-webcam.jpg" in rwf
    assert "vars" not in cfg


def test_robots_allows_crawlers_and_ai(repo_root: Path) -> None:
    robots = _read(repo_root, "webhosting/site/robots.txt")
    lowered = robots.lower()
    assert re.search(r"allow:\s*/", lowered)
    assert not re.search(r"^\s*disallow:\s*/\s*$", lowered, re.M)
    assert "user-agent:" in lowered


def test_workflows_pin_actions_to_sha(repo_root: Path) -> None:
    wf_dir = repo_root / ".github" / "workflows"
    floating = re.compile(r"uses:\s*[\w./-]+@v\d+\b", re.IGNORECASE)
    for path in sorted(wf_dir.glob("*.yml")):
        text = path.read_text(encoding="utf-8")
        assert "pull_request_target" not in text, path.name
        for ln in text.splitlines():
            if "uses:" not in ln:
                continue
            assert not floating.search(ln), f"floating tag in {path.name}: {ln.strip()}"
            if re.search(r"uses:\s*[\w./-]+/", ln):
                assert _ACTION_SHA.search(ln), f"unpinned uses in {path.name}: {ln.strip()}"


def test_workflows_least_privilege_and_no_credential_persist(repo_root: Path) -> None:
    ci = _read(repo_root, ".github/workflows/ci.yml")
    assert re.search(r"^permissions:\s*$", ci, re.M)
    assert "contents: read" in ci
    assert "persist-credentials: false" in ci
    build = _read(repo_root, ".github/workflows/build-pi-image.yml")
    assert "contents: read" in build
    assert "persist-credentials: false" in build


def test_systemd_units_hardening_directives(repo_root: Path) -> None:
    for rel in _SYSTEMD_UNITS:
        body = _read(repo_root, rel)
        for needle in _REQUIRED_SYSTEMD:
            assert needle in body, f"{rel} missing {needle}"


def test_captive_redirect_non_root_bind(repo_root: Path) -> None:
    body = _read(repo_root, "pi/host/systemd/webcam-captive-redirect.service")
    assert "User=webcam" in body
    assert "CAP_NET_BIND_SERVICE" in body


def test_sshd_password_auth_owner_policy(repo_root: Path) -> None:
    """Lockout guard: owner uses password SSH; do not ship key-only drop-ins."""
    sshd99 = _read(repo_root, "hardening/sshd/99-webcam-sshd.conf")
    assert re.search(r"^\s*PasswordAuthentication\s+yes", sshd99, re.M | re.I)
    assert re.search(r"^\s*KbdInteractiveAuthentication\s+yes", sshd99, re.M | re.I)
    assert re.search(r"^\s*MaxAuthTries\s+3", sshd99, re.M)
    assert re.search(r"^\s*PermitRootLogin\s+no", sshd99, re.M)
    apply_ssh = _read(repo_root, "pi/scripts/apply-ssh-hardening.sh")
    assert "99-webcam-key-only.conf" in apply_ssh
    first_boot = _read(repo_root, "image/first-boot/webcam-image-first-boot.sh")
    assert "99-webcam-key-only" not in first_boot
    assert "PasswordAuthentication no" not in first_boot


def test_sshd_hardening_drop_in(repo_root: Path) -> None:
    sshd = _read(repo_root, "hardening/sshd/50-webcam-hardening.conf")
    assert "AllowTcpForwarding no" in sshd
    assert "PasswordAuthentication" not in sshd


def test_fail2ban_jail_posture(repo_root: Path) -> None:
    jail = _read(repo_root, "hardening/fail2ban/jail.d/webcam-local.conf")
    assert "[sshd]" in jail
    assert re.search(r"maxretry\s*=\s*5", jail)
    assert re.search(r"bantime\s*=\s*1h", jail)
    assert "[recidive]" in jail
    assert "enabled = true" in jail


def test_apply_update_tarball_includes_hardening(repo_root: Path) -> None:
    updates = _read(repo_root, "pi/pipeline/app/updates.py")
    assert '"hardening"' in updates or "'hardening'" in updates


def test_shipped_tree_never_disables_password_ssh(repo_root: Path) -> None:
    scan_roots = [
        repo_root / "pi",
        repo_root / "image",
        repo_root / "hardening",
    ]
    for base in scan_roots:
        for path in base.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            if path.suffix in {".md", ".jpg", ".png", ".gif", ".ico", ".svg"}:
                continue
            if path.name in {"apply-ssh-hardening.sh", "test_posture.py"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert "PasswordAuthentication no" not in text, f"password SSH disabled in {path.relative_to(repo_root)}"
            assert "99-webcam-key-only" not in text, f"legacy key-only in {path.relative_to(repo_root)}"


def test_unattended_upgrades_example_safe_defaults(repo_root: Path) -> None:
    text = _read(repo_root, "hardening/apt/unattended-upgrades.example")
    assert "Automatic-Reboot" in text
    assert '"false"' in text or "'false'" in text or "false" in text.split("Automatic-Reboot")[1][:40]
    assert "security" in text.lower()


def test_pigen_ref_pinned_not_master(repo_root: Path) -> None:
    script = _read(repo_root, "image/build-with-pi-gen.sh")
    assert 'PIGEN_REF="${PIGEN_REF:-bookworm-arm64}"' in script
    assert "master" not in script.split("PIGEN_REF")[1][:120]


def test_gitignore_blocks_secrets(repo_root: Path) -> None:
    gi = _read(repo_root, ".gitignore")
    for needle in (".env", "r2.env", ".dev.vars", "id_ed25519"):
        assert needle in gi


def test_day2_hardening_scripts_present(repo_root: Path) -> None:
    for rel in (
        "pi/scripts/apply-systemd-hardening.sh",
        "pi/scripts/apply-unattended-upgrades.sh",
        "pi/scripts/apply-fail2ban.sh",
        "scripts/worker-smoke.sh",
    ):
        path = repo_root / rel
        assert path.is_file(), rel
        assert path.stat().st_mode & 0o111


def test_deploy_worker_workflow_gated(repo_root: Path) -> None:
    text = _read(repo_root, ".github/workflows/deploy-worker.yml")
    assert "CLOUDFLARE_API_TOKEN" in text
    assert "worker-smoke.sh" in text
    assert "persist-credentials: false" in text