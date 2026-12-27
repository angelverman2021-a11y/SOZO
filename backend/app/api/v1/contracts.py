"""Versioned Pydantic v2 API contracts for SOZO (/api/v1)."""

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class SosCategory(str, Enum):
    MEDICAL = "medical"
    RESCUE = "rescue"
    FOOD_WATER = "food_water"
    SHELTER = "shelter"
    EVACUATION = "evacuation"
    OTHER = "other"


class TraumaSeverity(str, Enum):
    NONE = "NONE"
    MINOR = "MINOR"
    MODERATE = "MODERATE"
    SEVERE = "SEVERE"
    LIFE_THREATENING = "LIFE_THREATENING"


class PriorityTier(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class RequestStatus(str, Enum):
    PENDING = "PENDING"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    DISPATCHED = "DISPATCHED"
    EN_ROUTE = "EN_ROUTE"
    DELIVERED = "DELIVERED"
    RESOLVED = "RESOLVED"
    CANCELLED = "CANCELLED"


class MedicalInfoPayload(BaseModel):
    trauma_severity: TraumaSeverity = TraumaSeverity.NONE
    vulnerable_count: int = Field(default=0, ge=0)
    requires_oxygen: bool = False
    requires_insulin: bool = False
    requires_water_purif: bool = False
    requested_supplies: list[str] = Field(default_factory=list)


class SosCreateRequest(BaseModel):
    message_id: UUID
    category: SosCategory
    description: Optional[str] = Field(default=None, max_length=1000)
    headcount: int = Field(default=1, ge=1, le=500)
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    flood_depth_cm: Optional[int] = Field(default=None, ge=0, le=2000)
    source_channel: str = "online"
    origin_created_at: datetime
    medical_info: Optional[MedicalInfoPayload] = None


class SosCreateResponse(BaseModel):
    request_id: UUID
    message_id: UUID
    status: RequestStatus
    priority_score: float = Field(ge=0.0, le=100.0)
    priority_tier: PriorityTier
    synced_at: datetime


class MeshPacketSyncItem(BaseModel):
    message_id: UUID
    category: SosCategory
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    headcount: int = Field(default=1, ge=1)
    hop_count: int = Field(default=0, ge=0)
    source_channel: str = "ble_mesh"
    origin_created_at: datetime
    payload_encrypted: str
    signature_hex: str


class GatewaySyncBatchRequest(BaseModel):
    gateway_id: str = Field(min_length=3, max_length=64)
    packets: list[MeshPacketSyncItem] = Field(max_length=200)


class GatewaySyncBatchResponse(BaseModel):
    gateway_id: str
    accepted_ids: list[UUID]
    duplicate_ids: list[UUID]
    rejected: list[dict[str, str]]


class DemandForecastRequest(BaseModel):
    camp_id: UUID
    horizon_hours: int = Field(default=24, ge=6, le=168)
    active_sos_in_catchment: int = Field(default=0, ge=0)
    avg_flood_severity: float = Field(default=0.0, ge=0.0, le=1.0)


class MeshPacketType(str, Enum):
    SOS = "SOS"
    ACK = "ACK"
    STATUS_UPDATE = "STATUS_UPDATE"
    FAMILY_PING = "FAMILY_PING"


class UrgencyHint(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class MeshPacketV1(BaseModel):
    """Shared Mesh Packet v1 contract matching `mesh/protocol/packet_schema.json`."""

    version: int = Field(default=1, ge=1, le=1)
    packet_type: MeshPacketType
    message_id: UUID
    origin_device_id: str = Field(min_length=8, max_length=128)
    ttl_hops: int = Field(ge=0, le=16)
    hop_count: int = Field(ge=0, le=16)
    expires_at: int = Field(ge=0)
    origin_created_at: datetime
    urgency_hint: UrgencyHint
    geohash_coarse: str = Field(min_length=4, max_length=8)
    payload_encrypted: str = Field(min_length=1)
    signature_hex: str = Field(min_length=1)


class RelayIngestRequest(BaseModel):
    gateway_id: str = Field(min_length=3, max_length=64)
    packets: list[MeshPacketV1] = Field(max_length=200)


class RelayIngestResponse(BaseModel):
    gateway_id: str
    accepted_ids: list[UUID]
    duplicate_ids: list[UUID]
    rejected: list[dict[str, str]]
