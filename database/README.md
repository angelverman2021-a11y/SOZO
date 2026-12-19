# SOZO Database Layer (`database/`)

This directory contains the authoritative data persistence schemas for both the central command server and offline field devices.

## Structure
- [`migrations/001_initial_schema.sql`](migrations/001_initial_schema.sql) — PostgreSQL 15+ and PostGIS 3+ schema defining all 9 core tables (`users`, `relief_camps`, `rescue_teams`, `emergency_requests`, `medical_information`, `medical_inventory`, `resource_deliveries`, `message_queue`, `request_status_history`) with `GEOGRAPHY(POINT, 4326)` spatial columns and `GIST` indexes.
- [`sqlite/local_schema.sql`](sqlite/local_schema.sql) — Lightweight SQLite schema embedded in the Flutter mobile app for offline SOS persistence, store-and-forward retry scheduling, `seen_messages` deduplication, and Family Reconnect status caching.
- `seeds/` — Development and simulation seed scripts (to be populated during Phase 1/Phase 6).

## Design Principles
1. **Idempotent Ingestion**: `emergency_requests.message_id` is `UNIQUE`, ensuring duplicate mesh relays arriving through multiple gateways never create duplicate SOS incidents.
2. **Immutable Audit Trail**: `request_status_history` appends every status transition for post-disaster accountability.
3. **Spatial Indexing**: All coordinate columns use WGS84 (`SRID 4326`) `GEOGRAPHY` types for accurate metric distance queries (`ST_Distance`, `ST_DWithin`).
