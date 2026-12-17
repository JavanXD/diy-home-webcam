#!/usr/bin/env bash
# Install Pi services (camera :8080 + pipeline :8090 + stream Extra :8081).
# Home Assistant only consumes the package YAML; it does not run this code.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "==> camera appliance"
"$ROOT/pi/camera/scripts/provision.sh"

echo "==> pipeline (same host, :8090)"
"$ROOT/pi/pipeline/scripts/provision.sh"

echo "==> stream Extra (LAN MJPEG :8081, go2rtc-friendly)"
"$ROOT/pi/stream/scripts/provision.sh"

echo "==> setup Wi-Fi AP helper (no-op on already-configured Wi-Fi)"
sudo "$ROOT/pi/scripts/install-setup-ap.sh"

echo "==> overnight DIY update check timer (opt-in in LAN UI; default off)"
sudo "$ROOT/pi/scripts/install-update-check.sh"

echo "==> SSH + fail2ban + sysctl hardening"
sudo "$ROOT/pi/scripts/apply-ssh-hardening.sh"
sudo "$ROOT/pi/scripts/apply-fail2ban.sh"
sudo "$ROOT/pi/scripts/apply-sysctl-hardening.sh"

echo "==> refresh systemd unit hardening"
sudo "$ROOT/pi/scripts/apply-systemd-hardening.sh"

echo "==> optional unattended-upgrades (opt-in file)"
sudo "$ROOT/pi/scripts/apply-unattended-upgrades.sh" || true

echo "==> Pi ready: :8080 capture, :8090 variants, :8081 LAN MJPEG Extra."
echo "    HA stills: examples/homeassistant/webcam.yaml"
echo "    HA live (go2rtc): examples/homeassistant/go2rtc.yaml + lovelace-live.yaml"
echo "    First-boot without Imager Wi-Fi: join SSID Webcam-Setup (password webcam-setup) → http://10.42.0.1:8090/setup/ui"
