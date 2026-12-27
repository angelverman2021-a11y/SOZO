# 03 — Database Schema & REST API Design

## 1. Entity-Relationship Overview

```mermaid
erDiagram
    USERS ||--o{ EMERGENCY_REQUESTS : reports
    USERS ||--o{ RELIEF_CAMPS : manages
    RELIEF_CAMPS ||--o{ MEDICAL_INVENTORY : stocks
    RELIEF_CAMPS ||--o{ RESCUE_TEAMS : hosts
    EMERGENCY_REQUESTS ||--|| MEDICAL_INFORMATION : details
    EMERGENCY_REQUESTS ||--o{ RESOURCE_DELIVERIES : receives
    EMERGENCY_REQUESTS ||--o{ REQUEST_STATUS_HISTORY : logs
    RELIEF_CAMPS ||--o{ RESOURCE_DELIVERIES : supplies
    RESCUE_TEAMS ||--o{ RESOURCE_DELIVERIES : delivers
```

Authoritative DDL files:
- Central Server: [`database/migrations/001_initial_schema.sql`](../database/migrations/001_initial_schema.sql)
- Mobile Offline Store: [`database/sqlite/local_schema.sql`](../database/sqlite/local_schema.sql)

---

## 2. REST API Endpoints (`/api/v1`)

### 2.1 SOS Submission & Retrieval
| Method | Endpoint | Description | Auth Role |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/sos` | Submit a single SOS request (online) | `citizen`, `volunteer` |
| `GET` | `/api/v1/sos` | List prioritized SOS requests (filterable by status, tier, bbox) | `rescue_team`, `command_admin` |
| `GET` | `/api/v1/sos/{request_id}` | Retrieve full SOS details, medical info, and history | `rescue_team`, `command_admin`, `citizen` (owner) |
| `PATCH` | `/api/v1/sos/{request_id}/status` | Update SOS status & write `request_status_history` | `rescue_team`, `camp_manager`, `command_admin` |
| `GET` | `/api/v1/family/status` | Query sanitized Family Reconnect status by `message_id` or token | `citizen`, `volunteer` |

### 2.2 Gateway & Offline-to-Online Synchronization
| Method | Endpoint | Description | Auth Role |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/v1/sync/batch` | Idempotent batch upload of mesh-relayed SOS packets | `gateway`, `volunteer` |
| `POST` | `/relay/ingest` | Ingest `MeshPacketV1` (`packet_schema.json`) batches from Relay Simulator / Gateways | `gateway`, `simulator` |
| `GET` | `/api/v1/sync/ack` | Pull pending downlink ACK / status updates for mesh broadcast | `gateway`, `volunteer` |

### 2.3 Medical Inventory, Resource Matching & AI Forecasting
| Method | Endpoint | Description | Auth Role |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/inventory` | List camp medical inventory & low-stock flags | `camp_manager`, `command_admin` |
| `PATCH` | `/api/v1/inventory/{camp_id}` | Update stock quantities (restock or consumption) | `camp_manager`, `command_admin` |
| `POST` | `/api/v1/matching/allocate` | Match an SOS request to nearest stocked camp & available team | `command_admin` |
| `POST` | `/api/v1/forecast/demand` | Run Random Forest medicine demand forecast & shortage check | `camp_manager`, `command_admin` |

### 2.4 GIS & Safe Routing
| Method | Endpoint | Description | Auth Role |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/gis/overlay` | Return GeoJSON for SOS pins, camps, flood zones, blocked roads | `rescue_team`, `command_admin` |
| `POST` | `/api/v1/routing/safe-path` | Compute flood-aware & obstruction-aware route + ETA | `rescue_team`, `command_admin` |

---

## 3. Example Request & Response Formats

### 3.1 Submit SOS (`POST /api/v1/sos`)
**Request:**
```json
{
  "message_id": "0193f1a2-7c40-7b12-9e1a-44b89c100001",
  "category": "medical",
  "description": "2 adults trapped on second floor, diabetic patient needs insulin.",
  "headcount": 2,
  "latitude": 26.1445,
  "longitude": 91.7362,
  "flood_depth_cm": 120,
  "source_channel": "online",
  "origin_created_at": "2026-12-19T16:30:00Z",
  "medical_info": {
    "trauma_severity": "MODERATE",
    "vulnerable_count": 1,
    "requires_oxygen": false,
    "requires_insulin": true,
    "requires_water_purif": true,
    "requested_supplies": ["insulin", "ors", "water_purification"]
  }
}
```

**Response (`201 Created`):**
```json
{
  "request_id": "8a4f2c10-9b3d-4e12-8a11-1234567890ab",
  "message_id": "0193f1a2-7c40-7b12-9e1a-44b89c100001",
  "status": "PENDING",
  "priority_score": 84.5,
  "priority_tier": "CRITICAL",
  "synced_at": "2026-12-19T16:30:02Z"
}
```

### 3.2 Batch Mesh Sync (`POST /api/v1/sync/batch`)
**Request:**
```json
{
  "gateway_id": "gw-camp-north-01",
  "packets": [
    {
      "message_id": "0193f1a2-88aa-7c01-b234-990011223344",
      "category": "rescue",
      "latitude": 26.1510,
      "longitude": 91.7410,
      "headcount": 4,
      "hop_count": 3,
      "source_channel": "ble_mesh",
      "origin_created_at": "2026-12-19T16:12:00Z",
      "payload_encrypted": "base64_ciphertext...",
      "signature_hex": "ed25519_sig..."
    }
  ]
}
```

**Response (`200 OK`):**
```json
{
  "gateway_id": "gw-camp-north-01",
  "accepted_ids": ["0193f1a2-88aa-7c01-b234-990011223344"],
  "duplicate_ids": [],
  "rejected": []
}
```

### 3.3 Resource Matching (`POST /api/v1/matching/allocate`)
**Request:**
```json
{
  "request_id": "8a4f2c10-9b3d-4e12-8a11-1234567890ab",
  "max_radius_km": 15.0
}
```

**Response (`200 OK`):**
```json
{
  "request_id": "8a4f2c10-9b3d-4e12-8a11-1234567890ab",
  "matched_camp": {
    "camp_id": "c1100000-0000-0000-0000-000000000002",
    "name": "Guwahati North Relief Hub",
    "distance_km": 3.4
  },
  "matched_team": {
    "team_id": "t2200000-0000-0000-0000-000000000005",
    "team_code": "RT-WATER-05",
    "eta_minutes": 18
  },
  "allocated_items": [
    {"item_code": "INSULIN_10ML", "quantity": 2},
    {"item_code": "ORS_PACK", "quantity": 10}
  ]
}
```

### 3.4 AI Medicine Demand Forecast (`POST /api/v1/forecast/demand`)
**Request:**
```json
{
  "camp_id": "c1100000-0000-0000-0000-000000000002",
  "horizon_hours": 24,
  "active_sos_in_catchment": 42,
  "avg_flood_severity": 0.78
}
```

**Response (`200 OK`):**
```json
{
  "camp_id": "c1100000-0000-0000-0000-000000000002",
  "horizon_hours": 24,
  "model_version": "rf-demand-v1.0",
  "forecasts": [
    {
      "item_code": "ORS_PACK",
      "predicted_demand": 185,
      "current_stock": 120,
      "shortage_risk": "HIGH",
      "recommended_restock": 102
    }
  ],
  "redistribution_suggestions": [
    {
      "from_camp_id": "c1100000-0000-0000-0000-000000000009",
      "to_camp_id": "c1100000-0000-0000-0000-000000000002",
      "item_code": "ORS_PACK",
      "transfer_quantity": 80
    }
  ]
}
```
