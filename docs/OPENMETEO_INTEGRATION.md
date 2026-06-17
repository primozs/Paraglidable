# Open-Meteo integration (Stenar)

Paraglidable ML forecast ingested as the **`paraglidable_flyability`** domain on the Stenar Open-Meteo fork.

Full cross-repo PRD: [open-meteo/.scratch/paraglidable-flyability/PRD.md](../../open-meteo/.scratch/paraglidable-flyability/PRD.md)

Paraglidable-repo issues: [.scratch/paraglidable-flyability/issues/](../.scratch/paraglidable-flyability/issues/)

## Pipeline (Stenar path)

Self-contained in this repo — **no dependency on synced `gfs_global`**:

```
NOAA bbox GRIB  →  grib_downloader.py  →  TensorFlow inference  →  om_spatial_writer.py
                                                          ↓
                                                forecast_om.py
                                                          ↓
                              data_spatial/paraglidable_flyability/
```

Legacy path (`forecast.py` → global GRIB → tiler → PNG/PHP) remains for paraglidable.com.

## Running forecast_om.py

```bash
cd neural_network
pip install -r requirements-openmeteo.txt
export DATA_SPATIAL_DIRECTORY=/path/to/data_spatial

# Inspect GRIB download plan (no network download, no TensorFlow)
python forecast_om.py --dry-run --bbox alps --max-days 3

# Full ingest (Docker image with TensorFlow + pygrib + model weights)
python forecast_om.py --bbox full --max-days 10 --output-mode full
```

| Flag / env | Purpose |
|------------|---------|
| `--bbox alps\|full` / `PARAGLIDABLE_BBOX` | NOAA filter + crop region |
| `--max-days N` | Limit forecast days (default: 10) |
| `--dry-run` | Print GRIB fetch plan only |
| `--keep-grib` | Do not delete cached GRIB after each day |
| `--output-mode minimal\|full` / `PARAGLIDABLE_OUTPUT_MODE` | Two channels (default) or all 28 spatial channels |
| `DATA_SPATIAL_DIRECTORY` | Write output catalog root |
| `PARAGLIDABLE_GRIB_CACHE` | Temp GRIB dir (default: `/tmp/paraglidableGribCache`) |
| `PARAGLIDABLE_SPATIAL_DOMAIN` | Output domain dir (default: `paraglidable_flyability`) |

Each forecast calendar day downloads three bbox-filtered GRIB files (06, 12, 18 UTC), runs the cells model, and writes one `paraglidable_flyability` spatial timestep (valid at 12:00 UTC).

Requires [`omfiles`](https://github.com/open-meteo/python-omfiles) for OM output and **pygrib** for GRIB input (same as legacy `forecast.py`).

## Weather input (GRIB)

Downloaded via NOAA nomads filter API with Paraglidable bbox bounds from [`paraglidable_bbox.py`](../neural_network/inc/paraglidable_bbox.py). All model variables from `GfsData` are requested, including `ABSV` and `CWAT`.

Implementation: [`neural_network/inc/grib_downloader.py`](../neural_network/inc/grib_downloader.py).

Freshness: latest GFS init time from NOAA; skip if already processed (marker in `PARAGLIDABLE_LAST_RUN_DIR`).

## Display bbox

Forecast crop matches [`g_latLngBoundingBox`](../www/js/paraglidable_lib.js):

- Latitude: 31.952°N – 66.5°N
- Longitude: −10.55°E – 33.75°E

## Output spatial variables (28 channels)

Written from `predict.py` cell forecast export — see [`neural_network/inc/paraglidable_spatial_variables.py`](../neural_network/inc/paraglidable_spatial_variables.py).

## Map rendering

See [MAP_VISUALIZATION.md](MAP_VISUALIZATION.md).

## Open-Meteo repo (not in this repository)

- **Map / spatial catalog client docs:** [open-meteo/docs/paraglidable-flyability.md](../../open-meteo/docs/paraglidable-flyability.md)
- **Grid reference:** [open-meteo/docs/map-client-spatial-grids.md](../../open-meteo/docs/map-client-spatial-grids.md#paraglidable-flyability-paraglidable_flyability)
- nginx serves rsynced catalog from open-meteo `data_spatial` volume
- Future: Swift `paraglidable_flyability` domain + `/v1/forecast` reader — **spatial catalog only** (same pattern as `soaring_alps`; no `data/paraglidable_flyability/` chunks)
- **No** `gfs_global` ingest extension required

## Production deploy (Stenar)

Standalone stack with own volume; results rsynced to open-meteo. See **[deploy/deploy.md](../deploy/deploy.md)**.

```bash
./deploy/build.sh 0.0.1
./deploy/run-forecast.sh          # forecast + rsync (use in crontab)
./deploy/run-forecast.sh --dry-run
```

Cron/crontab examples: **[deploy/deploy.md](../deploy/deploy.md)** (forecast and rsync in one `run-forecast.sh` call).

Host paths (default):

- Local output: `/drives/drive2/paraglidable/data/data_spatial/paraglidable_flyability/`
- Rsync destination: `/drives/drive2/meteo/data/data_spatial/paraglidable_flyability/`
- Model weights: `/drives/drive2/paraglidable/data/models/CLASSIFICATION_1.0.0/`
