<img src="www/imgs/logo/logo.svg" width="80" align="right" />

# Paraglidable

Paraglidable is an A.I.-based flying conditions forecasting program for paragliding.

Live site: [paraglidable.com](https://paraglidable.com)

The system learns from historical XC flight reports and NOAA GFS weather data, then predicts flyability across Europe and surrounding regions for the next 10 days. Results are shown on an interactive map with per-takeoff spot detail.

## What is in this repository

| Directory | Purpose |
|-----------|---------|
| [`neural_network/`](neural_network/) | Model training, GFS download, prediction, and forecast orchestration |
| [`tiler/`](tiler/) | C++/Qt program that renders forecast values into map tiles |
| [`www/`](www/) | Web frontend (Leaflet map) and PHP API |
| [`scripts/`](scripts/) | Data download, tiler build, and server helpers |
| [`docker/`](docker/) | Docker image for the supported development workflow |
| [`docs/`](docs/) | Project documentation |

## Documentation

- **[Documentation index](docs/README.md)** — start here
- **[Architecture](docs/ARCHITECTURE.md)** — system design and data flow
- **[Getting started](docs/GETTING_STARTED.md)** — installation and usage
- **[API reference](docs/API.md)** — HTTP API for programmatic access
- **[Neural network](neural_network/README.md)** — model design, dataset, and training (detailed)

## Requirements

The easiest way to work with Paraglidable is [Docker](https://www.docker.com). See the [Dockerfile](docker/Dockerfile) for the full dependency list.

Main dependencies:

- [Python 3](https://www.python.org/) + [TensorFlow 2](https://www.tensorflow.org/)
- [Qt 5](https://www.qt.io/) (tiler)
- [Apache HTTP Server](https://httpd.apache.org/) + [PHP](https://www.php.net/)

## Quick start

```bash
git clone https://github.com/AntoineMeler/Paraglidable.git

docker build -t paraglidable Paraglidable/docker/
docker run -it -p 8001:80 -p 8888:8888 \
  -v $(pwd)/Paraglidable:/workspaces/Paraglidable paraglidable

cd /workspaces/Paraglidable/scripts/
python download_data.py             # Training data (~200 MB)
python download_elevation_tiles.py  # Elevation tiles (~260 MB)
python download_background_tiles.py # Background tiles, optional (~180 MB)
sh build_tiler.sh                   # Build the C++ tiler
```

Then run a forecast and start the web server:

```bash
cd /workspaces/Paraglidable/neural_network/
python forecast.py

cd /workspaces/Paraglidable/scripts/
sh start_server.sh
# → http://localhost:8001
```

See [Getting started](docs/GETTING_STARTED.md) for full details.

## Common tasks

| Task | Command |
|------|---------|
| Train a new model | `cd neural_network && python train.py` |
| Run a 10-day forecast | `cd neural_network && python forecast.py` |
| Start local web server | `cd scripts && sh start_server.sh` |
| Start Jupyter (NN docs) | `cd scripts && sh start_jupyter.sh` |

## Contributing

Contributions are welcome via [pull request from a fork](https://help.github.com/en/github/collaborating-with-issues-and-pull-requests/creating-a-pull-request-from-a-fork).

## License

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
