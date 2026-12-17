#!/usr/bin/env bash
# Post-deploy smoke for the public Worker (SEO + live path). No secrets printed.
set -euo pipefail

BASE="${1:-}"
if [[ -z "$BASE" ]]; then
  echo "usage: $0 https://your-webcam.example" >&2
  exit 2
fi
BASE="${BASE%/}"

curl_check() {
  local path="$1"
  local expect="$2"
  local code
  code="$(curl -sS -o /tmp/webcam-smoke-body.txt -w '%{http_code}' "${BASE}${path}")"
  echo "  ${path} → HTTP ${code} (expect ${expect})"
  case "$expect" in
    200|503) [[ "$code" == "200" || "$code" == "503" ]] || return 1 ;;
    *) [[ "$code" == "$expect" ]] || return 1 ;;
  esac
}

echo "==> worker smoke ${BASE}"
curl_check "/robots.txt" 200
grep -Eqi 'allow:[[:space:]]*/' /tmp/webcam-smoke-body.txt
if grep -Eqi '^[[:space:]]*disallow:[[:space:]]*/[[:space:]]*$' /tmp/webcam-smoke-body.txt; then
  echo "robots.txt blocks entire site" >&2
  exit 1
fi
curl_check "/sitemap.xml" 200
curl_check "/example-live-webcam.jpg" 200/503
curl_check "/history/secret.jpg" 404
curl_check "/original/secret.jpg" 404
echo "==> worker smoke ok"