# SOZO Offline Network Protocol

> **Status**:
> - **Implemented & Tested**: Store-and-forward relay logic, `seen_messages` deduplication, `ttl_hops` / `hop_count` updates, `expires_at` filtering, latency/loss simulation, and `/relay/ingest` batch ingestion in [`relay_simulator/`](../../relay_simulator/README.md) and [`backend/app/services/relay_ingest.py`](../../backend/app/services/relay_ingest.py).
> - **Proposed (Not Yet Implemented)**: Live Flutter BLE/Wi-Fi Direct radio transport, SQLite retry scheduler in Dart, and ESP32 LoRa firmware.

---

## 1. Transport Layers
1. **BLE (Bluetooth Low Energy)**: Primary discovery and small-packet (< 512 B) GATT transfer between nearby citizen/volunteer phones.
2. **Wi-Fi Direct**: High-throughput peer-to-peer handoff when a device has > 5 queued packets.
3. **ESP32 LoRa Hardware Relay Nodes**: Sub-GHz (2–10 km) bridge nodes bridging isolated flood pockets to Rescue Gateways via `SOZO_FRAME_V1:<json>\n` serial framing.

---

## 2. Relay & Deduplication Rules

```mermaid
flowchart TD
    RX["Receive MeshPacket"] --> VAL{"Valid Schema?"}
    VAL -->|No| DROP_INV["Drop: INVALID"]
    VAL -->|Yes| SEEN{"message_id in seen_messages?"}
    SEEN -->|Yes| DROP_DUP["Drop: DUPLICATE"]
    SEEN -->|No| EXP{"now >= expires_at?"}
    EXP -->|Yes| DROP_EXP["Drop: EXPIRED"]
    EXP -->|No| MARK["Record message_id in seen_messages"]
    MARK --> GW{"Is Node a Gateway / LoRa Bridge?"}
    GW -->|Yes| INGEST["Buffer & POST /relay/ingest"]
    GW -->|No| TTL{"ttl_hops > 0?"}
    TTL -->|No| DROP_TTL["Drop: TTL_EXHAUSTED"]
    TTL -->|Yes| FWD["Decrement ttl_hops, Increment hop_count, Enqueue"]
```

### 2.1 Deduplication (`seen_messages`)
- Every node maintains a `seen_messages` table/map keyed by `message_id`.
- Recording `message_id` **before** forwarding prevents routing loops in cyclic mesh topologies.

### 2.2 Hop Limits & Expiry
- `ttl_hops` initializes at `8` (max `16`). Each intermediate relay decrements `ttl_hops` by `1` and increments `hop_count` by `1`.
- Packets with `ttl_hops == 0` are not forwarded further.
- Packets where `now_epoch >= expires_at` (default 24h TTL) are dropped and purged.

### 2.3 Offline Queue & Retry Rules (Proposed for Mobile / SQLite)
- Outbound packets in SQLite `sos_queue` use exponential backoff:
  `next_retry_at = now + min(300, 5 * 2^retry_count)` seconds.
- Duty-cycling throttles BLE scanning when battery drops below 20%.

---

## 3. Gateway Synchronization & Acknowledgement Flow

```mermaid
sequenceDiagram
    participant App as Flutter App (SQLite Queue)
    participant Relay as Phone / ESP32 LoRa Relay
    participant GW as Rescue Gateway
    participant API as FastAPI (/relay/ingest)
    participant DB as PostgreSQL / PostGIS

    App->>Relay: Transmit MeshPacket (ttl_hops=8, hop_count=0)
    Relay->>GW: Forward MeshPacket (ttl_hops=7, hop_count=1)
    GW->>API: POST /relay/ingest {gateway_id, packets}
    API->>DB: Deduplicate by message_id & persist
    API-->>GW: 200 OK {accepted_ids, duplicate_ids, rejected}
    API-->>GW: Downlink ACK / STATUS_UPDATE packet
    GW->>Relay: Broadcast ACK (packet_type="ACK")
    Relay->>App: Deliver ACK -> Update SQLite request_status_cache
```
