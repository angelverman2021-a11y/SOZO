# SOZO Integration & Disaster Simulation (`integration/`)

Bridges offline edge networks to the central FastAPI backend and provides an end-to-end disaster simulation harness.

## Status
- **Specified**: Gateway sync contract (`POST /api/v1/sync/batch`, `GET /api/v1/sync/ack`) and LoRa/Satellite bridge requirements ([docs/04-offline-mesh-communication.md](../docs/04-offline-mesh-communication.md)).
- **Planned**:
  - `gateway_sync_daemon.py` — Polls local mesh receiver and performs idempotent batch uploads to FastAPI.
  - `lora_bridge.py` — Optional sub-GHz LoRa / Satellite packet adapter for multi-kilometer dead zones.
  - `disaster_simulator.py` — Phase 6 discrete-event simulator generating 500+ SOS packets, relay hops, and flood expansion.
