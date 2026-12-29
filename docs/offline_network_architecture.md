# SOZO Offline Network Architecture

## 1. End-to-End Architecture Diagram

```mermaid
flowchart LR
    subgraph Device["Citizen / Volunteer Device (Offline)"]
        APP["Flutter Mobile SOS App"]
        SQL[("SQLite Offline Queue (sos_queue, seen_messages)")]
        BLE["BLE / Wi-Fi Direct Radio"]
    end

    subgraph Mesh["Decentralized Relay Layer"]
        P2P["Phone-to-Phone Relay Nodes"]
        ESP["ESP32 LoRa Hardware Relay Nodes"]
        SIM["Relay Simulator (relay_simulator/)"]
    end

    subgraph Edge["Gateway Layer"]
        GW["Rescue Gateway (Camp / Vehicle)"]
    end

    subgraph Cloud["Central Command (Online / Local Server)"]
        API["FastAPI Backend (/relay/ingest, /api/v1/sync/batch)"]
        PG[("PostgreSQL + PostGIS")]
        DASH["Rescue Command Dashboard (Leaflet + OSM)"]
    end

    APP <--> SQL
    SQL --> BLE
    BLE <--> P2P
    P2P --> GW
    BLE -.->|Serial / LoRa Bridge| ESP
    ESP -->|Sub-GHz LoRa| GW
    SIM -->|HttpRelayIngestTransport| API
    SIM -.->|HardwareBridgeTransport| ESP
    GW -->|HTTPS Batch Upload| API
    API <--> PG
    PG --> DASH
    DASH -->|Dispatch / Status Update| API
    API -->|Downlink ACK| GW
    GW -->|Mesh Return| P2P
    P2P -->|Status Update| APP
```

---

## 2. Implementation Status Matrix

| Component | Status | Location / Notes |
| :--- | :--- | :--- |
| Shared Mesh Packet v1 Schema | **Implemented & Tested** | [`mesh/protocol/packet_schema.json`](../mesh/protocol/packet_schema.json) |
| Offline Relay Simulator (Topology, Latency, Loss, TTL, Dedup) | **Implemented & Tested** | [`relay_simulator/`](../relay_simulator/README.md), [`tests/test_relay_simulator.py`](../tests/test_relay_simulator.py) |
| Backend `/relay/ingest` Endpoint & Deduplication Service | **Implemented (In-Memory Dedup)** | [`backend/app/main.py`](../backend/app/main.py), [`backend/app/services/relay_ingest.py`](../backend/app/services/relay_ingest.py) |
| Hardware Bridge Serial Framing (`SOZO_FRAME_V1`) | **Implemented & Tested (Stub)** | [`relay_simulator/transport.py`](../relay_simulator/transport.py) |
| SQLite Offline Queue Schema | **Schema Defined** | [`database/sqlite/local_schema.sql`](../database/sqlite/local_schema.sql) |
| PostgreSQL + PostGIS Schema | **Schema Defined** | [`database/migrations/001_initial_schema.sql`](../database/migrations/001_initial_schema.sql) |
| Flutter Mobile SOS App & BLE/Wi-Fi Direct | **Proposed** | [`mobile/README.md`](../mobile/README.md) |
| ESP32 LoRa Hardware Relay Firmware | **Proposed** | Future integration via `HardwareBridgeTransport` |
| Rescue Command Dashboard (Live API Wiring) | **Proposed (Static Shell)** | [`dashboard/index.html`](../dashboard/index.html) |

---

## 3. Architectural Boundaries
- **Offline Devices (`mobile/`, `SQLite`)**: Own local SOS persistence, keypair signing, and radio discovery; never perform global triage.
- **Relay Layer (`mesh/`, `relay_simulator/`, ESP32 LoRa)**: Statelessly forwards encrypted `MeshPacket` envelopes bounded by `ttl_hops`, `expires_at`, and `seen_messages`.
- **Gateway & Backend (`integration/`, `backend/`)**: Terminates mesh hops, validates schemas at `/relay/ingest`, deduplicates by `message_id`, and persists to PostgreSQL/PostGIS.
