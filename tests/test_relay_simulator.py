"""Unit and integration tests for the independent SOZO Relay Simulator."""

from __future__ import annotations

import json
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from relay_simulator import (
    HardwareBridgeTransport,
    HttpRelayIngestTransport,
    InProcessRelayIngestTransport,
    MeshPacket,
    NetworkTopology,
    NodeRole,
    RelayNode,
    RelaySimulatorEngine,
    build_linear_topology,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKET_SCHEMA_PATH = REPO_ROOT / "mesh" / "protocol" / "packet_schema.json"


def make_packet(
    ttl_hops: int = 8,
    expires_at: int = 1_700_010_000,
    packet_type: str = "SOS",
    urgency_hint: str = "CRITICAL",
) -> MeshPacket:
    return MeshPacket(
        version=1,
        packet_type=packet_type,
        message_id=str(uuid4()),
        origin_device_id="device-citizen-001",
        ttl_hops=ttl_hops,
        hop_count=0,
        expires_at=expires_at,
        origin_created_at="2026-12-27T10:00:00Z",
        urgency_hint=urgency_hint,
        geohash_coarse="wh0q9",
        payload_encrypted="ZW5jcnlwdGVkLXNvcy1wYXlsb2Fk",
        signature_hex="ab" * 32,
    )


class TestRelaySimulator(unittest.TestCase):
    def test_packet_matches_shared_schema_keys(self) -> None:
        schema = json.loads(PACKET_SCHEMA_PATH.read_text(encoding="utf-8"))
        pkt = make_packet()
        pkt.validate()
        self.assertEqual(set(pkt.to_dict().keys()), set(schema["required"]))

    def test_multi_hop_linear_delivery_and_latency(self) -> None:
        topo = build_linear_topology(
            ["citizen-1", "relay-1", "relay-2", "gateway-1"],
            latency_ms=50,
            packet_loss_rate=0.0,
        )
        seen_by_ingest: set[str] = set()

        def mock_ingest(payload: dict) -> dict:
            accepted, dupes = [], []
            for p in payload["packets"]:
                mid = p["message_id"]
                if mid in seen_by_ingest:
                    dupes.append(mid)
                else:
                    seen_by_ingest.add(mid)
                    accepted.append(mid)
            return {"gateway_id": payload["gateway_id"], "accepted_ids": accepted, "duplicate_ids": dupes, "rejected": []}

        engine = RelaySimulatorEngine(
            topology=topo,
            seed=42,
            start_epoch=1_700_000_000,
            transport=InProcessRelayIngestTransport(mock_ingest),
        )
        pkt = make_packet(ttl_hops=5)
        engine.inject_packet("citizen-1", pkt)
        metrics = engine.run()

        self.assertEqual(metrics.gateway_deliveries, 1)
        self.assertEqual(metrics.ingest_accepted, 1)
        self.assertEqual(metrics.ingest_duplicates, 0)
        self.assertEqual(metrics.max_hop_observed, 3)
        self.assertEqual(metrics.total_latency_ms, 150)  # 3 hops * 50 ms
        self.assertEqual(
            metrics.delivery_paths[pkt.message_id],
            ["citizen-1", "relay-1", "relay-2", "gateway-1"],
        )

    def test_mesh_cycle_duplicate_prevention(self) -> None:
        topo = NetworkTopology()
        topo.add_node("citizen-1", NodeRole.CITIZEN)
        topo.add_node("relay-a", NodeRole.RELAY)
        topo.add_node("relay-b", NodeRole.RELAY)
        topo.add_node("gateway-1", NodeRole.GATEWAY)

        topo.add_link("citizen-1", "relay-a", latency_ms=20)
        topo.add_link("citizen-1", "relay-b", latency_ms=30)
        topo.add_link("relay-a", "relay-b", latency_ms=10)
        topo.add_link("relay-a", "gateway-1", latency_ms=25)
        topo.add_link("relay-b", "gateway-1", latency_ms=25)

        engine = RelaySimulatorEngine(topology=topo, seed=7, start_epoch=1_700_000_000)
        engine.inject_packet("citizen-1", make_packet(ttl_hops=6))
        metrics = engine.run()

        self.assertEqual(metrics.gateway_deliveries, 1)
        self.assertGreater(metrics.duplicates_suppressed, 0)

    def test_ttl_hop_limit_stops_forwarding(self) -> None:
        topo = build_linear_topology(["citizen-1", "relay-1", "relay-2", "gateway-1"], latency_ms=20)
        engine = RelaySimulatorEngine(topology=topo, start_epoch=1_700_000_000)
        engine.inject_packet("citizen-1", make_packet(ttl_hops=1))
        metrics = engine.run()

        self.assertEqual(metrics.gateway_deliveries, 0)
        self.assertEqual(metrics.packets_dropped_ttl, 1)

    def test_expired_packet_is_dropped(self) -> None:
        topo = build_linear_topology(["citizen-1", "gateway-1"])
        engine = RelaySimulatorEngine(topology=topo, start_epoch=1_700_000_000)
        engine.inject_packet("citizen-1", make_packet(expires_at=1_699_999_999))
        metrics = engine.run()

        self.assertEqual(metrics.gateway_deliveries, 0)
        self.assertEqual(metrics.packets_dropped_expired, 1)

    def test_packet_loss_drops_transmission(self) -> None:
        topo = build_linear_topology(["citizen-1", "relay-1", "gateway-1"], packet_loss_rate=1.0)
        engine = RelaySimulatorEngine(topology=topo, seed=1, start_epoch=1_700_000_000)
        engine.inject_packet("citizen-1", make_packet(ttl_hops=4))
        metrics = engine.run()

        self.assertEqual(metrics.gateway_deliveries, 0)
        self.assertGreaterEqual(metrics.packets_dropped_loss, 1)

    def test_http_relay_ingest_transport(self) -> None:
        captured: list[tuple[str, str, dict]] = []

        class _FakeResponse:
            def __init__(self, payload: bytes) -> None:
                self._buf = BytesIO(payload)

            def read(self) -> bytes:
                return self._buf.read()

            def __enter__(self) -> "_FakeResponse":
                return self

            def __exit__(self, *args: object) -> None:
                return None

        def fake_urlopen(req, timeout: float = 5.0):  # type: ignore[no-untyped-def]
            body = json.loads(req.data.decode("utf-8"))
            captured.append((req.full_url, req.get_method(), body))
            resp = json.dumps({
                "gateway_id": body["gateway_id"],
                "accepted_ids": [p["message_id"] for p in body["packets"]],
                "duplicate_ids": [],
                "rejected": [],
            }).encode("utf-8")
            return _FakeResponse(resp)

        topo = build_linear_topology(["citizen-1", "gateway-1"], latency_ms=10)
        transport = HttpRelayIngestTransport("http://localhost:8000/relay/ingest")
        engine = RelaySimulatorEngine(topology=topo, start_epoch=1_700_000_000, transport=transport)
        pkt = make_packet()
        engine.inject_packet("citizen-1", pkt)

        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            metrics = engine.run()

        self.assertEqual(len(captured), 1)
        url, method, body = captured[0]
        self.assertEqual(url, "http://localhost:8000/relay/ingest")
        self.assertEqual(method, "POST")
        self.assertEqual(body["gateway_id"], "gateway-1")
        self.assertEqual(body["packets"][0]["message_id"], pkt.message_id)
        self.assertEqual(metrics.ingest_accepted, 1)

    def test_hardware_bridge_serial_framing(self) -> None:
        topo = build_linear_topology(["citizen-1", "gateway-1"], latency_ms=10)
        bridge = HardwareBridgeTransport(port="/dev/ttyUSB0", baud_rate=115200)
        engine = RelaySimulatorEngine(topology=topo, start_epoch=1_700_000_000, transport=bridge)
        pkt = make_packet()
        engine.inject_packet("citizen-1", pkt)
        metrics = engine.run()

        self.assertEqual(metrics.ingest_accepted, 1)
        self.assertEqual(len(bridge.framed_buffer), 1)
        frame = bridge.framed_buffer[0].decode("utf-8")
        self.assertTrue(frame.startswith("SOZO_FRAME_V1:"))
        self.assertTrue(frame.endswith("\n"))
        decoded = json.loads(frame[len("SOZO_FRAME_V1:") :].strip())
        self.assertEqual(decoded["message_id"], pkt.message_id)

    def test_invalid_packet_and_node_queueing_hop_count(self) -> None:
        relay = RelayNode("relay-q-1", NodeRole.RELAY)
        bad_pkt = make_packet(ttl_hops=20)  # Exceeds max 16
        bad_outcome = relay.receive(bad_pkt, now_epoch=1_700_000_000)
        self.assertFalse(bad_outcome.accepted)
        self.assertTrue(bad_outcome.reason.startswith("INVALID:"))
        self.assertEqual(len(relay.outbound_queue), 0)

        good_pkt = make_packet(ttl_hops=4)
        good_outcome = relay.receive(good_pkt, now_epoch=1_700_000_000)
        self.assertTrue(good_outcome.accepted)
        self.assertEqual(len(relay.outbound_queue), 1)
        queued = relay.outbound_queue[0]
        self.assertEqual(queued.ttl_hops, 3)
        self.assertEqual(queued.hop_count, 1)


if __name__ == "__main__":
    unittest.main()
