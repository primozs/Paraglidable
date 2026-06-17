# Issue 01: Bbox GRIB weather input

Status: done

## Completed

- [x] `inc/grib_downloader.py` — bbox-limited NOAA filter download (all GfsData vars incl. ABSV/CWAT)
- [x] `forecast_om.py` wired to GRIB via `ForecastData.readWeatherData`
- [x] Unit tests in `tests/test_grib_downloader.py`
- [ ] End-to-end run with real NOAA GRIB + model weights (Docker)

## Parent

[PRD](../PRD.md)

## What was built

Self-contained weather fetch for Stenar: no synced `gfs_global`, no intermediate input OM catalog. `forecast_om.py` downloads bbox GRIB, assembles `meteo_matrix` via legacy `GribReader`, runs inference, writes `paraglidable_flyability` output only.

## Acceptance criteria

- [x] Bbox-limited GRIB download (not global)
- [x] All `GfsData.parameters_vector_all` variables requested
- [x] Bbox crop from lat/lon metadata via `compute_bbox_crops`
- [ ] Golden-path parity vs legacy global GRIB on fixture (optional QA)

## Supersedes

- gfs_global OM reader as runtime input path (`gfs_om_reader.py` retained for reference/tests only)
- open-meteo gfs_global ingest extension (cancelled)
