# API Reference

Paraglidable exposes a read-only HTTP API via `www/apps/api/get.php`. All endpoints return empty responses on invalid input.

Base URL (production): `https://paraglidable.com/apps/api/get.php`

## Authentication

API key access requires a valid hex key registered in the database (`ApiKeys` table via `bdd.php`). Request a key through the website or `generateApiKey.php`.

Unauthenticated tile and coordinate lookups do not require a key.

## Endpoints

### 1. Authenticated forecast API

Returns multi-day flyability forecasts for named take-off sites in a configured region.

```
GET /apps/api/get.php?key={API_KEY}
```

**Response:** XML

```xml
<?xml version="1.0" encoding="UTF-8" ?>
<paraglidable>
  <day date="2026-06-10">
    <location name="Example Takeoff" lat="45.123" lon="6.456">
      <forecast>
        <fly>0.72</fly>
        <XC>0.45</XC>
        <takeoff>0.68</takeoff>
      </forecast>
    </location>
  </day>
  <!-- up to 10 days -->
</paraglidable>
```

| Field | Meaning |
|-------|---------|
| `fly` | Cell-level flyability (0.0–1.0) |
| `XC` | Cross-country potential estimate |
| `takeoff` | Spot-level flyability (when available) |

Invalid keys return `unknown key`.

### 2. Tile pixel lookup

Read the flyability value at a specific pixel within a map tile.

```
GET /apps/api/get.php?date={YYYY-MM-DD}&zoom={z}&tx={tx}&ty={ty}&x={x}&y={y}
```

| Parameter | Type | Description |
|-----------|------|-------------|
| `date` | string | Forecast date (`YYYY-MM-DD`) |
| `zoom` | int | Tile zoom level (5–9) |
| `tx`, `ty` | int | Tile coordinates |
| `x`, `y` | int | Pixel within tile (0–255) |

**Response:** JSON array of normalized values (0.0–1.0), one per data channel stored in the tile.

**Data file:** `www/data/tiles/{date}/256/{zoom}/{tx}/{ty}.data`

Each byte in the file represents one channel at one pixel. Values are `round(byte / 255.0, 4)`.

### 3. Lat/lon lookup

Convert geographic coordinates to tile space and return flyability.

```
GET /apps/api/get.php?date={YYYY-MM-DD}&lat={lat}&lon={lon}
```

Coordinates are converted using Web Mercator tile math (`math.php`, zoom level 7 by default).

**Response:** Same JSON array format as tile pixel lookup.

### 4. Spot lookup

Get flyability for a specific take-off site by ID.

```
GET /apps/api/get.php?date={YYYY-MM-DD}&spot={spot_id}
```

**Response:** JSON

```json
{"flyability": 0.72}
```

**Data file:** `www/data/tiles/{date}/spots.json` (GeoJSON FeatureCollection)

### 5. Elevation lookup

```
GET /apps/api/get.php?zoom={z}&tx={tx}&ty={ty}&x={x}&y={y}&elev=1
```

**Response:** Integer elevation in meters.

**Data file:** `www/data/elevation/{zoom}/{tx}/{ty}.elev` (16-bit big-endian per pixel)

## Tile coordinate system

Tile math follows the [Google Maps / OSM slippy-map convention](http://www.maptiler.org/google-maps-coordinates-tile-bounds-projection/):

- Web Mercator projection (EPSG:900913)
- 256×256 pixel tiles
- Zoom levels 0 (world) to 18+

Helper functions in `math.php`:

- `LatLonToMeters(lat, lon)`
- `LatLonToTileCoords(lat, lon, zoom)`
- `Resolution(zoom)`

## CORS

All API responses include:

```
Access-Control-Allow-Origin: *
```

## Error behavior

| Condition | Response |
|-----------|----------|
| Missing/invalid parameters | Empty body |
| Tile or spot file not found | `false` internally; empty or no data |
| Invalid API key format (non-hex) | `unknown key` |
| Unregistered API key | `unknown key` |

## Related endpoints

| Endpoint | Purpose |
|----------|---------|
| `apps/api/getAnalysisData.php` | Historical training-data analysis (website analysis mode) |
| `apps/search.php` | Search take-off sites by name |
| `apps/api/generateApiKey.php` | Create API keys (admin) |

## Example requests

```bash
# Spot flyability
curl "https://paraglidable.com/apps/api/get.php?date=2026-06-10&spot=1234"

# Coordinate lookup
curl "https://paraglidable.com/apps/api/get.php?date=2026-06-10&lat=45.9&lon=6.8"

# Authenticated multi-day forecast
curl "https://paraglidable.com/apps/api/get.php?key=YOUR_HEX_KEY"
```
