# SOZO GIS Rescue Command Dashboard (`dashboard/`)

<div align="center">
  <img src="assets/sozo-logo.png" alt="SOZO Dashboard Branding" width="120" />
</div>

Web-based emergency command interface built with **Leaflet.js** and **OpenStreetMap**.

## Status
- **Prototype Shell**: `index.html` provides the complete command layout, official SOZO header branding, Leaflet map container, layer toggles, priority SOS queue panel, and AI shortage alert panel using sample blueprint data.
- **Planned**: Live FastAPI `/api/v1/gis/overlay`, `/api/v1/routing/safe-path`, and `/api/v1/forecast/demand` integration plus offline `.mbtiles` tile caching.

## Preview
Open `dashboard/index.html` in a browser (internet required for live OSM tiles; see [docs/06-gis-rescue-dashboard.md](../docs/06-gis-rescue-dashboard.md) for offline tile server setup).
