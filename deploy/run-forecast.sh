#!/bin/bash
# run-forecast.sh — cron entry: docker run forecast_om.py, then rsync to open-meteo volume.
#
# Usage:
#   ./deploy/run-forecast.sh
#   ./deploy/run-forecast.sh --dry-run
#   PARAGLIDABLE_IMAGE=registry.susa.cloud/paraglidable-forecast:v0.0.1 ./deploy/run-forecast.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

IMAGE="${PARAGLIDABLE_IMAGE:-registry.susa.cloud/paraglidable-forecast:latest}"
WORKSPACE="${PARAGLIDABLE_WORKSPACE:-/drives/drive2/paraglidable/data}"
MODELS="${PARAGLIDABLE_MODELS:-/drives/drive2/paraglidable/data/models}"
BBOX="${PARAGLIDABLE_BBOX:-full}"
MAX_DAYS="${PARAGLIDABLE_MAX_DAYS:-10}"
OUTPUT_MODE="${PARAGLIDABLE_OUTPUT_MODE:-minimal}"

FORECAST_ARGS=(
	"python" "forecast_om.py"
	"--bbox" "$BBOX"
	"--max-days" "$MAX_DAYS"
	"--output-mode" "$OUTPUT_MODE"
)

if [ "${1:-}" = "--dry-run" ]; then
	FORECAST_ARGS+=("--dry-run")
fi

if [ "${1:-}" != "--dry-run" ] && [ ! -d "$MODELS/CLASSIFICATION_1.0.0" ]; then
	echo "Model weights missing: $MODELS/CLASSIFICATION_1.0.0" >&2
	exit 1
fi

mkdir -p \
	"${WORKSPACE}/data_spatial" \
	"${WORKSPACE}/cache/grib" \
	"${WORKSPACE}/cache/run_markers"

MODEL_VOLUME=()
if [ -d "$MODELS/CLASSIFICATION_1.0.0" ]; then
	MODEL_VOLUME=(-v "${MODELS}:/app/neural_network/bin/models:ro")
fi

docker run --rm \
	-e TZ=Europe/Ljubljana \
	-e DATA_SPATIAL_DIRECTORY=/workspace/data_spatial/ \
	-e PARAGLIDABLE_GRIB_CACHE=/workspace/cache/grib \
	-e PARAGLIDABLE_LAST_RUN_DIR=/workspace/cache/run_markers \
	-e PARAGLIDABLE_BBOX="$BBOX" \
	-e PARAGLIDABLE_OUTPUT_MODE="$OUTPUT_MODE" \
	-v "${WORKSPACE}:/workspace" \
	"${MODEL_VOLUME[@]}" \
	"$IMAGE" \
	"${FORECAST_ARGS[@]}"

if [ "${1:-}" != "--dry-run" ]; then
	"$SCRIPT_DIR/rsync-spatial.sh"
fi
