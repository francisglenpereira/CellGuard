#!/usr/bin/env bash
# Smoke test a running CellGuard: page served, sample parsed, audited, one exact leak found.
set -euo pipefail
base="${1:?usage: smoke.sh http://host:port}"
here="$(cd "$(dirname "$0")/.." && pwd)"
curl -sf "$base/api/health"; echo
curl -sf "$base/" | grep -q "CellGuard"
table=$(curl -sf --data-binary "@$here/samples/reference_4x4.csv" -H 'content-type: text/csv' "$base/api/parse")
body="${table%\}},\"config\":{\"required_width\":5}}"
out=$(curl -sf -H 'content-type: application/json' -d "$body" "$base/api/audit")
[ "$(grep -c '"status": "exact"' <<<"$out")" = "1" ]
grep -q '"type": "done", "complete": true' <<<"$out"
echo "smoke test passed"
