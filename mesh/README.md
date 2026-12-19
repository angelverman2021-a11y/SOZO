# SOZO Offline Mesh Protocol (`mesh/`)

Delay-tolerant, store-and-forward communication layer over **BLE** and **Wi-Fi Direct**.

## Status
- **Specified**: Packet JSON schema (`protocol/packet_schema.json`) and protocol mechanics ([docs/04-offline-mesh-communication.md](../docs/04-offline-mesh-communication.md)).
- **Planned**: Native Android/iOS BLE GATT & Wi-Fi Direct transport bindings + Python discrete-event mesh simulator.

## Packet Lifecycle Rules
1. Origin device assigns a **UUIDv7 `message_id`**, sets `ttl_hops = 8`, `expires_at = now + 86400s`, encrypts sensitive payload with **AES-256-GCM**, and signs with **Ed25519**.
2. Relay checks local SQLite `seen_messages`. Duplicates are dropped immediately.
3. Valid unseen packets with `ttl_hops > 0` and `expires_at > now` are persisted to `sos_queue`, `ttl_hops` is decremented by 1, and `hop_count` is incremented by 1.
4. Gateways batch-upload received packets to `POST /api/v1/sync/batch` and broadcast compact `ACK` / `STATUS_UPDATE` frames back down the mesh.
