#!/bin/bash
# verify-spatial-catalog.sh — check paraglidable_flyability latest.json grid contract.
#
# Usage:
#   ./deploy/verify-spatial-catalog.sh
#   HOST=https://meteo.stenar.si ./deploy/verify-spatial-catalog.sh

set -euo pipefail

HOST="${HOST:-https://meteo.stenar.si}"
URL="${HOST%/}/data_spatial/paraglidable_flyability/latest.json"

payload="$(curl -fsS "$URL")"
echo "$payload" | python3 -c "
import json, sys
d = json.load(sys.stdin)
lon = d.get('grid_lon_min')
if lon is None:
    raise SystemExit('FAIL: grid_lon_min missing in latest.json')
lon = float(lon)
if not (-180.0 <= lon <= 180.0):
    raise SystemExit(
        f'FAIL: grid_lon_min={lon} not in [-180, 180] '
        '(re-run ./deploy/run-forecast.sh after grid contract fix)'
    )
print(f'OK: grid_lon_min={lon} (WGS84)')
"

echo "Catalog URL: $URL"
