# Infrastructure hardening (this repo)

Configuration in `hardening/` belongs to **diy-home-webcam**. Copy or include these files on the Pi and in operator workflows as documented below.

| Path | Applied by |
|------|------------|
| `sshd/50-webcam-hardening.conf`, `sshd/99-webcam-sshd.conf` | `pi/scripts/apply-ssh-hardening.sh` (removes legacy `99-webcam-key-only.conf`) |
| `fail2ban/jail.d/webcam-local.conf` | `pi/scripts/apply-fail2ban.sh` (also LAN Apply update tarball) |
| `nginx/security.conf` | `pi/scripts/apply-http-redirect.sh` → `/etc/nginx/conf.d/webcam-security.conf` |
| `sysctl/99-webcam-network.conf` | `pi/scripts/apply-sysctl-hardening.sh` (optional; see SECURITY-HARDENING.md) |
| `apt/unattended-upgrades.example` | `pi/scripts/apply-unattended-upgrades.sh` when `/etc/webcam-pipeline/unattended-upgrades.enable` exists |
| `tests/` | `pytest hardening/tests` (CI security job) |

Shipped **systemd** hardening lives next to each unit under `pi/*/systemd/` and `pi/host/systemd/`.

**Cloudflare Worker** hardening is in `webhosting/wrangler.jsonc` (and `examples/webhosting/wrangler.jsonc`).

**GitHub Actions** hardening is in `.github/workflows/*.yml` (pinned SHAs, least privilege, `persist-credentials: false`).