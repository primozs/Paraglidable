# Paraglidable Documentation

Paraglidable is an AI-based paragliding flyability forecast. It learns from historical flight reports and NOAA GFS weather data, then predicts where and when conditions are likely to be flyable for the next 10 days.

Live site: [paraglidable.com](https://paraglidable.com)

## Documentation index

| Document | Description |
|----------|-------------|
| [Architecture](ARCHITECTURE.md) | System overview, components, and data flow |
| [Getting started](GETTING_STARTED.md) | Installation, setup, training, and forecasting |
| [Open-Meteo integration](OPENMETEO_INTEGRATION.md) | Stenar pipeline: GRIB in, paraglidable_flyability OM out |
| [Deploy](../deploy/deploy.md) | Production Docker image, cron, rsync to open-meteo |
| [Map visualization](MAP_VISUALIZATION.md) | Flyability color scale and crossability cross-hatch for clients |
| [API reference](API.md) | Public HTTP API for programmatic access |
| [Neural network](../neural_network/README.md) | Model design, dataset, and training details (auto-generated from Jupyter notebook) |
| [Scripts](../scripts/README.md) | One-time setup scripts and server helpers |

## Repository layout

```
Paraglidable/
├── deploy/              # Production forecast image, cron, rsync (Stenar)
├── docker/              # Dev Docker image (legacy paraglidable.com stack)
├── docs/                # Project documentation (this folder)
├── neural_network/      # ML training, prediction, and forecast pipeline
│   ├── bin/             # Models, training data (downloaded separately)
│   ├── inc/             # Core Python modules
│   ├── docs/            # Jupyter notebook + figures for NN documentation
│   ├── train.py         # Train a new model
│   └── forecast.py      # Download GFS, predict, generate map tiles
├── scripts/             # Setup, data download, and server scripts
├── tiler/               # C++/Qt program that renders forecast map tiles
│   ├── Tiler/           # Tiler source code
│   ├── data/            # GeoJSON borders, skipped-tile list
│   └── background_tiles/ # Optional map background tiles
└── www/                 # Web frontend (HTML, CSS, JS, PHP API)
    ├── apps/api/        # PHP endpoints for tiles and API access
    ├── css/             # Stylesheets (compiled from SASS)
    ├── js/              # Leaflet map client
    └── data/            # Generated tiles and elevation data (not in git)
```

## Quick start

```bash
git clone https://github.com/AntoineMeler/Paraglidable.git
docker build -t paraglidable Paraglidable/docker/
docker run -it -p 8001:80 -p 8888:8888 \
  -v $(pwd)/Paraglidable:/workspaces/Paraglidable paraglidable

cd /workspaces/Paraglidable/scripts/
python download_data.py
python download_elevation_tiles.py
sh build_tiler.sh
cd ../neural_network/
python forecast.py
cd ../scripts/
sh start_server.sh
```

Then open [http://localhost:8001](http://localhost:8001).

## License

GPL v3 — see [LICENSE](../LICENSE).
