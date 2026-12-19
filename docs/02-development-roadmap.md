# 02 — Phased Application Development Roadmap

This roadmap defines the exact sequential order in which SOZO should be engineered, tested, and integrated. Each phase builds on verified contracts from the preceding phase.

---

## Phase 1: Foundation, Architecture, Database, Flutter Init, API Contracts & Basic Dashboard

- **Development Objectives**: Establish the modular repository, PostgreSQL + PostGIS schema, SQLite local schema, FastAPI skeleton with versioned Pydantic API contracts, Flutter project initialization with official SOZO branding, and a static Leaflet/OSM dashboard shell.
- **Modules Involved**: `database/`, `backend/`, `mobile/`, `dashboard/`, `docs/`
- **Dependencies**: None (Greenfield foundation).
- **Technical Implementation Steps**:
  1. Provision PostgreSQL 15+ with PostGIS extension and apply `database/migrations/001_initial_schema.sql`.
  2. Initialize FastAPI app (`backend/app/main.py`) with `/health`, structured JSON logging, CORS, and OpenAPI schema generation from `contracts.py`.
  3. Initialize Flutter project in `mobile/`, configure `sozo-logo.png` splash screen, and integrate `sqflite` with `database/sqlite/local_schema.sql`.
  4. Stand up `dashboard/index.html` with Leaflet + OpenStreetMap base layer and SOZO header branding.
- **Expected Output**: Running FastAPI server serving OpenAPI docs, initialized PostGIS database with all 9 tables, bootable Flutter app with splash screen, and live Leaflet map shell.
- **Testing Requirements**:
  - Database migration up/down smoke test.
  - FastAPI `/health` and OpenAPI schema validation test.
  - `flutter analyze` and widget smoke test for splash screen.
- **Completion Criteria**: All 4 core components start cleanly via documented commands and pass Phase 1 smoke tests.

---

## Phase 2: Citizen SOS Functionality, Local Storage, Backend APIs & Request Management

- **Development Objectives**: Enable end-to-end online SOS creation, local SQLite persistence, backend CRUD/status management, and basic Family Reconnect status lookup.
- **Modules Involved**: `mobile/`, `database/`, `backend/`
- **Dependencies**: Phase 1 completed.
- **Technical Implementation Steps**:
  1. Build Flutter SOS submission form (category, headcount, medical needs, GPS capture, offline queue write).
  2. Implement local SQLite repository (`sos_queue` and `request_status_cache` tables) in `mobile/`.
  3. Implement FastAPI endpoints: `POST /api/v1/sos`, `GET /api/v1/sos`, `GET /api/v1/sos/{id}`, `PATCH /api/v1/sos/{id}/status`, and `GET /api/v1/family/status`.
  4. Record immutable transitions in `request_status_history`.
- **Expected Output**: Citizens can submit SOS requests on mobile; requests persist locally in SQLite and sync immediately when online to PostgreSQL.
- **Testing Requirements**:
  - Unit tests for SQLite SOS queue insertion/querying.
  - FastAPI integration tests for SOS lifecycle (`PENDING` → `ACKNOWLEDGED` → `RESOLVED`) and invalid transition rejection.
- **Completion Criteria**: 100% pass rate on SOS API contract tests and offline-save-then-online-submit mobile flow.

---

## Phase 3: Offline Mesh Communication, Store-and-Forward, Deduplication, TTL & Gateway Sync

- **Development Objectives**: Enable zero-internet SOS propagation across BLE / Wi-Fi Direct relay nodes and batch synchronization at Rescue Gateways, plus return-path status ACKs.
- **Modules Involved**: `mesh/`, `mobile/`, `integration/`, `backend/`
- **Dependencies**: Phase 2 completed (local SQLite queue and backend sync endpoint).
- **Technical Implementation Steps**:
  1. Implement compact packet serializer/deserializer conforming to `mesh/protocol/packet_schema.json` (UUIDv7 `message_id`, `ttl_hops`, `expires_at`, encrypted payload).
  2. Build BLE peripheral/central discovery and GATT/Wi-Fi Direct transfer service in `mobile/` + `mesh/`.
  3. Implement store-and-forward relay cache with bloom-filter/SQLite `seen_messages` deduplication and exponential-backoff retry queue.
  4. Build Rescue Gateway sync daemon (`integration/`) calling `POST /api/v1/sync/batch` and polling `GET /api/v1/sync/ack` for return-path delivery confirmations.
- **Expected Output**: Two or more offline devices can relay an SOS packet to a gateway device, which uploads it to FastAPI and returns an ACK back through the mesh.
- **Testing Requirements**:
  - Multi-hop mesh simulation tests (deduplication under cycles, TTL=0 drop, expired packet purge).
  - Gateway idempotency test (submitting duplicate `message_id` batches produces zero duplicate DB rows).
- **Completion Criteria**: Verified 3-hop offline relay and idempotent gateway sync with return-path status update.

---

## Phase 4: SOS Prioritization, Medical Inventory, Resource Matching & AI Demand Forecasting

- **Development Objectives**: Automate emergency triage ranking, track relief camp medical inventory, match requests to optimal resources, and deploy the Random Forest medicine demand forecasting pipeline.
- **Modules Involved**: `backend/`, `ai/`, `database/`
- **Dependencies**: Phase 2 & 3 data ingestion working.
- **Technical Implementation Steps**:
  1. Implement deterministic **SOS Priority Engine** (`backend/app/services/priority_engine.py`) scoring medical severity, vulnerable groups, headcount, flood depth, and wait time.
  2. Implement **Medical Inventory** & **Relief Camp** CRUD endpoints (`GET/POST/PATCH /api/v1/inventory`).
  3. Implement **Resource Matching Engine** (`backend/app/services/resource_matcher.py`) using PostGIS `ST_DWithin` / `ST_Distance` + stock availability constraints.
  4. Train and evaluate `ai/src/forecasting_pipeline.py` (Random Forest Regressor vs Moving-Average baseline using time-based split, MAE, RMSE), expose `POST /api/v1/forecast/demand`, and generate shortage + redistribution alerts.
- **Expected Output**: Incoming SOS requests receive automated priority scores and matched camp/team recommendations; AI endpoint outputs 24–72h medicine demand forecasts and shortage alerts.
- **Testing Requirements**:
  - Unit tests for triage scoring edge cases (critical trauma vs low supply).
  - PostGIS spatial matching tests.
  - AI evaluation check verifying Random Forest MAE/RMSE against moving-average baseline on time-split test data.
- **Completion Criteria**: Priority, matching, and forecasting endpoints return validated outputs within <300ms API latency.

---

## Phase 5: GIS Dashboard, Flood Mapping, Blocked Roads, Safe Routing & Rescue Coordination

- **Development Objectives**: Deliver the full operational Rescue Command Dashboard with real-time SOS map, priority queue, flood polygon & blocked-road overlays, safe routing, team dispatch, and AI shortage panels.
- **Modules Involved**: `dashboard/`, `backend/`, `database/`
- **Dependencies**: Phase 4 APIs and PostGIS spatial data.
- **Technical Implementation Steps**:
  1. Implement GeoJSON endpoints for active SOS markers, flood hazard polygons, blocked road segments, and relief camps.
  2. Integrate flood-aware / obstruction-aware safe routing (PostGIS pgRouting or OSRM with excluded polygons) via `POST /api/v1/routing/safe-path`.
  3. Build interactive Leaflet dashboard panels: Priority SOS List, Rescue Team Dispatch modal, ETA & Status tracker, AI Shortage Alerts, and `last_updated` freshness indicators.
  4. Configure local/offline tile caching (`OFFLINE_TILE_SERVER_URL` / Service Worker) for degraded-connectivity command posts.
- **Expected Output**: Operators can view prioritized SOS pins, toggle flood/roadblock layers, compute safe rescue routes, dispatch teams, and monitor forecasted medicine shortages.
- **Testing Requirements**:
  - Route avoidance test: verify computed safe path detours around active flood/blocked-road polygons.
  - Dashboard E2E UI test (map render, filter by priority, dispatch action).
- **Completion Criteria**: Complete command workflow from SOS appearance on map to team dispatch and ETA display.

---

## Phase 6: End-to-End Integration, Disaster Simulation, Optimization & Final Prototype Demo

- **Development Objectives**: Validate the entire SOZO platform under realistic flood-blackout simulation, optimize battery/latency/query performance, and prepare the final demonstration.
- **Modules Involved**: All modules (`mobile/`, `mesh/`, `backend/`, `ai/`, `dashboard/`, `integration/`, `tests/`)
- **Dependencies**: Phases 1–5 completed.
- **Technical Implementation Steps**:
  1. Build end-to-end disaster simulation script in `integration/` (simulating 500+ SOS packets, intermittent gateways, flood polygon expansion, and inventory depletion).
  2. Profile PostGIS spatial queries (add GIST indexes), FastAPI async pooling, and mobile BLE scan duty-cycling.
  3. Execute security audit (JWT expiry, RBAC enforcement, encrypted mesh payload verification).
  4. Run full prototype demonstration scenario: Offline Citizen SOS → Multi-hop Mesh → Gateway → AI Priority & Match → GIS Safe Route Dispatch → Return Delivery Confirmation.
- **Expected Output**: Verified, stress-tested prototype with documented benchmark metrics (sync throughput, query latency, AI MAE/RMSE).
- **Testing Requirements**:
  - Full E2E integration test suite passing.
  - Load test (1,000 concurrent SOS records in PostGIS + dashboard render).
- **Completion Criteria**: Zero critical/high defects; full end-to-end disaster response loop demonstrated reliably.
