# Paraglidable forecast deploy

Standalone Docker deployment for `forecast_om.py` on Stenar. Output is written to a **Paraglidable-owned volume**, then **rsynced** to the open-meteo `data_spatial` tree for nginx serving.

Pattern mirrors [radar_tif/deploy-processor](https://github.com/primozs/radar_processor) (own image + volume); forecast is **one-shot** (cron), not a long-running processor.

## Host layout

```
/drives/drive2/paraglidable/
├── Paraglidable/              # synced repo (docker build context)
└── data/                      # docker workspace volume
    ├── models/                # CLASSIFICATION_1.0.0 weights (mounted :ro)
    ├── data_spatial/
    │   └── paraglidable_flyability/
    └── cache/
        ├── grib/
        └── run_markers/
```

## Architecture

```
Host cron
  → Paraglidable/deploy/run-forecast.sh
      → docker run paraglidable-forecast (GRIB download + TF inference)
      → /drives/drive2/paraglidable/data/data_spatial/paraglidable_flyability/
  → Paraglidable/deploy/rsync-spatial.sh
      → /drives/drive2/meteo/data/data_spatial/paraglidable_flyability/
  → nginx serves data_spatial (open-meteo stack)
```

## Remote deploy (rsync + build on server)

The Docker image is ~2 GB; build on the server instead of pushing from a laptop.

**1. Sync repo from your machine:**

```bash
PARAGLIDABLE_REMOTE=user@stenar ./deploy/rsync-repo.sh
# preview: PARAGLIDABLE_REMOTE=user@stenar ./deploy/rsync-repo.sh --dry-run
```

| Variable | Default |
|----------|---------|
| `PARAGLIDABLE_REMOTE` | *(required)* |
| `PARAGLIDABLE_REMOTE_REPO` | `/drives/drive2/paraglidable/Paraglidable` |
| `PARAGLIDABLE_RSYNC_DELETE` | `1` (set `0` to keep extra files on remote) |

**2. One-time setup on server:**

```bash
sudo mkdir -p /drives/drive2/paraglidable/data/{models,data_spatial,cache/grib,cache/run_markers}
sudo chown -R "$USER":"$USER" /drives/drive2/paraglidable

# Seed model weights from synced repo (weights are in git under neural_network/bin/models/)
test -d /drives/drive2/paraglidable/data/models/CLASSIFICATION_1.0.0 || \
  cp -a /drives/drive2/paraglidable/Paraglidable/neural_network/bin/models /drives/drive2/paraglidable/data/models
```

Ensure rsync destination for open-meteo exists:

```bash
sudo mkdir -p /drives/drive2/meteo/data/data_spatial/paraglidable_flyability
```

**3. Build image on server:**

```bash
cd /drives/drive2/paraglidable/Paraglidable
./deploy/build.sh 0.0.1
```

Image is tagged locally as `registry.susa.cloud/paraglidable-forecast:latest` — no registry push required.

Rebuild after any change to `neural_network/requirements-openmeteo.txt` or `deploy/Dockerfile` (rsync first, then `./deploy/build.sh` again).

**4. Schedule on server** — see [Cron / crontab](#cron--crontab-recommended) below.

## Build and publish (optional registry)

From repo root on a machine with Docker:

```bash
./deploy/build.sh 0.0.1
./deploy/publish.sh 0.0.1   # only if pushing to registry
```

Image: `registry.susa.cloud/paraglidable-forecast:v0.0.1` (+ `:latest`)

Rebuild the image after dependency or Dockerfile changes (`neural_network/requirements-openmeteo.txt`).

## Cron / crontab (recommended)

GFS 0.25° data is typically available ~4 hours after 00/06/12/18 UTC init. Example times below are **Europe/Ljubljana** (05:45, 11:45, 17:45, 23:45).

`run-forecast.sh` runs **both** steps in one shot:

1. `docker run` — GRIB download + TensorFlow inference
2. `rsync-spatial.sh` — copy catalog to open-meteo `data_spatial`

No separate rsync cron entry is required unless you want a re-sync without re-running the forecast.

### User crontab (`crontab -e`)

The cron user must be able to run Docker (member of `docker` group, or use root's crontab).

```bash
crontab -e
```

```cron
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin

# Paraglidable: docker forecast + rsync to open-meteo
45 5,11,17,23 * * * /drives/drive2/paraglidable/Paraglidable/deploy/run-forecast.sh >> /var/log/paraglidable-forecast.log 2>&1
```

With explicit image tag:

```cron
45 5,11,17,23 * * * PARAGLIDABLE_IMAGE=registry.susa.cloud/paraglidable-forecast:v0.0.1 /drives/drive2/paraglidable/Paraglidable/deploy/run-forecast.sh >> /var/log/paraglidable-forecast.log 2>&1
```

### System cron (`/etc/cron.d/`)

Alternative for servers managed as root — same script, explicit user in the file:

```cron
# /etc/cron.d/paraglidable-forecast
SHELL=/bin/bash
PATH=/usr/local/sbin:/usr/local/bin:/sbin:/bin:/usr/sbin:/usr/bin

45 5,11,17,23 * * * root /drives/drive2/paraglidable/Paraglidable/deploy/run-forecast.sh >> /var/log/paraglidable-forecast.log 2>&1
```

### Optional: rsync-only cron

Re-copy an existing catalog without re-running inference (e.g. after fixing permissions on the meteo volume):

```cron
10 * * * * /drives/drive2/paraglidable/Paraglidable/deploy/rsync-spatial.sh >> /var/log/paraglidable-rsync.log 2>&1
```

### Test before enabling cron

```bash
/drives/drive2/paraglidable/Paraglidable/deploy/run-forecast.sh --dry-run   # no inference, no rsync
/drives/drive2/paraglidable/Paraglidable/deploy/run-forecast.sh             # full run
tail -30 /var/log/paraglidable-forecast.log
```

Dry-run from the shell (no inference, no rsync):

```bash
./deploy/run-forecast.sh --dry-run
```

Environment overrides for `run-forecast.sh`:

| Variable | Default |
|----------|---------|
| `PARAGLIDABLE_IMAGE` | `registry.susa.cloud/paraglidable-forecast:latest` |
| `PARAGLIDABLE_WORKSPACE` | `/drives/drive2/paraglidable/data` |
| `PARAGLIDABLE_MODELS` | `/drives/drive2/paraglidable/data/models` |
| `PARAGLIDABLE_BBOX` | `full` |
| `PARAGLIDABLE_MAX_DAYS` | `10` |
| `PARAGLIDABLE_OUTPUT_MODE` | `minimal` |

Rsync overrides for `rsync-spatial.sh`:

| Variable | Default |
|----------|---------|
| `PARAGLIDABLE_SRC` | `/drives/drive2/paraglidable/data/data_spatial/paraglidable_flyability/` |
| `METEO_DST` | `/drives/drive2/meteo/data/data_spatial/paraglidable_flyability/` |

## Swarm stack (optional, not required)

`stack.yml` is reference only. For this workload **cron/crontab + `run-forecast.sh` is sufficient** — the forecast is a one-shot batch job, not a long-running service.

For manual Swarm triggers:

```bash
docker stack deploy -c deploy/stack.yml paraglidable-forecast
docker service update --force paraglidable-forecast_paraglidable-forecast
```

Primary production path is `run-forecast.sh` via cron or crontab.

## Health checks

Grid contract (map clients require WGS84 `grid_lon_min` in −180…180° and south-first OM rows):

```bash
./deploy/verify-spatial-catalog.sh
HOST=https://meteo.stenar.si ./deploy/verify-spatial-catalog.sh
```

After changing ingest grid metadata or row order, **rebuild the Docker image, re-run forecast, and rsync**:

```bash
./deploy/build.sh
./deploy/run-forecast.sh
./deploy/verify-spatial-catalog.sh
```

Local catalog (after forecast):

```bash
cat /drives/drive2/paraglidable/data/data_spatial/paraglidable_flyability/latest.json | jq .
```

After rsync (nginx):

```bash
curl -sI 'http://localhost:3009/data_spatial/paraglidable_flyability/latest.json'
curl -s 'http://localhost:3009/data_spatial/paraglidable_flyability/latest.json' | jq '{ref:.reference_time, days:(.valid_times|length)}'
```

## Cleanup on destination

On the open-meteo host, prune old runs (keeps last N):

```bash
/opt/openmeteo/deploy/clean-spatial-runs.sh paraglidable_flyability /drives/drive2/meteo/data/data_spatial 2
```

## Failure modes

| Symptom | Likely cause |
|---------|----------------|
| `Model weights missing` | `CLASSIFICATION_1.0.0` not under `data/models/` |
| GRIB download error | NOAA nomads unavailable or bbox filter failure |
| `Already processed` | Freshness guard — same GFS run already ingested |
| Rsync permission denied | Destination dir ownership / SELinux |
| Empty `latest.json` on nginx | Rsync not run or wrong `METEO_DST` |

## Manual container test

```bash
docker run --rm \
  -e DATA_SPATIAL_DIRECTORY=/workspace/data_spatial/ \
  -e PARAGLIDABLE_GRIB_CACHE=/workspace/cache/grib \
  -v /drives/drive2/paraglidable/data:/workspace \
  -v /drives/drive2/paraglidable/data/models:/app/neural_network/bin/models:ro \
  registry.susa.cloud/paraglidable-forecast:latest \
  python forecast_om.py --dry-run --bbox alps --max-days 1
```

## GPU (optional)

Default image uses `tensorflow/tensorflow:2.15.0` (CPU). For GPU nodes, change the base in `deploy/Dockerfile` to `tensorflow/tensorflow:2.15.0-gpu` and add `--gpus all` to `docker run` in `run-forecast.sh`.
