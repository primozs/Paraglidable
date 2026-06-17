# Architecture

## Overview

Paraglidable is a three-stage pipeline:

1. **Neural network** — learns flyability from historical GFS weather and XC flight reports
2. **Tiler** — turns per-cell predictions into colored map tiles and spot GeoJSON
3. **Web frontend** — serves an interactive Leaflet map and a PHP API

```mermaid
flowchart LR
    subgraph sources [Data sources]
        GFS[NOAA GFS GRIB]
        Flights[XC flight reports]
        Elevation[Elevation tiles]
    end

    subgraph nn [neural_network/]
        Train[train.py]
        Forecast[forecast.py]
        Predict[inc/predict.py]
        Model[inc/model.py]
    end

    subgraph tiler [tiler/Tiler]
        TilerProg[Tiler C++ binary]
    end

    subgraph www [www/]
        Map[Leaflet map]
        API[apps/api/get.php]
        Tiles[data/tiles/]
    end

    Flights --> Train
    GFS --> Train
    Train --> Model
    GFS --> Forecast
    Model --> Predict
    Predict --> TilerProg
    TilerProg --> Tiles
    Tiles --> Map
    Tiles --> API
    Elevation --> TilerProg
    Elevation --> API
```

## Problem formulation

Flyability is treated as a **classification** problem:

- **Input (X):** GFS weather in a 1°×1° grid cell at multiple pressure levels and hours (06:00, 12:00, 18:00)
- **Output (Y):** Whether at least one flight was reported in that cell on that day

A reported flight implies flyability, but the absence of a flight does **not** imply non-flyability. The model accounts for this with a **Population Block** that models how many pilots are likely to fly in each cell/spot.

Two model variants are trained jointly:

| Model | Scope | Output use |
|-------|-------|------------|
| **Cells** | Whole 1°×1° cell | Map tile coloring |
| **Spots** | Individual take-off sites | Per-spot flyability markers |

See [neural network documentation](../neural_network/README.md) for block diagrams (Wind Block, Population Block, Flyability Block, Crossability Block).

## Neural network (`neural_network/`)

### Key modules

| Module | Role |
|--------|------|
| `inc/dataset.py` | Loads flights, weather, spots, and training-day splits |
| `inc/model.py` | TensorFlow/Keras model definitions (cells + spots) |
| `inc/trained_model.py` | Loads saved weights and normalization parameters |
| `inc/predict.py` | Runs inference on meteo matrices |
| `inc/forecast_data.py` | Prepares live GFS data for prediction |
| `inc/grib.py` / `inc/grib_reader.py` | GRIB file parsing |
| `inc/grid_latlon.py` | Geographic grid utilities and color mapping |
| `inc/tiles_maths.py` | Tile coordinate math (shared with tiler) |

### Entry points

| Script | Purpose |
|--------|---------|
| `train.py` | Train cells and spots models; writes weights to `bin/models/` |
| `forecast.py` | Download GFS, run prediction for 10 days, invoke tiler |
| `generate_anl_tiles.py` | Generate analysis tiles from training data |
| `plot_training.py` | Visualize training metrics |

### Training data (`bin/data/`)

Downloaded via `scripts/download_data.py` from Google Drive. Includes:

- `flights_by_cell_day.pkl` — flight reports grouped by cell and day
- `meteo_content_by_cell_day.pkl` — historical GFS analysis per cell/day
- `spots.pkl` / `spots_by_cell.pkl` — take-off site locations
- `sorted_cells_latlon.pkl` — training grid (Alps-focused)
- `mountainess_by_cell_alt.pkl` — terrain roughness per cell

### Trained models (`bin/models/`)

Default production model: `CLASSIFICATION_1.0.0/weights/`

## Forecast pipeline (`forecast.py`)

When run (typically on a cron schedule in production):

1. **Detect new GFS run** — polls NOAA NOMADS for the latest 0.25° GFS forecast
2. **Download GRIB** — fetches required variables for 10 forecast days at 06/12/18 UTC
3. **Predict** — cells model → grid predictions; spots model → per-takeoff predictions
4. **Write outputs:**
   - `/tmp/predictions.txt` — lat/lon/value tuples for the tiler
   - `www/data/tiles/{date}/spots.json` — GeoJSON of spot flyability
   - `www/data/tiles/{date}/progress.txt` — generation progress (0–100)
5. **Invoke tiler** — C++ `Tiler` binary renders PNG tiles and binary `.data` tiles
6. **Track freshness** — `/tmp/lastForecastTime/{date}` prevents redundant runs

Environment detection in `Forecast.__init__`:

- **Production** (`on_the_server()`): tiles under `/var/www/html/data/tiles`
- **Docker** (`in_docker()`): tiles under `www/data/tiles`

## Tiler (`tiler/Tiler/`)

A **Qt 5 C++** application that:

1. Reads prediction points from `predictions.txt`
2. Interpolates values onto a 256×256 pixel tile grid using inverse-distance weighting
3. Overlays predictions on elevation-aware terrain (mountain areas get different treatment)
4. Writes per-zoom-level tiles:
   - `{date}/{zoom}/{tx}/{ty}.png` — colored map overlay
   - `{date}/256/{zoom}/{tx}/{ty}.data` — raw byte values (0–255 → 0.0–1.0 flyability)
5. Respects geographic borders from `data/Europe_africa_med_red.geo.json`
6. Skips ocean tiles listed in `data/skippedTiles.txt`

Built with `scripts/build_tiler.sh` (runs `tiler/Tiler/build.sh`).

Elevation data comes from `www/data/elevation/` (downloaded via `scripts/download_elevation_tiles.py`).

## Web frontend (`www/`)

### Pages

| File | Audience |
|------|----------|
| `index.html` | Desktop map UI |
| `mobile.html` | Mobile-optimized UI |
| `mobileAndroid.html` | Android-specific variant |

### Client JavaScript

| File | Role |
|------|------|
| `js/paraglidable_lib.js` | Shared utilities: color scales, popups, bounding box |
| `js/paraglidable_mobile.js` | Mobile-specific map logic |
| Inline JS in `index.html` | Desktop map: Leaflet layers, date picker, settings |

Uses **Leaflet** for the map, **jQuery** for DOM, **Moment.js** for dates. Flyability is color-coded red → orange → green (0% → 50% → 100%).

### PHP backend (`www/apps/`)

| Endpoint | Role |
|----------|------|
| `api/get.php` | Tile pixel lookup, lat/lon lookup, spot lookup, authenticated API |
| `api/getAnalysisData.php` | Training-data analysis mode |
| `api/generateApiKey.php` | API key management |
| `search.php` | Take-off site search |
| `sendMessage.php` | Contact form |

### Generated data (`www/data/`)

Not tracked in git. Populated by scripts and `forecast.py`:

```
www/data/
├── tiles/
│   └── {YYYY-MM-DD}/
│       ├── {zoom}/{tx}/{ty}.png
│       ├── 256/{zoom}/{tx}/{ty}.data
│       ├── spots.json
│       └── progress.txt
└── elevation/
    └── {zoom}/{tx}/{ty}.elev
```

## Geographic scope

- **Training area:** Alps region (1°×1° GFS cells); no time-zone handling yet
- **Forecast/display area:** Europe, Africa, Mediterranean, Red Sea (see `g_latLngBoundingBox` in `paraglidable_lib.js`)
- **Tile zoom levels:** 5–9 (production), 5–8 (Docker)

## Production operations

| Task | Location |
|------|----------|
| Forecast cron | `neural_network/forecast.py` |
| Tile/data cleanup | `scripts/cron_tasks/clean.py` |
| Server deploy | `scripts/update_www_server.sh` |
| NN docs regen | `scripts/update_nn_README.py` (from Jupyter notebook) |

## Technology stack

| Layer | Technologies |
|-------|-------------|
| ML | Python 3, TensorFlow 2, NumPy, pygrib |
| Tiler | C++, Qt 5, QImage/QPainter |
| Web | HTML/CSS/SASS, JavaScript, Leaflet, PHP, Apache |
| Data | NOAA GFS GRIB, Google Drive (training data), XC flight DB |
| Dev environment | Docker (TensorFlow base image + Apache + Qt + eccodes) |
