"""Idempotent /relay/ingest service for mesh & Relay Simulator packets."""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from app.api.v1.contracts import MeshPacketV1, RelayIngestResponse


class RelayIngestService:
    """
    Validates, deduplicates, and accepts MeshPacketV1 batches from gateways and
    the Relay Simulator. Planned: back `seen_message_ids` with PostgreSQL
    `emergency_requests.message_id` UNIQUE constraint.
    """

    def __init__(self) -> None:
        self._seen_message_ids: set[UUID] = set()

    def ingest_batch(
        self,
        gateway_id: str,
        packets: list[MeshPacketV1],
        now_epoch: int | None = None,
    ) -> RelayIngestResponse:
        current = now_epoch if now_epoch is not None else int(datetime.now(timezone.utc).timestamp())
        accepted: list[UUID] = []
        duplicates: list[UUID] = []
        rejected: list[dict[str, str]] = []

        for pkt in packets:
            if pkt.message_id in self._seen_message_ids:
                duplicates.append(pkt.message_id)
                continue
            if current >= pkt.expires_at:
                rejected.append({
                    "message_id": str(pkt.message_id),
                    "reason": "PACKET_EXPIRED",
                })
                continue

            self._seen_message_ids.add(pkt.message_id)
            accepted.append(pkt.message_id)

        return RelayIngestResponse(
            gateway_id=gateway_id,
            accepted_ids=accepted,
            duplicate_ids=duplicates,
            rejected=rejected,
        )
