#!/usr/bin/env bash
# Day-2: refresh hardened systemd units from this repo (no full reprovision).
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"

if [[ "$(id -u)" -ne 0 ]]; then
  echo "run as root" >&2
  exit 1
fi

units=(
  "${ROOT}/pi/camera/systemd/webcam-camera.service"
  "${ROOT}/pi/pipeline/systemd/webcam-pipeline.service"
  "${ROOT}/pi/stream/systemd/webcam-stream.service"
  "${ROOT}/pi/host/systemd/webcam-captive-redirect.service"
  "${ROOT}/pi/host/systemd/webcam-setup-ap.service"
  "${ROOT}/pi/host/systemd/webcam-update-check.service"
  "${ROOT}/pi/host/systemd/webcam-update-apply.service"
)

for src in "${units[@]}"; do
  [[ -f "$src" ]] || continue
  install -m 644 "$src" "/etc/systemd/system/$(basename "$src")"
done

systemctl daemon-reload
echo "==> apply-systemd-hardening: units installed (restart services when ready)"