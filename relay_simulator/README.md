# SOZO Relay Simulator (`relay_simulator/`)

Independent, modular discrete-event simulator for SOZO's offline store-and-forward mesh network.

## Architecture & Module Boundaries
`relay_simulator/` is completely decoupled from `backend/`, `mobile/`, and `dashboard/`, communicating solely through:
1. **Shared Packet Schema** (`mesh/protocol/packet_schema.json` ↔ `relay_simulator/models.py:MeshPacket`)
2. **Gateway Ingestion API** (`POST /relay/ingest` via `HttpRelayIngestTransport` or `InProcessRelayIngestTransport`)
3. **Hardware Bridge Adapter** (`HardwareBridgeTransport` for future Arduino / LoRa serial frames)

```text
relay_simulator/
├── models.py       # MeshPacket v1 validation, LinkConfig, NodeRole, SimulationMetrics
├── topology.py     # NetworkTopology graph & linear/mesh builders (latency, packet loss)
├── relay_node.py   # Per-node seen_messages deduplication, TTL decrement, expiry check
├── transport.py    # /relay/ingest HTTP adapter & Arduino/LoRa serial framing stub
├── engine.py       # Event-driven multi-hop simulation engine
└── __init__.py     # Public package exports
```

## Quick Usage
```python
from relay_simulator import (
    HttpRelayIngestTransport,
    MeshPacket,
    RelaySimulatorEngine,
    build_linear_topology,
)

topo = build_linear_topology(
    ["citizen-01", "relay-01", "relay-02", "gateway-01"],
    latency_ms=45,
    packet_loss_rate=0.05,
)
transport = HttpRelayIngestTransport("http://localhost:8000/relay/ingest")
engine = RelaySimulatorEngine(topology=topo, seed=42, transport=transport)
```

## Future Arduino / LoRa Hardware Readiness
`HardwareBridgeTransport` implements `GatewayTransport` and encodes validated `MeshPacket` instances into newline-delimited serial frames (`SOZO_FRAME_V1:<json>\n`), allowing a physical Arduino/LoRa gateway to replace or mirror the simulated HTTP transport without changing `engine.py` or `relay_node.py`.
