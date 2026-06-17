# Paraglidable forecast deploy

Standalone Docker deployment for `forecast_om.py` on Stenar. Output is written to a **Paraglidable-owned volume**, then **rsynced** to the open-meteo `data_spatial` tree for nginx serving.

Pattern mirrors [radar_tif/deploy-processor](https://github.com/primozs/radar_processor) (own image + volume); forecast is **one-shot** (cron), not a long-running processor.

## Architecture

```
Host cron
  → deploy/run-forecast.sh
      → docker run paraglidable-forecast (GRIB download + TF inference)
      → /drives/drive2/paraglidable/data_spatial/paraglidable_flyability/
  → deploy/rsync-spatial.sh
      → /drives/drive2/meteo/data/data_spatial/paraglidable_flyability/
  → nginx serves data_spatial (open-meteo stack)
```

## One-time host setup

```bash
sudo mkdir -p /drives/drive2/paraglidable/{data_spatial,cache/grib,cache/run_markers,models}
# Copy trained weights (not in git):
#   models/CLASSIFICATION_1.0.0/weights/...
sudo chown -R "$USER":"$USER" /drives/drive2/paraglidable
```

Ensure rsync destination exists and is writable:

```bash
sudo mkdir -p /drives/drive2/meteo/data/data_spatial/paraglidable_flyability
```

## Build and publish

From repo root:

```bash
./deploy/build.sh 0.0.1
./deploy/publish.sh 0.0.1
```

Image: `registry.susa.cloud/paraglidable-forecast:v0.0.1` (+ `:latest`)

## Cron (recommended)

GFS 0.25° data is typically available ~4 hours after 00/06/12/18 UTC init. Example (Europe/Ljubljana):

```cron
# /etc/cron.d/paraglidable-forecast
45 5,11,17,23 * * * root /opt/paraglidable/deploy/run-forecast.sh >> /var/log/paraglidable-forecast.log 2>&1
```

Dry-run (no inference, no rsync):

```bash
./deploy/run-forecast.sh --dry-run
```

Environment overrides for `run-forecast.sh`:

| Variable | Default |
|----------|---------|
| `PARAGLIDABLE_IMAGE` | `registry.susa.cloud/paraglidable-forecast:latest` |
| `PARAGLIDABLE_WORKSPACE` | `/drives/drive2/paraglidable` |
| `PARAGLIDABLE_MODELS` | `$WORKSPACE/models` |
| `PARAGLIDABLE_BBOX` | `full` |
| `PARAGLIDABLE_MAX_DAYS` | `10` |
| `PARAGLIDABLE_OUTPUT_MODE` | `minimal` |

Rsync overrides for `rsync-spatial.sh`:

| Variable | Default |
|----------|---------|
| `PARAGLIDABLE_SRC` | `/drives/drive2/paraglidable/data_spatial/paraglidable_flyability/` |
| `METEO_DST` | `/drives/drive2/meteo/data/data_spatial/paraglidable_flyability/` |

## Swarm stack (optional)

For reference or manual `docker service update --force` triggers:

```bash
docker stack deploy -c deploy/stack.yml paraglidable-forecast
docker service update --force paraglidable-forecast_paraglidable-forecast
```

Primary production path is `run-forecast.sh` via cron.

## Health checks

Local catalog (after forecast):

```bash
cat /drives/drive2/paraglidable/data_spatial/paraglidable_flyability/latest.json | jq .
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
| `Model weights missing` | `CLASSIFICATION_1.0.0` not under `paraglidable/models/` |
| GRIB download error | NOAA nomads unavailable or bbox filter failure |
| `Already processed` | Freshness guard — same GFS run already ingested |
| Rsync permission denied | Destination dir ownership / SELinux |
| Empty `latest.json` on nginx | Rsync not run or wrong `METEO_DST` |

## Manual container test

```bash
docker run --rm \
  -e DATA_SPATIAL_DIRECTORY=/workspace/data_spatial/ \
  -e PARAGLIDABLE_GRIB_CACHE=/workspace/cache/grib \
  -v /drives/drive2/paraglidable:/workspace \
  -v /drives/drive2/paraglidable/models:/app/neural_network/bin/models:ro \
  registry.susa.cloud/paraglidable-forecast:latest \
  python forecast_om.py --dry-run --bbox alps --max-days 1
```

## GPU (optional)

Default image uses `tensorflow/tensorflow:2.15.0` (CPU). For GPU nodes, change the base in `deploy/Dockerfile` to `tensorflow/tensorflow:2.15.0-gpu` and add `--gpus all` to `docker run` in `run-forecast.sh`.
