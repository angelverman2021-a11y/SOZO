# 01 — Complete System Architecture

<div align="center">
  <img src="../assets/branding/sozo-banner.jpg" alt="SOZO – Help. Connect. Recover." width="100%" />
</div>

## 1. Architectural Vision

**SOZO** is engineered around an **offline-first, store-and-forward, delay-tolerant architecture** designed to operate seamlessly across three connectivity regimes:

1. **Total Blackout (No Cellular / No Internet)**: Citizen and volunteer devices communicate peer-to-peer over **BLE** and **Wi-Fi Direct**, persisting SOS requests and status caches in **local SQLite**.
2. **Edge-to-Cloud Bridge (Intermittent Connectivity)**: **Rescue Gateways** (mobile command units, relief camp laptops, or optional LoRa/satellite bridges) collect queued mesh packets and batch-synchronize them with the **FastAPI Backend** whenever backhaul is available.
3. **Command & Logistics Core (Online / Local Server)**: **PostgreSQL + PostGIS** stores geospatial emergency state, driving four core intelligence engines (**SOS Priority**, **Resource Matching**, **AI Demand Forecasting**, **GIS & Safe Routing**) and the **Rescue Command Dashboard**.

---

## 2. Official System Architecture Reference

![SOZO System Architecture](../assets/architecture/sozo-system-architecture.jpg)

---

## 3. End-to-End Forward & Return Data Flow

```mermaid
flowchart LR
    subgraph Field["Field Layer (Offline-First)"]
        C["Citizen / Victim"]
        V["Volunteer / ASHA Worker"]
        NA["No-App User (Help Portal / SMS)"]
        APP["SOZO Flutter Mobile App"]
        SQL[("Local SQLite Storage")]
        Q["SOS Queue & Retry Manager"]
        MESH["BLE / Wi-Fi Direct Mesh"]
        RELAY["Nearby Phones / Relay Nodes"]
    end

    subgraph Sim["Independent Relay Simulator & Hardware Bridge"]
        RSIM["Relay Simulator Engine (relay_simulator/)"]
        LORA["Future Arduino / LoRa Serial Bridge"]
    end

    subgraph Edge["Edge Bridge"]
        GW["SOZO Rescue Gateway Node"]
    end

    subgraph Core["Command Backend (FastAPI + PostGIS)"]
        API["FastAPI Backend"]
        DB[("PostgreSQL + PostGIS")]
        PRI["SOS Priority & Triage Engine"]
        MAT["Medical Resource Matching"]
        AI["AI Demand Forecasting (Random Forest)"]
        GIS["GIS & Safe Routing Engine"]
    end

    subgraph Command["Rescue Operations & Return Flow"]
        DASH["Rescue Command Dashboard (Leaflet + OSM)"]
        TEAMS["Rescue Teams & Medical Camps"]
        ACK["Delivery Confirmations & Rescue Updates"]
    end

    C --> APP
    V --> APP
    NA --> GW
    APP <--> SQL
    SQL --> Q
    Q --> MESH
    MESH <--> RELAY
    RELAY --> GW
    Q -.->|Offline Simulation| RSIM
    RSIM -->|MeshPacket v1| LORA
    RSIM -->|POST /relay/ingest| API
    LORA -.->|Serial / UART Frames| GW
    GW -->|HTTPS / Batch Sync| API
    API <--> DB
    API --> PRI
    API --> MAT
    API --> AI
    API --> GIS
    PRI --> DASH
    MAT --> DASH
    AI --> DASH
    GIS --> DASH
    DASH -->|Dispatch & Allocation| TEAMS
    TEAMS --> ACK
    ACK -->|Return Status Sync| API
    API -->|Downlink Sync| GW
    GW -->|Mesh Broadcast / Direct| MESH
    MESH -->|Status & Family Reconnect| APP
```

### Forward Flow (Emergency Request Generation to Dispatch)
1. **Capture**: A citizen, volunteer, or ASHA worker submits an SOS via the **Flutter Mobile App** (or a no-app user reaches a local **Help Portal / SMS** gateway).
2. **Persist**: The request is immediately written to **Local SQLite** (`sos_queue` table) with a globally unique `message_id` (UUIDv7) and cryptographic signature, guaranteeing zero data loss if the device powers off or loses signal.
3. **Relay**: If internet is unavailable, the **SOS Queue** hands the packet to the **BLE / Wi-Fi Direct Mesh** layer, which hops across **Relay Devices** using TTL-bounded store-and-forward.
4. **Ingest**: A **Rescue Gateway** with backhaul (cellular, Starlink/satellite, or camp LAN) receives the packet and uploads it to the **FastAPI Backend** (`POST /api/v1/sync/batch`).
5. **Store & Analyze**: FastAPI deduplicates by `message_id`, persists to **PostgreSQL + PostGIS**, and triggers:
   - **SOS Priority Engine**: Computes urgency score (`0–100`) and severity tier (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).
   - **Resource Matching Engine**: Matches required medical supplies/beds to nearest stocked **Relief Camps** and available **Rescue Teams**.
   - **AI Demand Forecasting**: Updates 24–72h medicine consumption projections and shortage alerts.
   - **GIS & Safe Routing**: Computes flood-avoiding, obstruction-aware routes.
6. **Command**: All outputs surface on the **Rescue Command Dashboard** for operator dispatch.

### Return Flow (Delivery Confirmation & Family Reconnect)
1. **Dispatch & Execution**: Rescue teams and medical camps update request status (`DISPATCHED` → `EN_ROUTE` → `DELIVERED` / `RESCUED`) via the dashboard or team mobile client.
2. **Downlink Propagation**: FastAPI queues compact **ACK / Status Update** packets for relevant gateways.
3. **Mesh Return**: Gateways broadcast status updates over the **BLE / Wi-Fi Direct Mesh** (or direct HTTPS when online).
4. **Citizen & Family Notification**: The originating **Flutter App** updates its local SQLite status timeline and triggers **Family Reconnect** status notifications.

---

## 4. Core Module Boundaries

| Module | Primary Responsibility | Explicit Non-Responsibility |
| :--- | :--- | :--- |
| `mobile/` | Citizen/volunteer UI, SOS capture, local SQLite persistence, Family Reconnect UI | Authoritative global triage or multi-camp inventory allocation |
| `mesh/` | BLE/Wi-Fi Direct discovery, framing, store-and-forward, deduplication, TTL, retry | Long-term analytics, GIS routing, user authentication authority |
| `backend/` | REST API, RBAC, deduplication, SOS Priority Engine, Resource Matching, orchestration | Client-side map rendering or raw BLE radio management |
| `database/` | PostGIS geospatial tables, ACID transactions, SQLite local DDL | Business logic or ML model training |
| `ai/` | Random Forest demand forecasting, shortage alerts, redistribution suggestions | **Medical diagnosis, clinical triage decisions, or drug prescription** |
| `dashboard/` | Leaflet/OSM visualization, flood/road overlays, dispatch UI, shortage monitor | Direct database access or unauthenticated state mutation |
| `integration/` | Gateway sync daemons, LoRa/Satellite adapters, end-to-end disaster simulator | Production UI rendering |
| `relay_simulator/` | Independent multi-hop relay simulation (topology, latency, loss, TTL, dedup, `/relay/ingest`) | Backend DB persistence or mobile UI |

---

## 5. Security, Authentication, Encryption, and Privacy

### 5.1 Identity & Authentication
- **Online Clients (Dashboard, Rescue Teams, Camp Managers, Gateways)**: OAuth2 / JWT Bearer tokens (`HS256` or `RS256`) with short-lived access tokens and refresh rotation.
- **Offline Devices (Citizens / Volunteers)**: Device-generated **Ed25519 keypair** provisioned at onboarding. Each SOS packet is signed by the sender's private key so gateways and the backend can verify authenticity even when offline.

### 5.2 Payload Encryption & Data Minimization
- **Mesh Layer**: Relay nodes forward opaque encrypted payloads (`ciphertext_b64`) paired with minimal plaintext routing headers (`message_id`, `ttl_hops`, `expires_at`, `urgency_hint`, `geohash_coarse`).
- **Confidentiality**: Sensitive medical conditions, exact victim identity, and family contact details are encrypted using **AES-256-GCM** (or ChaCha20-Poly1305) under a rotating disaster-zone public key / pre-shared gateway key. Relay phones **cannot** read victim medical details.
- **Privacy**: Location precision in public mesh headers can be coarsened while exact coordinates remain inside the encrypted payload for authorized rescue command decryption.

### 5.3 Audit & Access Control
- **RBAC**: Endpoints enforce role checks (`citizen`, `volunteer`, `camp_manager`, `rescue_team`, `command_admin`).
- **Immutable Audit Trail**: Every status change writes an append-only record to `request_status_history` with `changed_by`, `previous_status`, `new_status`, and `timestamp`.
