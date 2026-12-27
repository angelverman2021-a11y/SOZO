"""Gateway transport adapters for FastAPI /relay/ingest and future Arduino/LoRa bridges."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from abc import ABC, abstractmethod
from typing import Any, Callable

from relay_simulator.models import MeshPacket


class GatewayTransport(ABC):
    """Abstract transport interface for forwarding gateway-collected packets."""

    @abstractmethod
    def ingest_batch(self, gateway_id: str, packets: list[MeshPacket]) -> dict[str, Any]:
        """Forward a batch of MeshPackets to the backend or hardware bridge."""


class HttpRelayIngestTransport(GatewayTransport):
    """
    Posts MeshPacket v1 batches to the SOZO FastAPI `/relay/ingest` endpoint.
    Uses Python stdlib `urllib.request` to avoid extra dependencies.
    """

    def __init__(self, endpoint_url: str = "http://localhost:8000/relay/ingest", timeout_sec: float = 5.0) -> None:
        self.endpoint_url = endpoint_url
        self.timeout_sec = timeout_sec

    def ingest_batch(self, gateway_id: str, packets: list[MeshPacket]) -> dict[str, Any]:
        body = json.dumps({
            "gateway_id": gateway_id,
            "packets": [pkt.to_dict() for pkt in packets],
        }).encode("utf-8")

        req = urllib.request.Request(
            self.endpoint_url,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"/relay/ingest HTTP {exc.code}: {detail}") from exc


class InProcessRelayIngestTransport(GatewayTransport):
    """Adapter for testing `/relay/ingest` directly in-process without a live TCP socket."""

    def __init__(self, handler: Callable[[dict[str, Any]], dict[str, Any]]) -> None:
        self._handler = handler

    def ingest_batch(self, gateway_id: str, packets: list[MeshPacket]) -> dict[str, Any]:
        payload = {
            "gateway_id": gateway_id,
            "packets": [pkt.to_dict() for pkt in packets],
        }
        return self._handler(payload)


class HardwareBridgeTransport(GatewayTransport):
    """
    Serial/UART framing adapter stub for future Arduino / LoRa hardware gateways.
    Encodes each MeshPacket as newline-delimited JSON (NDJSON) frames ready for
    serial transmission (`SOZO_FRAME_V1:<json>\\n`).
    """

    def __init__(self, port: str = "/dev/ttyUSB0", baud_rate: int = 115200) -> None:
        self.port = port
        self.baud_rate = baud_rate
        self.framed_buffer: list[bytes] = []

    @staticmethod
    def encode_serial_frame(packet: MeshPacket) -> bytes:
        return f"SOZO_FRAME_V1:{json.dumps(packet.to_dict(), separators=(',', ':'))}\n".encode("utf-8")

    def ingest_batch(self, gateway_id: str, packets: list[MeshPacket]) -> dict[str, Any]:
        accepted_ids: list[str] = []
        for pkt in packets:
            self.framed_buffer.append(self.encode_serial_frame(pkt))
            accepted_ids.append(pkt.message_id)
        return {
            "gateway_id": gateway_id,
            "port": self.port,
            "accepted_ids": accepted_ids,
            "duplicate_ids": [],
            "rejected": [],
        }
