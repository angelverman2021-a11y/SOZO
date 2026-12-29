# SOZO Mesh Packet Schema (`v1`)

> **Status**:
> - **Implemented & Tested**: JSON Schema ([`packet_schema.json`](packet_schema.json)), `MeshPacket` validation in [`relay_simulator/models.py`](../../relay_simulator/models.py), `MeshPacketV1` Pydantic contract in [`backend/app/api/v1/contracts.py`](../../backend/app/api/v1/contracts.py), and `HardwareBridgeTransport` serial frame encoding (`SOZO_FRAME_V1:<json>\n`).
> - **Proposed (Not Yet Implemented)**: Client-side AES-256-GCM encryption and Ed25519 signing in Flutter/ESP32 firmware.

---

## 1. Packet Structure

Every offline message transmitted over BLE, Wi-Fi Direct, ESP32 LoRa serial bridges, or the Relay Simulator conforms to [`packet_schema.json`](packet_schema.json).

| Field | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `version` | `integer` | `const: 1` | Protocol version for forward compatibility |
| `packet_type` | `string` | `SOS`, `ACK`, `STATUS_UPDATE`, `FAMILY_PING` | Message class (uplink SOS vs downlink ACK/status) |
| `message_id` | `string (uuid)` | Globally unique UUID (UUIDv7 recommended) | Idempotent deduplication key (`seen_messages`, PostGIS `UNIQUE`) |
| `origin_device_id` | `string` | Length `8..128` | Originator device identifier |
| `ttl_hops` | `integer` | `0..16` (default `8`) | Remaining relay hops; `0` stops further forwarding |
| `hop_count` | `integer` | `0..16` (starts at `0`) | Number of relays traversed so far |
| `expires_at` | `integer` | Unix epoch seconds | Hard expiry timestamp; expired packets are purged |
| `origin_created_at` | `string` | ISO-8601 `date-time` | Original creation timestamp on offline device |
| `urgency_hint` | `string` | `CRITICAL`, `HIGH`, `MEDIUM`, `LOW` | Plaintext triage hint for relay prioritization |
| `geohash_coarse` | `string` | Length `4..8` | Coarse location for spatial relay filtering without exposing exact GPS |
| `payload_encrypted` | `string` | Non-empty Base64 | AES-256-GCM ciphertext (exact GPS, medical context, identity) |
| `signature_hex` | `string` | Non-empty hex | Ed25519 signature over canonical header + `payload_encrypted` |

---

## 2. Wire & Hardware Framing

### 2.1 JSON Envelope (BLE / Wi-Fi Direct / `/relay/ingest`)
```json
{
  "version": 1,
  "packet_type": "SOS",
  "message_id": "0193f1a2-7c40-7b12-9e1a-44b89c100001",
  "origin_device_id": "device-citizen-001",
  "ttl_hops": 8,
  "hop_count": 0,
  "expires_at": 1700086400,
  "origin_created_at": "2026-12-29T10:00:00Z",
  "urgency_hint": "CRITICAL",
  "geohash_coarse": "wh0q9",
  "payload_encrypted": "ZW5jcnlwdGVkLXNvcy1wYXlsb2Fk",
  "signature_hex": "abababababababababababababababababababababababababababababababab"
}
```

### 2.2 ESP32 LoRa / Serial Bridge Frame (Implemented in `HardwareBridgeTransport`)
For UART/serial communication between gateways and ESP32 LoRa relay nodes, packets are framed as newline-delimited JSON:
```text
SOZO_FRAME_V1:{"version":1,"packet_type":"SOS",...}\n
```
