"""Data models and shared packet schema validation for the SOZO Relay Simulator."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import UUID


VALID_PACKET_TYPES = {"SOS", "ACK", "STATUS_UPDATE", "FAMILY_PING"}
VALID_URGENCY_HINTS = {"CRITICAL", "HIGH", "MEDIUM", "LOW"}


class NodeRole(str, Enum):
    CITIZEN = "citizen"
    RELAY = "relay"
    GATEWAY = "gateway"
    LORA_BRIDGE = "lora_bridge"


@dataclass
class MeshPacket:
    """
    In-memory representation of SOZO Mesh Packet v1.
    Matches `mesh/protocol/packet_schema.json` 1-to-1.
    """

    version: int
    packet_type: str
    message_id: str
    origin_device_id: str
    ttl_hops: int
    hop_count: int
    expires_at: int
    origin_created_at: str
    urgency_hint: str
    geohash_coarse: str
    payload_encrypted: str
    signature_hex: str

    def validate(self) -> None:
        """Validate packet fields against SOZO Mesh Packet v1 constraints."""
        if self.version != 1:
            raise ValueError(f"Unsupported packet version: {self.version}")
        if self.packet_type not in VALID_PACKET_TYPES:
            raise ValueError(f"Invalid packet_type: {self.packet_type}")
        UUID(self.message_id)  # Raises ValueError if invalid UUID
        if not (8 <= len(self.origin_device_id) <= 128):
            raise ValueError("origin_device_id length must be between 8 and 128")
        if not (0 <= self.ttl_hops <= 16):
            raise ValueError("ttl_hops must be between 0 and 16")
        if not (0 <= self.hop_count <= 16):
            raise ValueError("hop_count must be between 0 and 16")
        if self.urgency_hint not in VALID_URGENCY_HINTS:
            raise ValueError(f"Invalid urgency_hint: {self.urgency_hint}")
        if not (4 <= len(self.geohash_coarse) <= 8):
            raise ValueError("geohash_coarse length must be between 4 and 8")
        if not self.payload_encrypted or not self.signature_hex:
            raise ValueError("payload_encrypted and signature_hex are required")

    def is_expired(self, now_epoch: int | None = None) -> bool:
        """Return True if packet has passed its expires_at timestamp."""
        current = now_epoch if now_epoch is not None else int(datetime.now(timezone.utc).timestamp())
        return current >= self.expires_at

    def forwarded_copy(self) -> MeshPacket:
        """Return a new packet instance with decremented ttl_hops and incremented hop_count."""
        if self.ttl_hops <= 0:
            raise ValueError("Cannot forward packet with ttl_hops <= 0")
        return MeshPacket(
            version=self.version,
            packet_type=self.packet_type,
            message_id=self.message_id,
            origin_device_id=self.origin_device_id,
            ttl_hops=self.ttl_hops - 1,
            hop_count=self.hop_count + 1,
            expires_at=self.expires_at,
            origin_created_at=self.origin_created_at,
            urgency_hint=self.urgency_hint,
            geohash_coarse=self.geohash_coarse,
            payload_encrypted=self.payload_encrypted,
            signature_hex=self.signature_hex,
        )

    def to_dict(self) -> dict[str, Any]:
        """Serialize to JSON-compatible dict matching packet_schema.json."""
        return {
            "version": self.version,
            "packet_type": self.packet_type,
            "message_id": self.message_id,
            "origin_device_id": self.origin_device_id,
            "ttl_hops": self.ttl_hops,
            "hop_count": self.hop_count,
            "expires_at": self.expires_at,
            "origin_created_at": self.origin_created_at,
            "urgency_hint": self.urgency_hint,
            "geohash_coarse": self.geohash_coarse,
            "payload_encrypted": self.payload_encrypted,
            "signature_hex": self.signature_hex,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MeshPacket:
        """Construct and validate MeshPacket from a dict."""
        pkt = cls(
            version=int(data["version"]),
            packet_type=str(data["packet_type"]),
            message_id=str(data["message_id"]),
            origin_device_id=str(data["origin_device_id"]),
            ttl_hops=int(data["ttl_hops"]),
            hop_count=int(data["hop_count"]),
            expires_at=int(data["expires_at"]),
            origin_created_at=str(data["origin_created_at"]),
            urgency_hint=str(data["urgency_hint"]),
            geohash_coarse=str(data["geohash_coarse"]),
            payload_encrypted=str(data["payload_encrypted"]),
            signature_hex=str(data["signature_hex"]),
        )
        pkt.validate()
        return pkt


@dataclass(frozen=True)
class LinkConfig:
    """Directed or bidirectional link characteristics between two nodes."""

    target_node_id: str
    latency_ms: int = 50
    packet_loss_rate: float = 0.0
    channel: str = "ble_mesh"  # ble_mesh | wifi_direct | lora_serial

    def __post_init__(self) -> None:
        if self.latency_ms < 0:
            raise ValueError("latency_ms must be >= 0")
        if not (0.0 <= self.packet_loss_rate <= 1.0):
            raise ValueError("packet_loss_rate must be between 0.0 and 1.0")


@dataclass
class SimulationMetrics:
    """Aggregated telemetry from a Relay Simulator run."""

    packets_injected: int = 0
    transmissions_attempted: int = 0
    packets_dropped_loss: int = 0
    packets_dropped_ttl: int = 0
    packets_dropped_expired: int = 0
    duplicates_suppressed: int = 0
    gateway_deliveries: int = 0
    ingest_accepted: int = 0
    ingest_duplicates: int = 0
    max_hop_observed: int = 0
    total_latency_ms: int = 0
    delivery_paths: dict[str, list[str]] = field(default_factory=dict)
