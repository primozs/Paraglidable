# Issue 07: Deploy and production ops

Status: done

## Parent

[PRD](../PRD.md)

## Completed

- [x] Production `deploy/Dockerfile` (`registry.susa.cloud/paraglidable-forecast`)
- [x] `deploy/build.sh`, `deploy/publish.sh`
- [x] `deploy/run-forecast.sh` — cron entry (docker run + rsync)
- [x] `deploy/rsync-spatial.sh` — handoff to open-meteo `data_spatial` volume
- [x] `deploy/stack.yml` — standalone Swarm stack (optional)
- [x] `deploy/deploy.md` — ops guide

## Architecture

Independent Paraglidable volume at `/drives/drive2/paraglidable/`; rsync to `/drives/drive2/meteo/data/data_spatial/paraglidable_flyability/` for nginx. Not embedded in `meteo-stenar-si` stack.

## Acceptance criteria

- [x] Build/publish scripts for forecast image
- [x] Cron wrapper documented (`run-forecast.sh`)
- [x] Rsync handoff to open-meteo volume
- [x] Health check curl documented on destination
- [ ] Verified on production host with model weights + full E2E run

## Blocked by

Nothing for deploy scaffolding; E2E verification needs production host access.
