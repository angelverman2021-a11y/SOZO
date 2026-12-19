# 07 — Testing, Simulation, and Integration Strategy

## 1. Testing Pyramid

| Layer | Scope | Tools | Target Directory |
| :--- | :--- | :--- | :--- |
| **Unit Tests** | Priority scoring math, SQLite queue ops, packet serialization, AI feature transforms | `pytest`, `flutter test` | `tests/unit/` |
| **Contract Tests** | FastAPI Pydantic schemas, OpenAPI compatibility, JSON Schema validation for mesh packets | `pytest` + `httpx` + `jsonschema` | `tests/contracts/` |
| **Mesh Simulation** | Multi-hop store-and-forward, cycle deduplication, TTL=0 drop, expiry purge, backoff | Python discrete-event / graph simulator | `integration/` & `tests/mesh/` |
| **AI Evaluation** | Time-based split MAE/RMSE vs moving-average baseline, shortage threshold checks | `pytest` + `scikit-learn` | `tests/ai/` |
| **GIS & Spatial** | PostGIS `ST_DWithin` camp matching, flood-polygon route avoidance | `pytest` + Testcontainers (PostGIS) | `tests/gis/` |
| **End-to-End (E2E)** | Full disaster loop: Offline SOS → Mesh → Gateway → Backend → Dashboard → Return ACK | Playwright + FastAPI + Simulator | `tests/e2e/` |

---

## 2. End-to-End Disaster Simulation Scenario (Phase 6 Gate)
1. **Blackout Initialization**: 50 simulated citizen nodes, 15 volunteer relays, 3 relief camps, 5 rescue teams, and 2 active flood polygons.
2. **SOS Burst**: Citizens generate 200 SOS requests with varied trauma severity, headcount, and medical needs.
3. **Mesh Propagation**: Relays exchange packets over simulated BLE/Wi-Fi Direct contacts; verify > 95% delivery to gateways within simulated window and **0 duplicate records** in PostgreSQL.
4. **Triage & AI**: Priority Engine ranks `CRITICAL` requests at the top; Random Forest forecasts ORS/insulin shortages.
5. **Dispatch & Return**: Dashboard dispatches a team along a flood-avoiding route; delivery confirmation propagates back to citizen status cache.
