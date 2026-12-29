# SOZO Message Lifecycle

> **Scope**: Defines the complete lifecycle of an offline SOS and its return acknowledgement across the SOZO network, distinguishing **Implemented & Tested** simulator/ingest behavior from **Proposed** mobile/hardware components.

---

## 1. State Machine

```mermaid
stateDiagram-v2
    [*] --> QUEUED_LOCAL : SOS created in SQLite (hop_count=0, ttl_hops=8)
    QUEUED_LOCAL --> RELAYING : Transmitted via BLE / Wi-Fi Direct / LoRa
    RELAYING --> RELAYING : Next hop (ttl_hops - 1, hop_count + 1)
    RELAYING --> DROPPED_TTL : ttl_hops == 0 (Tested)
    RELAYING --> DROPPED_EXPIRED : now >= expires_at (Tested)
    RELAYING --> DROPPED_DUPLICATE : message_id in seen_messages (Tested)
    RELAYING --> GATEWAY_BUFFERED : Reached Gateway / LoRa Bridge (Tested)
    GATEWAY_BUFFERED --> INGESTED_BACKEND : POST /relay/ingest accepted (Tested)
    INGESTED_BACKEND --> DISPATCHED : Rescue team assigned on Dashboard (Proposed)
    DISPATCHED --> ACK_RETURNED : Downlink ACK relayed to origin device (Proposed)
    ACK_RETURNED --> [*]
```

---

## 2. Step-by-Step Lifecycle

### Phase A: Creation & Local Queueing (Proposed on Mobile; Schema Defined)
1. Citizen or volunteer creates an SOS in the Flutter app.
2. App generates a unique `message_id` (UUIDv7), sets `ttl_hops = 8`, `hop_count = 0`, `expires_at = now + 86400`, encrypts sensitive fields (`payload_encrypted`), and signs (`signature_hex`).
3. Packet is persisted to SQLite `sos_queue` with `sync_status = 'QUEUED'`.

### Phase B: Multi-Hop Offline Relaying (Implemented & Tested in `relay_simulator/`)
1. **Validation**: Receiving node validates all 12 required fields of `MeshPacket`.
2. **Duplicate Prevention**: Node checks `seen_messages[message_id]`. Duplicates are dropped immediately.
3. **Expiry & Hop Limit**: Node drops packets where `now >= expires_at` or `ttl_hops <= 0`.
4. **Forwarding**: Relay decrements `ttl_hops`, increments `hop_count`, enqueues to `outbound_queue`, and schedules transmission over configured links (with simulated latency and packet loss).

### Phase C: Gateway Synchronization (Implemented & Tested at `/relay/ingest`)
1. When a packet reaches a `GATEWAY` or `LORA_BRIDGE` node, mesh hopping terminates.
2. Gateway batches collected packets and calls `POST /relay/ingest` (`{gateway_id, packets}`).
3. FastAPI `RelayIngestService` deduplicates by `message_id` and returns `accepted_ids`, `duplicate_ids`, and `rejected`.

### Phase D: Command Dispatch & Return Acknowledgement (Proposed)
1. Backend persists accepted SOS records to PostgreSQL/PostGIS and surfaces them on the Rescue Command Dashboard.
2. When a rescue team is dispatched, backend queues a compact `ACK` / `STATUS_UPDATE` packet (`packet_type = "ACK"`) for downlink broadcast through Gateways back to the originating Flutter app's `request_status_cache`.
