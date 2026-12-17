# Security hardening inventory

Infrastructure and runtime hardening for **diy-home-webcam** (not browser CSP / security headers policy — those stay in `webhosting/site/_headers` for the static site only). Status: **applied** = in repo and installed by provision/first-boot or CI; **proposed** = documented but needs operator decision or manual step; **n/a** = not used in this project.

## Raspberry Pi — systemd (`webcam` user)

| Setting | Status | Notes |
|---------|--------|-------|
| `User=webcam` / dedicated system user | applied | `pi/*/scripts/provision.sh` |
| `NoNewPrivileges=true` | applied | camera, pipeline, stream, update-check |
| `ProtectSystem=strict` + `ProtectHome=true` | applied | all long-running app units |
| `PrivateTmp=true` | applied | app units |
| `RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6` | applied | app units |
| `CapabilityBoundingSet=` (empty) | applied | camera, pipeline, stream, update-check |
| `LockPersonality`, `RestrictRealtime`, `RestrictSUIDSGID`, `RestrictNamespaces` | applied | camera, pipeline, stream |
| `PrivateDevices=true` | applied | pipeline, stream; **false** on camera (libcamera) |
| `ReadWritePaths=…` least privilege | applied | per-service in `pi/*/systemd/*.service` |
| `AmbientCapabilities=CAP_NET_BIND_SERVICE` for captive redirect | applied | `webcam-captive-redirect.service` as `webcam` (not root on :80) |
| `ProtectSystem` on update-apply (root oneshot) | applied | narrow `ReadWritePaths` only |

## Raspberry Pi — OpenSSH

| Setting | Status | Notes |
|---------|--------|-------|
| Per-device AP + SSH passwords | applied | `webcam-device-credentials.sh`, first-boot |
| Key-only SSH when Imager keys present | applied | `99-webcam-key-only.conf` in first-boot |
| `PermitRootLogin no`, no forwarding, max auth tries | applied | `hardening/sshd/50-webcam-hardening.conf` via `apply-ssh-hardening.sh` |

## Raspberry Pi — nginx (LAN redirect)

| Setting | Status | Notes |
|---------|--------|-------|
| `server_tokens off` | applied | `hardening/nginx/security.conf` |
| TLS 1.2+ only, cipher suite | applied | `pi/host/nginx/webcam-port-redirect.conf` |
| Self-signed LAN cert | applied | `apply-http-redirect.sh` |

## Raspberry Pi — kernel/network

| Setting | Status | Notes |
|---------|--------|-------|
| `rp_filter`, ignore redirects, `tcp_syncookies` | applied | `hardening/sysctl/99-webcam-network.conf` via `apply-sysctl-hardening.sh` |

## Raspberry Pi — secrets on disk

| Setting | Status | Notes |
|---------|--------|-------|
| `/etc/webcam-pipeline/env` mode 600/640 root:webcam | applied | provision + image stage |
| No R2 keys in image | applied | `image/stage-webcam/00-webcam/01-run.sh` |
| `.gitignore` for env, keys, r2.env | applied | repo root |

## Raspberry Pi — polkit

| Setting | Status | Notes |
|---------|--------|-------|
| Allowlist reboot / Wi‑Fi / service restart for `webcam` | applied | `pi/pipeline/systemd/50-webcam-*.rules` |

## Python runtime (Pi services)

| Setting | Status | Notes |
|---------|--------|-------|
| `PYTHONDONTWRITEBYTECODE=1` | applied | systemd units |
| `subprocess` without `shell=True` | applied | code + Bandit skips documented in `.bandit` |
| venv deps pinned in `requirements.txt` | applied | Dependabot pip ecosystems |

## Cloudflare Worker (`webhosting/`)

| Setting | Status | Notes |
|---------|--------|-------|
| `workers_dev: false`, `preview_urls: false` | applied | `wrangler.jsonc` |
| R2 binding only (no KV secrets in vars) | applied | use `wrangler secret` for any future tokens |
| `limits.cpu_ms: 50` | applied | Free-tier pin |
| `observability.enabled` + `redact_query_string` | applied | wrangler |
| `assets.run_worker_first` for live + SEO paths | applied | matches `worker/src/index.ts` |
| `compatibility_date` pinned | applied | `2026-09-01` |
| Live deploy from CI | n/a | **Manual:** `cd webhosting && npx wrangler deploy` with operator credentials |
| Zone WAF / Bot Fight / AI crawler policy | proposed | Per-zone baseline on Cloudflare dashboard (see operator `cloudflare-baseline` skill); not in this repo |

## GitHub Actions

| Setting | Status | Notes |
|---------|--------|-------|
| Top-level `permissions: contents: read` | applied | `ci.yml` |
| Job-level least privilege | applied | `build-pi-image` uses conditional `contents: write` on release only |
| Third-party actions pinned to commit SHA | applied | both workflows |
| `persist-credentials: false` on checkout | applied | both workflows |
| No `pull_request_target` | n/a | not used |
| gitleaks, bandit, pip-audit, shellcheck, actionlint, npm audit | applied | `ci.yml` security job |
| `wrangler deploy --dry-run` | applied | security job |
| Dependabot (`pip`, `npm`, `github-actions`) | applied | `.github/dependabot.yml` |

## pi-gen / Docker image build

| Setting | Status | Notes |
|---------|--------|-------|
| pi-gen git ref pinned (`bookworm-arm64`) | applied | `image/build-with-pi-gen.sh` |
| No secrets in image config | applied | `image/config` |
| Non-root in pi-gen container | proposed | Upstream pi-gen `build-docker.sh` runs privileged; operator hardening is host Docker policy |
| Image digest pin for base OS | n/a | pi-gen pulls RPi OS per `RELEASE=bookworm` at build time |

## Optional operator steps (proposed)

| Setting | Status | Notes |
|---------|--------|-------|
| `unattended-upgrades` for Debian security | proposed | Copy `hardening/apt/unattended-upgrades.example` — may reboot; not enabled by default |
| Re-flash / SSH deploy to apply new units on running Pis | proposed | Existing Pis need `provision.sh` or service unit sync + `daemon-reload` |
| Rotate R2 keys | proposed | Operator decision if exposure suspected |
| Disable setup AP forever | applied | `/etc/webcam-pipeline/setup-ap.disabled` (documented in `docs/diy/SECURITY.md`) |

## Verification

- Local: `make test`, `./scripts/smoke-local.sh`, `cd webhosting && npm ci && npx wrangler deploy --dry-run`
- CI: `.github/workflows/ci.yml` on push to `main`
- Live Worker: operator deploy + `curl` production URL from your `wrangler.jsonc` route (template uses `webcam.example.com`)
- Live Pi: LAN `:8080/health`, `:8090/health` after provision (not reachable from this CI environment)