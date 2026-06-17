# Issue 04: Full 28-channel spatial output

Status: in progress

## Progress

- [x] `extract_all_channels()` — 28 channels matching `predict.py` / tiler export
- [x] `--output-mode full` on `forecast_om.py`
- [x] Unit test for channel count and order
- [ ] End-to-end full-bbox run with real gfs_global + model weights

[PRD](../PRD.md) — maps to open-meteo issue 04 (Python half)

## What to build

Expand OM writer and forecast_om to emit all predict.py channels across full Paraglidable bbox, 10 days × 06/12/18 UTC. Point API (open-meteo issue 05) reads these spatial files directly — no separate API chunk writer in Python.

## Acceptance criteria

- [ ] All 28 prediction channels written as named spatial OM children
- [ ] Full display bbox (Europe/Africa/Med/Red Sea) on GFS 0.25° grid
- [ ] Spatial catalog shape integration test passes

## Blocked by

- [Issue 03](03-forecast-om-entrypoint.md)
