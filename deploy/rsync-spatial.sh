#!/bin/bash
# rsync-spatial.sh — copy paraglidable_flyability catalog to open-meteo data_spatial volume.
#
# Usage:
#   ./deploy/rsync-spatial.sh
#   ./deploy/rsync-spatial.sh --dry-run
#   PARAGLIDABLE_SRC=... METEO_DST=... ./deploy/rsync-spatial.sh

set -euo pipefail

DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
	DRY_RUN=1
fi

SRC="${PARAGLIDABLE_SRC:-/drives/drive2/paraglidable/data/data_spatial/paraglidable_flyability/}"
DST="${METEO_DST:-/drives/drive2/meteo/data/data_spatial/paraglidable_flyability/}"

if [ ! -d "$SRC" ]; then
	echo "Source missing: $SRC" >&2
	exit 1
fi

mkdir -p "$DST"

RSYNC_FLAGS="-a"
if [ "$DRY_RUN" -eq 1 ]; then
	RSYNC_FLAGS="$RSYNC_FLAGS --dry-run --itemize-changes"
fi

# Sync run directories first, then latest.json last for atomic catalog visibility.
if compgen -G "${SRC}*/" > /dev/null; then
	for run_dir in "$SRC"*/; do
		[ -d "$run_dir" ] || continue
		rsync $RSYNC_FLAGS "${run_dir%/}/" "${DST}$(basename "${run_dir%/}")/"
	done
fi

if [ -f "${SRC}latest.json" ]; then
	rsync $RSYNC_FLAGS "${SRC}latest.json" "${DST}latest.json"
fi

echo "Rsync complete: $SRC -> $DST"
