# 04 — Offline Mesh Communication Design

## 1. Overview
When cellular towers and internet backhaul fail during floods, SOZO switches automatically to a **delay-tolerant, store-and-forward mesh network** over **Bluetooth Low Energy (BLE)** and **Wi-Fi Direct**.

```mermaid
sequenceDiagram
    participant C as Citizen App (Offline)
    participant R1 as Relay Phone 1
    participant R2 as Relay Phone 2
    participant GW as Rescue Gateway
    participant API as FastAPI Backend

    C->>C: Write SOS to SQLite (UUIDv7, TTL=8)
    C->>R1: BLE Advertise + GATT Write (Encrypted Packet)
    R1->>R1: Check seen_messages (New) -> Store & Decrement TTL (7)
    R1->>R2: Wi-Fi Direct / BLE Relay (TTL=7)
    R2->>R2: Check seen_messages (New) -> Store & Decrement TTL (6)
    R2->>GW: Relay to Rescue Gateway
    GW->>API: POST /api/v1/sync/batch (Idempotent)
    API-->>GW: 200 OK + Downlink ACK Packet
    GW->>R2: Broadcast Compact ACK (message_id, DISPATCHED)
    R2->>R1: Relay ACK
    R1->>C: Update Local SQLite Status & Family Reconnect
```

---

## 2. Core Protocol Mechanics

### 2.1 BLE Device Discovery & Wi-Fi Direct Handoff
- **BLE Service UUID**: Devices advertise a fixed 128-bit SOZO Service UUID with compact manufacturer data flags (`has_pending_sos`, `is_gateway`, `battery_tier`).
- **Small Packets (< 512 bytes)**: Transferred directly via BLE GATT characteristics (fast, low setup overhead).
- **Bulk / Batch Sync**: When two devices have > 5 queued packets or media metadata, they negotiate a **Wi-Fi Direct** group for high-throughput transfer, then tear down the group to conserve battery.

### 2.2 Store-and-Forward & Multi-Hop Relay
- Every participating phone acts as both **originator** and **mule/relay**.
- Incoming valid packets are persisted in local SQLite (`sos_queue`) so relays survive app restarts and temporary radio dropouts.
- Relays forward packets opportunistically whenever a peer with a lower hop-distance to a gateway (or any unseen peer) is discovered.

### 2.3 Unique Message IDs, TTL, Expiry & Deduplication
- **Unique `message_id`**: **UUIDv7** (time-ordered 128-bit UUID) generated on the origin device. Used as the primary key in `seen_messages` (SQLite) and `UNIQUE` constraint in `emergency_requests` (PostgreSQL).
- **Deduplication**: Before storing or forwarding, every node checks `seen_messages`. If `message_id` exists, the packet is dropped immediately, preventing broadcast storms and routing loops.
- **TTL (`ttl_hops`)**: Initialized to `8` (configurable via `MESH_DEFAULT_TTL_HOPS`). Each relay decrements `ttl_hops` by 1; packets with `ttl_hops == 0` are not forwarded further.
- **Expiry (`expires_at`)**: Unix epoch timestamp (default `24h` / `86400s`). Expired packets are purged from relay queues to prevent stale flooding.

### 2.4 Retry Queues & Gateway Synchronization
- **Exponential Backoff**: Failed peer transmissions increment `retry_count` and schedule `next_retry_at = now + min(300, 5 * 2^retry_count)` seconds.
- **Gateway Sync**: Rescue Gateways (camp laptops, responder tablets, vehicle nodes) continuously listen on BLE/Wi-Fi Direct and upload batches to `POST /api/v1/sync/batch`, then pull return-path ACKs from `GET /api/v1/sync/ack`.

### 2.5 Secure Message Transmission
- **Confidentiality**: Victim medical notes and identity are encrypted with **AES-256-GCM** before leaving the origin phone. Relay nodes only see the routing envelope (`message_id`, `ttl_hops`, `expires_at`, `urgency_hint`, coarse geohash).
- **Integrity & Authenticity**: Origin devices sign the packet hash with **Ed25519**, preventing spoofed SOS injection by malicious relays.

---

## 3. Real-World Constraints & Hardware Gateways

| Constraint | Technical Impact | Mitigation Strategy |
| :--- | :--- | :--- |
| **iOS / Android Background BLE** | iOS restricts background BLE scanning/advertising; Android OEMs kill background services. | Use Android Foreground Service with persistent notification; on iOS, use CoreBluetooth state restoration + foreground volunteer mode. |
| **Battery Consumption** | Continuous BLE scanning and Wi-Fi Direct drain battery rapidly during power outages. | Adaptive duty-cycling (e.g., 2s scan / 10s sleep) and automatic relay throttling below 20% battery. |
| **Relay Node Density** | Sparse rural/flooded areas may have no nearby phones within 30–100m BLE range. | Deploy mobile **SOZO Gateway Nodes** on rescue boats, drones, or relief vehicles. |
| **Need for LoRa / Satellite** | BLE/Wi-Fi Direct cannot bridge multi-kilometer dead zones. | `integration/` defines a **LoRa / Satellite Gateway Adapter** that bridges compact SOS frames over sub-GHz LoRa (2–10 km) or Starlink/Iridium backhaul. |

---

## 4. Independent Relay Simulator & Hardware Readiness
To validate multi-hop routing, latency, packet loss, hop limits (`ttl_hops`), and `seen_messages` duplicate suppression without physical devices, SOZO includes an independent [`relay_simulator/`](../relay_simulator/README.md) package:
- **Shared Schema**: Uses `MeshPacket` aligned 1-to-1 with [`mesh/protocol/packet_schema.json`](../mesh/protocol/packet_schema.json).
- **Backend Integration**: Gateways in the simulator flush delivered packets to `POST /relay/ingest` via `HttpRelayIngestTransport`.
- **Arduino / LoRa Bridge Readiness**: `HardwareBridgeTransport` implements the same `GatewayTransport` interface, encoding packets into newline-delimited serial frames (`SOZO_FRAME_V1:<json>\n`) for future UART/LoRa hardware integration.
