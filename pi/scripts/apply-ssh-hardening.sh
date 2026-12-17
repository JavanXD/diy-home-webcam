#!/usr/bin/env bash
# Install OpenSSH drop-ins from hardening/sshd/ (idempotent).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
SRC="${ROOT}/hardening/sshd"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "run as root" >&2
  exit 1
fi

if [[ ! -d "$SRC" ]]; then
  echo "missing $SRC" >&2
  exit 1
fi

install -d -m 755 /etc/ssh/sshd_config.d
# Legacy DIY image / first-boot key-only drop-in (removed in password-SSH policy).
rm -f /etc/ssh/sshd_config.d/99-webcam-key-only.conf

for f in "$SRC"/*.conf; do
  [[ -f "$f" ]] || continue
  install -m 644 "$f" "/etc/ssh/sshd_config.d/$(basename "$f")"
done

if command -v sshd >/dev/null 2>&1; then
  sshd -t
elif command -v /usr/sbin/sshd >/dev/null 2>&1; then
  /usr/sbin/sshd -t
fi

systemctl reload ssh 2>/dev/null || systemctl reload sshd 2>/dev/null || true
echo "==> apply-ssh-hardening done"