"""SOZO FastAPI Backend Entrypoint (Blueprint Scaffold)."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.contracts import (
    GatewaySyncBatchRequest,
    GatewaySyncBatchResponse,
    RelayIngestRequest,
    RelayIngestResponse,
    RequestStatus,
    SosCreateRequest,
    SosCreateResponse,
)
from app.core.config import settings
from app.services.priority_engine import TriageInput, compute_priority
from app.services.relay_ingest import RelayIngestService

app = FastAPI(
    title="SOZO – Help. Connect. Recover. API",
    version="0.1.0-blueprint",
    description="Offline-first disaster resilience, emergency coordination, and medical logistics API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Restrict via CORS_ORIGINS in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["System"])
async def health_check() -> dict[str, str]:
    """Liveness check for backend and gateway health probes."""
    return {
        "status": "ok",
        "service": "sozo-backend",
        "environment": settings.sozo_env,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.post(f"{settings.sozo_api_prefix}/sos", response_model=SosCreateResponse, status_code=201, tags=["SOS"])
async def create_sos_preview(payload: SosCreateRequest) -> SosCreateResponse:
    """
    Contract & triage preview endpoint.
    Planned: persist to PostgreSQL/PostGIS via SQLAlchemy async session.
    """
    triage_input = TriageInput(
        category=payload.category,
        trauma_severity=payload.medical_info.trauma_severity if payload.medical_info else "NONE",
        headcount=payload.headcount,
        vulnerable_count=payload.medical_info.vulnerable_count if payload.medical_info else 0,
        flood_depth_cm=payload.flood_depth_cm,
        requires_oxygen=payload.medical_info.requires_oxygen if payload.medical_info else False,
        requires_insulin=payload.medical_info.requires_insulin if payload.medical_info else False,
    )
    score, tier = compute_priority(triage_input)
    return SosCreateResponse(
        request_id=uuid4(),
        message_id=payload.message_id,
        status=RequestStatus.PENDING,
        priority_score=score,
        priority_tier=tier,
        synced_at=datetime.now(timezone.utc),
    )


@app.post(f"{settings.sozo_api_prefix}/sync/batch", response_model=GatewaySyncBatchResponse, tags=["Gateway Sync"])
async def sync_batch_preview(payload: GatewaySyncBatchRequest) -> GatewaySyncBatchResponse:
    """
    Idempotent gateway batch sync contract endpoint.
    Planned: deduplicate against emergency_requests.message_id in PostgreSQL.
    """
    accepted = [pkt.message_id for pkt in payload.packets]
    return GatewaySyncBatchResponse(
        gateway_id=payload.gateway_id,
        accepted_ids=accepted,
        duplicate_ids=[],
        rejected=[],
    )


relay_ingest_service = RelayIngestService()


@app.post("/relay/ingest", response_model=RelayIngestResponse, tags=["Relay Ingest"])
@app.post(f"{settings.sozo_api_prefix}/relay/ingest", response_model=RelayIngestResponse, tags=["Relay Ingest"])
async def relay_ingest(payload: RelayIngestRequest) -> RelayIngestResponse:
    """
    Ingest MeshPacket v1 batches from Rescue Gateways, the Relay Simulator, or
    future Arduino/LoRa hardware bridges with idempotent message_id deduplication.
    """
    return relay_ingest_service.ingest_batch(
        gateway_id=payload.gateway_id,
        packets=payload.packets,
    )
