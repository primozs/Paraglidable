# Paraglidable

Glossary for the Paraglidable flyability product and Open-Meteo integration.

## Language

**flyability**:
ML probability (0–1) that paragliding conditions support flying on a given day in a grid cell or at a takeoff site, trained on XC flight reports and GFS weather. Includes population adjustment — absence of reported flights does not imply non-flyability.
_Avoid_: flyable day, good conditions score

**crossability**:
ML score (0–1) for cross-country flying potential on a given day. Rendered on maps as a white cross-hatch overlay on top of flyability color, not as a standalone color ramp.
_Avoid_: XC potential (use for soaring_alps physics product), fufu (internal/legacy name only)

**grid-primary with spot refinement**:
Delivery model where raster flyability lives on the GFS grid and API point queries interpolate the grid by default; known takeoff sites may return a separate spot-model value when queried by spot ID.
_Avoid_: spot layer, points API

**paraglidable_flyability**:
Open-Meteo domain slug for this product — ML flyability and crossability on the GFS 0.25° grid. Distinct from the physics-based **soaring product** (`soaring_alps`) in the Open-Meteo fork.
_Avoid_: paraglidable model, flyability domain

**spatial catalog** (Open-Meteo):
The `data_spatial/<domain>/` tree: one multi-variable `.om` per valid time, plus domain-level `latest.json`. Paraglidable writes `paraglidable_flyability` into this layout.
_Avoid_: tile store, map bucket
