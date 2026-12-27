"""Discrete-event simulation engine for SOZO offline multi-hop relay."""

from __future__ import annotations

import heapq
import random
from dataclasses import dataclass
from typing import Any

from relay_simulator.models import MeshPacket, NodeRole, SimulationMetrics
from relay_simulator.relay_node import RelayNode
from relay_simulator.topology import NetworkTopology
from relay_simulator.transport import GatewayTransport


@dataclass(order=True)
class _ScheduledEvent:
    deliver_at_ms: int
    seq: int
    target_node_id: str
    packet: MeshPacket
    path: list[str]


class RelaySimulatorEngine:
    """
    Simulates offline store-and-forward packet propagation across a configurable
    NetworkTopology with latency, packet loss, TTL limits, and duplicate prevention.
    """

    def __init__(
        self,
        topology: NetworkTopology,
        seed: int | None = 42,
        start_epoch: int = 1_700_000_000,
        transport: GatewayTransport | None = None,
    ) -> None:
        self.topology = topology
        self.rng = random.Random(seed)
        self.start_epoch = start_epoch
        self.transport = transport
        self.nodes: dict[str, RelayNode] = {
            n.node_id: RelayNode(node_id=n.node_id, role=n.role)
            for n in topology.nodes()
        }
        self._event_queue: list[_ScheduledEvent] = []
        self._seq = 0
        self.metrics = SimulationMetrics()

    def inject_packet(self, origin_node_id: str, packet: MeshPacket, at_ms: int = 0) -> None:
        """Inject an initial MeshPacket at `origin_node_id`."""
        packet.validate()
        if origin_node_id not in self.nodes:
            raise KeyError(f"Unknown origin_node_id: {origin_node_id}")
        self.metrics.packets_injected += 1
        self._schedule(at_ms, origin_node_id, packet, [origin_node_id])

    def _schedule(self, deliver_at_ms: int, target_node_id: str, packet: MeshPacket, path: list[str]) -> None:
        self._seq += 1
        heapq.heappush(
            self._event_queue,
            _ScheduledEvent(
                deliver_at_ms=deliver_at_ms,
                seq=self._seq,
                target_node_id=target_node_id,
                packet=packet,
                path=path,
            ),
        )

    def run(self, max_time_ms: int = 60_000) -> SimulationMetrics:
        """Execute scheduled relay events up to `max_time_ms` and flush gateways."""
        while self._event_queue:
            event = heapq.heappop(self._event_queue)
            if event.deliver_at_ms > max_time_ms:
                break

            topo_node = self.topology.get_node(event.target_node_id)
            if not topo_node.is_online:
                continue

            now_epoch = self.start_epoch + (event.deliver_at_ms // 1000)
            relay_node = self.nodes[event.target_node_id]
            outcome = relay_node.receive(event.packet, now_epoch=now_epoch)

            if not outcome.accepted:
                if outcome.reason == "DUPLICATE":
                    self.metrics.duplicates_suppressed += 1
                elif outcome.reason == "EXPIRED":
                    self.metrics.packets_dropped_expired += 1
                elif outcome.reason == "TTL_EXHAUSTED":
                    self.metrics.packets_dropped_ttl += 1
                continue

            self.metrics.max_hop_observed = max(self.metrics.max_hop_observed, event.packet.hop_count)

            if relay_node.role in (NodeRole.GATEWAY, NodeRole.LORA_BRIDGE):
                self.metrics.gateway_deliveries += 1
                self.metrics.total_latency_ms += event.deliver_at_ms
                self.metrics.delivery_paths[event.packet.message_id] = list(event.path)
                continue

            if outcome.forwarded_packet is None:
                continue

            for link in self.topology.neighbors(event.target_node_id):
                self.metrics.transmissions_attempted += 1
                if self.rng.random() < link.packet_loss_rate:
                    self.metrics.packets_dropped_loss += 1
                    continue
                self._schedule(
                    deliver_at_ms=event.deliver_at_ms + link.latency_ms,
                    target_node_id=link.target_node_id,
                    packet=outcome.forwarded_packet,
                    path=[*event.path, link.target_node_id],
                )

        if self.transport is not None:
            self._flush_gateways()

        return self.metrics

    def _flush_gateways(self) -> None:
        """Forward all gateway-collected packets through the configured GatewayTransport."""
        if self.transport is None:
            return
        for node in self.nodes.values():
            if node.role in (NodeRole.GATEWAY, NodeRole.LORA_BRIDGE) and node.delivered_to_gateway:
                res: dict[str, Any] = self.transport.ingest_batch(
                    gateway_id=node.node_id,
                    packets=node.delivered_to_gateway,
                )
                self.metrics.ingest_accepted += len(res.get("accepted_ids", []))
                self.metrics.ingest_duplicates += len(res.get("duplicate_ids", []))
                node.delivered_to_gateway.clear()
