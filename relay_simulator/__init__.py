"""SOZO Relay Simulator — Independent offline multi-hop mesh simulation package."""

from relay_simulator.engine import RelaySimulatorEngine
from relay_simulator.models import LinkConfig, MeshPacket, NodeRole, SimulationMetrics
from relay_simulator.relay_node import ReceiveOutcome, RelayNode
from relay_simulator.topology import NetworkTopology, TopologyNode, build_linear_topology
from relay_simulator.transport import (
    GatewayTransport,
    HardwareBridgeTransport,
    HttpRelayIngestTransport,
    InProcessRelayIngestTransport,
)

__all__ = [
    "GatewayTransport",
    "HardwareBridgeTransport",
    "HttpRelayIngestTransport",
    "InProcessRelayIngestTransport",
    "LinkConfig",
    "MeshPacket",
    "NetworkTopology",
    "NodeRole",
    "ReceiveOutcome",
    "RelayNode",
    "RelaySimulatorEngine",
    "SimulationMetrics",
    "TopologyNode",
    "build_linear_topology",
]
