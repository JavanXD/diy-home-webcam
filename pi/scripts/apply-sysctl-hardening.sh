#!/usr/bin/env bash
# Install sysctl drop-in from hardening/sysctl/ (idempotent).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
SRC="${ROOT}/hardening/sysctl/99-webcam-network.conf"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "run as root" >&2
  exit 1
fi

if [[ ! -f "$SRC" ]]; then
  echo "missing $SRC" >&2
  exit 1
fi

install -d -m 755 /etc/sysctl.d
install -m 644 "$SRC" /etc/sysctl.d/99-webcam-network.conf
sysctl --system >/dev/null
echo "==> apply-sysctl-hardening done"