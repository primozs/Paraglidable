# Issue 03: forecast_om.py entry point

Status: done

## Completed

- [x] `forecast_om.py` — single entry point: GRIB download → infer → OM output
- [x] `inc/grib_downloader.py` — bbox-limited NOAA fetch
- [x] `inc/forecast_om_core.py` — inference + OM write
- [x] Freshness guard, `--dry-run`, `--output-mode`, `--keep-grib`
- [x] Unit tests (21 passing)
- [ ] End-to-end run with real NOAA GRIB + model weights (Docker)

## Acceptance criteria

- [x] Entry point runs without synced gfs_global or tiler
- [x] Freshness guard skips redundant runs
- [ ] Runs cells model inference and writes spatial output (needs Docker E2E)
- [x] Fails cleanly on download/read errors
