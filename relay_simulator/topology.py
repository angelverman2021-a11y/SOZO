"""Configurable network topology definitions for the SOZO Relay Simulator."""

from __future__ import annotations

from dataclasses import dataclass, field

from relay_simulator.models import LinkConfig, NodeRole


@dataclass
class TopologyNode:
    """Metadata for a node inside the simulated mesh topology."""

    node_id: str
    role: NodeRole
    is_online: bool = True
    links: list[LinkConfig] = field(default_factory=list)


class NetworkTopology:
    """Graph representation of offline relay nodes, gateways, and links."""

    def __init__(self) -> None:
        self._nodes: dict[str, TopologyNode] = {}

    def add_node(self, node_id: str, role: NodeRole, is_online: bool = True) -> TopologyNode:
        if node_id in self._nodes:
            raise ValueError(f"Duplicate node_id in topology: {node_id}")
        node = TopologyNode(node_id=node_id, role=role, is_online=is_online)
        self._nodes[node_id] = node
        return node

    def add_link(
        self,
        source_id: str,
        target_id: str,
        latency_ms: int = 50,
        packet_loss_rate: float = 0.0,
        channel: str = "ble_mesh",
        bidirectional: bool = True,
    ) -> None:
        if source_id not in self._nodes or target_id not in self._nodes:
            raise KeyError("Both source_id and target_id must exist in topology")
        if source_id == target_id:
            raise ValueError("Self-loops are not permitted in relay topology")

        self._nodes[source_id].links.append(
            LinkConfig(
                target_node_id=target_id,
                latency_ms=latency_ms,
                packet_loss_rate=packet_loss_rate,
                channel=channel,
            )
        )
        if bidirectional:
            self._nodes[target_id].links.append(
                LinkConfig(
                    target_node_id=source_id,
                    latency_ms=latency_ms,
                    packet_loss_rate=packet_loss_rate,
                    channel=channel,
                )
            )

    def get_node(self, node_id: str) -> TopologyNode:
        return self._nodes[node_id]

    def neighbors(self, node_id: str) -> list[LinkConfig]:
        return list(self._nodes[node_id].links)

    def nodes(self) -> list[TopologyNode]:
        return list(self._nodes.values())

    def gateways(self) -> list[TopologyNode]:
        return [n for n in self._nodes.values() if n.role in (NodeRole.GATEWAY, NodeRole.LORA_BRIDGE)]


def build_linear_topology(
    node_ids: list[str],
    latency_ms: int = 40,
    packet_loss_rate: float = 0.0,
    gateway_at_end: bool = True,
) -> NetworkTopology:
    """Build a linear multi-hop chain: node[0] -> node[1] -> ... -> node[-1]."""
    if len(node_ids) < 2:
        raise ValueError("Linear topology requires at least 2 nodes")

    topo = NetworkTopology()
    for idx, nid in enumerate(node_ids):
        if idx == 0:
            role = NodeRole.CITIZEN
        elif gateway_at_end and idx == len(node_ids) - 1:
            role = NodeRole.GATEWAY
        else:
            role = NodeRole.RELAY
        topo.add_node(nid, role=role)

    for idx in range(len(node_ids) - 1):
        topo.add_link(
            node_ids[idx],
            node_ids[idx + 1],
            latency_ms=latency_ms,
            packet_loss_rate=packet_loss_rate,
            bidirectional=True,
        )
    return topo
