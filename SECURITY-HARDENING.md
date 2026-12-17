# Security hardening inventory

Infrastructure and runtime hardening for **diy-home-webcam** (not browser CSP / security headers policy — those stay in `webhosting/site/_headers` for the static site only). Status: **applied** | **proposed** | **n/a**. **Tests** name the guard (CI unless noted).

## Raspberry Pi — systemd (`webcam` user)

| Setting | Status | Tests |
|---------|--------|-------|
| `User=webcam` / dedicated system user | applied | provision scripts |
| `NoNewPrivileges`, `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`, address families, caps | applied | `hardening/tests/test_posture.py::test_systemd_units_hardening_directives`, `test_captive_redirect_non_root_bind` |
| Day-2 unit refresh without full reprovision | applied | `pi/scripts/apply-systemd-hardening.sh` + posture `test_day2_hardening_scripts_present` |

## Raspberry Pi — OpenSSH / fail2ban / nginx / sysctl / secrets / polkit

| Setting | Status | Tests |
|---------|--------|-------|
| Password SSH (`99-webcam-sshd.conf`: `PasswordAuthentication yes`, `MaxAuthTries 3`, …) | applied | `test_sshd_password_auth_owner_policy`, `test_shipped_tree_never_disables_password_ssh` |
| Remove legacy `99-webcam-key-only.conf` on install | applied | `apply-ssh-hardening.sh` |
| fail2ban `sshd` (5 tries / 1h) + `recidive` | applied | `test_fail2ban_jail_posture`, `apply-fail2ban.sh` (provision + Apply update) |
| SSH forwarding/crypto baseline (`50-webcam-hardening.conf`) | applied | `test_sshd_hardening_drop_in` |
| Imager SSH public key **only** (disable password) | **proposed** | Owner uses password login; keys remain optional via `PubkeyAuthentication yes` |
| `hardening/` in Apply update tarball | applied | `test_apply_update_tarball_includes_hardening`, `test_updates_hardening.py` |
| nginx `server_tokens off`, TLS 1.2+ | applied | `hardening/nginx`, `pi/host/nginx` (provision) |
| sysctl network baseline | applied | `apply-sysctl-hardening.sh` |
| `/etc` env permissions, image has no R2 keys | applied | image stage + `.gitignore` (`test_gitignore_blocks_secrets`) |
| polkit allowlists | applied | `pi/pipeline/systemd/50-webcam-*.rules` |

## Python runtime (Pi)

| Setting | Status | Tests |
|---------|--------|-------|
| `PYTHONDONTWRITEBYTECODE=1` | applied | systemd units in posture test |
| `_fetch_json` http(s) only (LAN health metrics) | applied | `pi/pipeline/tests/test_fetch_json_hardening.py` + Bandit (no B310 skip) |

## Cloudflare Worker (`webhosting/`)

| Setting | Status | Tests |
|---------|--------|-------|
| `workers_dev` / `preview_urls` false | applied | `test_wrangler_workers_dev_and_preview_off` |
| `limits.cpu_ms` 50, `subrequests` 16 | applied | `test_wrangler_limits_and_observability` |
| `observability` + `redact_query_string` | applied | same |
| `run_worker_first` live + SEO paths | applied | `test_wrangler_run_worker_first_and_no_plaintext_vars` |
| No secrets in `vars` | applied | same |
| CI deploy + live smoke | applied (gated) | `.github/workflows/deploy-worker.yml` — runs only if `CLOUDFLARE_API_TOKEN` secret set; curl via `scripts/worker-smoke.sh` |
| Zone WAF / Bot Fight / AI crawler (dashboard) | **proposed** | Not in repo; `robots.txt` Allow `/` guarded by `test_robots_allows_crawlers_and_ai` + worker smoke |

## GitHub Actions

| Setting | Status | Tests |
|---------|--------|-------|
| `permissions: contents: read`, SHA-pinned `uses@`, no `pull_request_target` | applied | `test_workflows_pin_actions_to_sha`, `test_workflows_least_privilege_and_no_credential_persist` |
| `persist-credentials: false` | applied | same + deploy workflow posture |
| Scanners + `wrangler deploy --dry-run` | applied | `ci.yml` security job |
| Dependabot | applied | `.github/dependabot.yml` |

## pi-gen / Docker image build

| Setting | Status | Tests |
|---------|--------|-------|
| pi-gen ref pinned `bookworm-arm64` | applied | `test_pigen_ref_pinned_not_master` |
| Non-root pi-gen Docker build | **proposed** | Upstream `build-docker.sh` requires privileged Docker on the builder host |
| OS image digest pin | **n/a** | pi-gen pulls Bookworm at build time |

## Operator-only (remain proposed)

| Item | Why | Tests |
|------|-----|-------|
| `unattended-upgrades` on a running Pi | Reboot/apt policy — opt-in via `/etc/webcam-pipeline/unattended-upgrades.enable` | `apply-unattended-upgrades.sh`, `test_unattended_upgrades_example_safe_defaults` |
| Re-flash / SSH `provision.sh` on old Pis | Physical/SSH access required | `apply-systemd-hardening.sh` reduces need to full reprovision |
| Rotate R2 keys | Secret rotation decision | n/a |
| `CLOUDFLARE_*` GitHub secrets | Not visible to CI bot; deploy skips until you add them | `deploy-worker` gate step logs skip |

## Verification

- Local: `make test`, `python3 -m pytest hardening/tests -q`, `./scripts/smoke-local.sh`, `cd webhosting && npx wrangler deploy --dry-run`
- CI: `.github/workflows/ci.yml`
- Deploy: `.github/workflows/deploy-worker.yml` (optional)