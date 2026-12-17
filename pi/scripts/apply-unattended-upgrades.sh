#!/usr/bin/env bash
# Opt-in unattended security upgrades (reboot stays off in shipped config).
# Enable: sudo touch /etc/webcam-pipeline/unattended-upgrades.enable
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
ENABLE="${WEBCAM_UNATTENDED_ENABLE:-/etc/webcam-pipeline/unattended-upgrades.enable}"
EXAMPLE="${ROOT}/hardening/apt/unattended-upgrades.example"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "run as root" >&2
  exit 1
fi

if [[ ! -f "$ENABLE" ]]; then
  echo "skip: create $ENABLE to opt in"
  exit 0
fi

if [[ ! -f "$EXAMPLE" ]]; then
  echo "missing $EXAMPLE" >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq unattended-upgrades apt-listchanges
install -d -m 755 /etc/apt/apt.conf.d
install -m 644 "$EXAMPLE" /etc/apt/apt.conf.d/50unattended-upgrades-webcam
systemctl enable unattended-upgrades.service 2>/dev/null || true
echo "==> unattended-upgrades enabled (Automatic-Reboot false in shipped config)"