# Issue 05: Spot refinement ingest (Python)

Status: ready-for-agent

## Parent

[PRD](../PRD.md) — maps to open-meteo issue 06 (Python half)

## What to build

Run spots TensorFlow model during forecast_om and persist takeoff flyability keyed by spot ID for API consumption by open-meteo reader (issue 06 in open-meteo repo).

## Acceptance criteria

- [ ] Spots model inference integrated into forecast_om
- [ ] Takeoff flyability persisted in API-friendly storage (chunk OM or sidecar index)
- [ ] Spot metadata (id, name, lat, lon) included for lookup

## Blocked by

- [Issue 04](04-full-spatial-channels.md)
