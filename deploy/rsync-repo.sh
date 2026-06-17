#!/bin/bash
# rsync-repo.sh — push repo to remote server for on-host docker build.
#
# Usage:
#   PARAGLIDABLE_REMOTE=user@stenar ./deploy/rsync-repo.sh
#   PARAGLIDABLE_REMOTE=user@stenar ./deploy/rsync-repo.sh --dry-run
#
# Environment:
#   PARAGLIDABLE_REMOTE       SSH target (required)
#   PARAGLIDABLE_REMOTE_REPO  Remote repo path (default: /drives/drive2/paraglidable/Paraglidable)
#   PARAGLIDABLE_RSYNC_DELETE Set to 0 to disable --delete (default: 1)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

REMOTE="${PARAGLIDABLE_REMOTE:-}"
REMOTE_REPO="${PARAGLIDABLE_REMOTE_REPO:-/drives/drive2/paraglidable/Paraglidable}"
RSYNC_DELETE="${PARAGLIDABLE_RSYNC_DELETE:-1}"

DRY_RUN=0
if [ "${1:-}" = "--dry-run" ]; then
	DRY_RUN=1
fi

usage() {
	cat <<EOF
Usage: PARAGLIDABLE_REMOTE=user@host $0 [--dry-run]

Push the Paraglidable repo to the remote server for on-host docker build.

Required:
  PARAGLIDABLE_REMOTE       SSH target (e.g. user@stenar)

Optional:
  PARAGLIDABLE_REMOTE_REPO  Default: /drives/drive2/paraglidable/Paraglidable
  PARAGLIDABLE_RSYNC_DELETE Set to 0 to keep extra files on remote (default: 1)

After sync, on the server:
  mkdir -p /drives/drive2/paraglidable/data/{models,data_spatial,cache/grib,cache/run_markers}
  test -d /drives/drive2/paraglidable/data/models/CLASSIFICATION_1.0.0 || \\
    cp -a /drives/drive2/paraglidable/Paraglidable/neural_network/bin/models /drives/drive2/paraglidable/data/models
  cd /drives/drive2/paraglidable/Paraglidable && ./deploy/build.sh 0.0.1
EOF
}

if [ -z "$REMOTE" ]; then
	usage >&2
	exit 1
fi

RSYNC_FLAGS=(-avz)
if [ "$RSYNC_DELETE" = "1" ]; then
	RSYNC_FLAGS+=(--delete)
fi
if [ "$DRY_RUN" -eq 1 ]; then
	RSYNC_FLAGS+=(--dry-run --itemize-changes)
fi

EXCLUDES=(
	--exclude '.git/'
	--exclude '__pycache__/'
	--exclude '*.pyc'
	--exclude '.pytest_cache/'
	--exclude '.venv/'
	--exclude 'venv/'
	--exclude 'neural_network/bin/data/'
	--exclude 'www/data/'
	--exclude 'tiler/_cache/'
	--exclude '.scratch/'
	--exclude '.cursor/'
	--exclude '.vscode/'
	--exclude '*.o'
	--exclude '*.elev'
)

rsync "${RSYNC_FLAGS[@]}" "${EXCLUDES[@]}" \
	"$REPO_ROOT/" "${REMOTE}:${REMOTE_REPO}/"

echo "Rsync complete: $REPO_ROOT/ -> ${REMOTE}:${REMOTE_REPO}/"

if [ "$DRY_RUN" -eq 0 ]; then
	echo ""
	echo "Next on server:"
	echo "  ssh $REMOTE"
	echo "  mkdir -p /drives/drive2/paraglidable/data/{models,data_spatial,cache/grib,cache/run_markers}"
	echo "  test -d /drives/drive2/paraglidable/data/models/CLASSIFICATION_1.0.0 || \\"
	echo "    cp -a /drives/drive2/paraglidable/Paraglidable/neural_network/bin/models /drives/drive2/paraglidable/data/models"
	echo "  cd /drives/drive2/paraglidable/Paraglidable && ./deploy/build.sh 0.0.1"
fi
