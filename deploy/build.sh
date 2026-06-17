#!/bin/sh
set -e

echo "BUILD PROD IMAGE"
VERSION_ARG=$1
VERSION=${VERSION_ARG:="0.0.1"}

REGISTRY="registry.susa.cloud"
IMAGE="paraglidable-forecast"

VERSION_TAG="${REGISTRY}/${IMAGE}:v${VERSION}"
LATEST_TAG="${REGISTRY}/${IMAGE}:latest"

echo "$VERSION_TAG"

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

docker build --network=host -f "$SCRIPT_DIR/Dockerfile" -t "$VERSION_TAG" -t "$LATEST_TAG" "$REPO_ROOT"

echo "Layer sizes:"
docker history --human "$VERSION_TAG" | head -25
