"""Independent per-node store-and-forward relay logic."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from relay_simulator.models import MeshPacket, NodeRole


@dataclass(frozen=True)
class ReceiveOutcome:
    """Result of a node processing an incoming MeshPacket."""

    accepted: bool
    reason: str  # ACCEPTED | DUPLICATE | EXPIRED | TTL_EXHAUSTED | INVALID
    forwarded_packet: MeshPacket | None = None


class RelayNode:
    """
    Encapsulates local store-and-forward state for a single mesh node:
    - Duplicate prevention via `seen_messages`
    - Hop limit enforcement (`ttl_hops`)
    - Expiry validation (`expires_at`)
    - Local outbound queue
    """

    def __init__(self, node_id: str, role: NodeRole) -> None:
        self.node_id = node_id
        self.role = role
        self.seen_messages: dict[str, int] = {}
        self.outbound_queue: deque[MeshPacket] = deque()
        self.delivered_to_gateway: list[MeshPacket] = []

    def receive(self, packet: MeshPacket, now_epoch: int) -> ReceiveOutcome:
        """Process an incoming packet according to SOZO mesh protocol rules."""
        try:
            packet.validate()
        except ValueError as exc:
            return ReceiveOutcome(accepted=False, reason=f"INVALID:{exc}")

        if packet.message_id in self.seen_messages:
            return ReceiveOutcome(accepted=False, reason="DUPLICATE")

        if packet.is_expired(now_epoch=now_epoch):
            return ReceiveOutcome(accepted=False, reason="EXPIRED")

        # Mark seen before forwarding/delivering to prevent routing loops
        self.seen_messages[packet.message_id] = now_epoch

        # Gateways terminate the mesh hop and buffer for backend ingestion
        if self.role in (NodeRole.GATEWAY, NodeRole.LORA_BRIDGE):
            self.delivered_to_gateway.append(packet)
            return ReceiveOutcome(accepted=True, reason="ACCEPTED", forwarded_packet=None)

        if packet.ttl_hops <= 0:
            return ReceiveOutcome(accepted=False, reason="TTL_EXHAUSTED")

        forwarded = packet.forwarded_copy()
        self.outbound_queue.append(forwarded)
        return ReceiveOutcome(accepted=True, reason="ACCEPTED", forwarded_packet=forwarded)
