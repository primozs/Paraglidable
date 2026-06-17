#!/bin/sh
set -e

echo "PUBLISH TO REGISTRY"
VERSION_ARG=$1
VERSION=${VERSION_ARG:="0.0.1"}

REGISTRY="registry.susa.cloud"
IMAGE="paraglidable-forecast"

VERSION_TAG="${REGISTRY}/${IMAGE}:v${VERSION}"
LATEST_TAG="${REGISTRY}/${IMAGE}:latest"

echo "$VERSION_TAG"

docker push "$VERSION_TAG"
docker push "$LATEST_TAG"
