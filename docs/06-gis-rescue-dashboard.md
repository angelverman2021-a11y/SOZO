# 06 — GIS Rescue Command Dashboard & Safe Routing

## 1. Dashboard Capabilities
The **Rescue Command Dashboard** (`dashboard/`) is built on **Leaflet.js** and **OpenStreetMap**, providing a single operational view for emergency coordinators:

1. **Emergency Request Map**: Color-coded, clustered SOS markers (`CRITICAL` red, `HIGH` orange, `MEDIUM` yellow, `LOW` green).
2. **Priority-Based SOS List**: Live-sorted queue powered by the SOS Priority Engine, synchronized with map selection.
3. **Flood & Blocked Road Overlays**: GeoJSON polygon layers for active flood extents and polyline layers for impassable/washed-out roads.
4. **Medical Resource Locations**: Relief camp markers displaying bed occupancy and critical stock badges.
5. **Rescue Team Allocation**: Live/last-known team positions, status (`AVAILABLE`, `DISPATCHED`, `EN_ROUTE`), and one-click dispatch assignment.
6. **Safe Route Visualization**: Computed detour polylines avoiding flooded polygons and blocked road segments, with **ETA** and distance.
7. **Forecasted Medicine Shortages**: Side panel surfacing 24h Random Forest shortage alerts and inter-camp transfer recommendations.
8. **Last-Updated Timestamps**: Explicit freshness indicators (`Last synced: HH:MM:SS UTC` + stale-data warning if gateway sync > 5 minutes old).

---

## 2. Flood-Aware & Obstruction-Aware Safe Routing

```mermaid
flowchart LR
    REQ["Origin (Team/Camp) + Destination (SOS)"] --> EXCL["Fetch Active Flood Polygons & Blocked Roads (PostGIS)"]
    EXCL --> ROUTE["Graph Router (pgRouting / OSRM with Avoid Polygons)"]
    ROUTE --> CHECK{"Safe Path Found?"}
    CHECK -->|Yes| GEO["Return Route GeoJSON + Distance + ETA"]
    CHECK -->|No Road Access| BOAT["Flag Boat / Air-Drop Required + Nearest Staging Point"]
```

- Road segments intersecting active `flood_zones` (depth > vehicle clearance) or `blocked_roads` are assigned infinite traversal cost in the routing graph.
- If no drivable path exists, the engine automatically identifies the nearest passable **water-rescue staging point** for boat dispatch.

---

## 3. Cached Maps & Offline Command Limitations

| Feature | Online Mode | Degraded / Offline Command Post |
| :--- | :--- | :--- |
| **Base Map Tiles** | Live OpenStreetMap tiles (`OSM_TILE_URL`) | Pre-cached regional `.mbtiles` / local tile server (`OFFLINE_TILE_SERVER_URL`) + Service Worker cache |
| **SOS & Camp Data** | Live FastAPI WebSocket / polling | Local IndexedDB snapshot of last synced state with explicit `OFFLINE CACHE` banner |
| **Limitations** | Requires internet for live OSM tiles | Pre-caching must be performed *before* disaster deployment; large zoom levels (z16–z18) require significant local disk storage (~500 MB–2 GB per district). |
