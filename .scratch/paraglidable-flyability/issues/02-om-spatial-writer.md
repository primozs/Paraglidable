# Issue 02: OM spatial catalog writer (Python)

Status: done

## Completed (Paraglidable repo)

- [x] `inc/om_spatial_writer.py` using `omfiles.OmFileWriter`
- [x] Round-trip test (write → read)
- [x] `scale_factor=20` for 0–1 flyability/crossability channels

## Parent

[PRD](../PRD.md) — maps to open-meteo issue 02

## What to build

Python module using `omfiles.OmFileWriter` to write multi-variable spatial `.om` timesteps and update `latest.json` for the `paraglidable_flyability` domain layout expected by Open-Meteo.

Start with two variables (flyability, crossability); extend to full 28-channel bundle in issue 04.

## Acceptance criteria

- [ ] Writes hierarchical spatial `.om` with named float32 children per variable
- [ ] Writes domain-level `latest.json` with grid_nx, grid_ny, valid_times, variables
- [ ] Round-trip test: write in Python, read back with omfiles, assert shapes and values
- [ ] Documented output directory layout under DATA_SPATIAL_DIRECTORY

## Blocked by

None — can start immediately (parallel with issue 01)
