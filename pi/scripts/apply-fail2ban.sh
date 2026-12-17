#!/usr/bin/env bash
# Install fail2ban jail drop-ins from hardening/fail2ban/ (idempotent).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
SRC="${ROOT}/hardening/fail2ban/jail.d"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "run as root" >&2
  exit 1
fi

if [[ ! -d "$SRC" ]]; then
  echo "missing $SRC" >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq fail2ban

install -d -m 755 /etc/fail2ban/jail.d
for f in "$SRC"/*.conf; do
  [[ -f "$f" ]] || continue
  install -m 644 "$f" "/etc/fail2ban/jail.d/$(basename "$f")"
done

systemctl enable fail2ban.service
systemctl restart fail2ban.service
echo "==> apply-fail2ban done"