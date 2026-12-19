-- =============================================================================
-- SOZO – Help. Connect. Recover.
-- Initial PostgreSQL + PostGIS Schema (Migration 001)
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- -----------------------------------------------------------------------------
-- 1. Users (Citizens, Volunteers, Camp Managers, Rescue Teams, Command Admins)
-- -----------------------------------------------------------------------------
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    role            VARCHAR(32) NOT NULL CHECK (role IN ('citizen', 'volunteer', 'camp_manager', 'rescue_team', 'command_admin')),
    full_name       VARCHAR(160) NOT NULL,
    phone_hash      VARCHAR(128) UNIQUE,
    public_key_hex  VARCHAR(128),
    device_id       VARCHAR(128),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 2. Relief Camps (Geospatial hubs holding medical inventory & shelter)
-- -----------------------------------------------------------------------------
CREATE TABLE relief_camps (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(160) NOT NULL,
    camp_type           VARCHAR(48) NOT NULL CHECK (camp_type IN ('medical_camp', 'shelter', 'supply_depot', 'field_hospital')),
    location            GEOGRAPHY(POINT, 4326) NOT NULL,
    capacity_people     INTEGER NOT NULL DEFAULT 0 CHECK (capacity_people >= 0),
    current_occupancy   INTEGER NOT NULL DEFAULT 0 CHECK (current_occupancy >= 0),
    manager_user_id     UUID REFERENCES users(id) ON DELETE SET NULL,
    is_operational      BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_relief_camps_location ON relief_camps USING GIST (location);

-- -----------------------------------------------------------------------------
-- 3. Rescue Teams (Mobile response units with live/last-known coordinates)
-- -----------------------------------------------------------------------------
CREATE TABLE rescue_teams (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    team_code           VARCHAR(32) NOT NULL UNIQUE,
    name                VARCHAR(160) NOT NULL,
    specialization      VARCHAR(64) NOT NULL CHECK (specialization IN ('water_rescue', 'medical_triage', 'supply_delivery', 'evacuation')),
    status              VARCHAR(32) NOT NULL DEFAULT 'AVAILABLE' CHECK (status IN ('AVAILABLE', 'DISPATCHED', 'EN_ROUTE', 'ON_SITE', 'OFFLINE')),
    current_location    GEOGRAPHY(POINT, 4326),
    assigned_camp_id    UUID REFERENCES relief_camps(id) ON DELETE SET NULL,
    capacity_patients   INTEGER NOT NULL DEFAULT 4,
    last_ping_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_rescue_teams_location ON rescue_teams USING GIST (current_location);

-- -----------------------------------------------------------------------------
-- 4. Emergency Requests (Core SOS records with idempotent mesh message_id)
-- -----------------------------------------------------------------------------
CREATE TABLE emergency_requests (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id          UUID NOT NULL UNIQUE, -- Globally unique UUIDv7 from origin device
    reporter_user_id    UUID REFERENCES users(id) ON DELETE SET NULL,
    category            VARCHAR(48) NOT NULL CHECK (category IN ('medical', 'rescue', 'food_water', 'shelter', 'evacuation', 'other')),
    description         TEXT,
    headcount           INTEGER NOT NULL DEFAULT 1 CHECK (headcount >= 1),
    location            GEOGRAPHY(POINT, 4326) NOT NULL,
    accuracy_meters     REAL,
    flood_depth_cm      INTEGER CHECK (flood_depth_cm >= 0),
    priority_score      REAL NOT NULL DEFAULT 0.0 CHECK (priority_score >= 0.0 AND priority_score <= 100.0),
    priority_tier       VARCHAR(16) NOT NULL DEFAULT 'MEDIUM' CHECK (priority_tier IN ('CRITICAL', 'HIGH', 'MEDIUM', 'LOW')),
    status              VARCHAR(32) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'ACKNOWLEDGED', 'DISPATCHED', 'EN_ROUTE', 'DELIVERED', 'RESOLVED', 'CANCELLED')),
    assigned_team_id    UUID REFERENCES rescue_teams(id) ON DELETE SET NULL,
    source_channel      VARCHAR(32) NOT NULL DEFAULT 'online' CHECK (source_channel IN ('online', 'ble_mesh', 'wifi_direct', 'lora_gateway', 'sms_portal')),
    hop_count           INTEGER NOT NULL DEFAULT 0 CHECK (hop_count >= 0),
    origin_created_at   TIMESTAMPTZ NOT NULL,
    synced_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_emergency_requests_location ON emergency_requests USING GIST (location);
CREATE INDEX idx_emergency_requests_priority ON emergency_requests (status, priority_score DESC);

-- -----------------------------------------------------------------------------
-- 5. Medical Information (Non-diagnostic triage context linked to an SOS)
-- -----------------------------------------------------------------------------
CREATE TABLE medical_information (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id              UUID NOT NULL UNIQUE REFERENCES emergency_requests(id) ON DELETE CASCADE,
    trauma_severity         VARCHAR(24) NOT NULL DEFAULT 'NONE' CHECK (trauma_severity IN ('NONE', 'MINOR', 'MODERATE', 'SEVERE', 'LIFE_THREATENING')),
    vulnerable_count        INTEGER NOT NULL DEFAULT 0 CHECK (vulnerable_count >= 0), -- elderly, infants, pregnant
    requires_oxygen         BOOLEAN NOT NULL DEFAULT FALSE,
    requires_insulin        BOOLEAN NOT NULL DEFAULT FALSE,
    requires_water_purif    BOOLEAN NOT NULL DEFAULT FALSE,
    requested_supplies_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    notes_encrypted_b64     TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 6. Medical Inventory (Stock levels per Relief Camp)
-- -----------------------------------------------------------------------------
CREATE TABLE medical_inventory (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    camp_id             UUID NOT NULL REFERENCES relief_camps(id) ON DELETE CASCADE,
    item_code           VARCHAR(64) NOT NULL,
    item_name           VARCHAR(160) NOT NULL,
    category            VARCHAR(48) NOT NULL CHECK (category IN ('ors', 'antibiotics', 'first_aid', 'insulin', 'oxygen', 'water_purification', 'antiseptic', 'other')),
    quantity_available  INTEGER NOT NULL DEFAULT 0 CHECK (quantity_available >= 0),
    reorder_threshold   INTEGER NOT NULL DEFAULT 10 CHECK (reorder_threshold >= 0),
    unit                VARCHAR(32) NOT NULL DEFAULT 'units',
    expires_at          DATE,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (camp_id, item_code)
);

-- -----------------------------------------------------------------------------
-- 7. Resource Deliveries (Dispatch & supply fulfillment tracking)
-- -----------------------------------------------------------------------------
CREATE TABLE resource_deliveries (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id          UUID NOT NULL REFERENCES emergency_requests(id) ON DELETE CASCADE,
    source_camp_id      UUID NOT NULL REFERENCES relief_camps(id) ON DELETE RESTRICT,
    rescue_team_id      UUID REFERENCES rescue_teams(id) ON DELETE SET NULL,
    items_manifest      JSONB NOT NULL DEFAULT '[]'::jsonb,
    delivery_status     VARCHAR(32) NOT NULL DEFAULT 'ALLOCATED' CHECK (delivery_status IN ('ALLOCATED', 'IN_TRANSIT', 'DELIVERED', 'FAILED')),
    eta_minutes         INTEGER,
    dispatched_at       TIMESTAMPTZ,
    delivered_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- -----------------------------------------------------------------------------
-- 8. Message Queue (Gateway sync & return-path mesh downlink queue)
-- -----------------------------------------------------------------------------
CREATE TABLE message_queue (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    message_id          UUID NOT NULL UNIQUE,
    direction           VARCHAR(16) NOT NULL CHECK (direction IN ('UPLINK', 'DOWNLINK')),
    packet_type         VARCHAR(24) NOT NULL CHECK (packet_type IN ('SOS', 'ACK', 'STATUS_UPDATE', 'FAMILY_PING')),
    target_device_id    VARCHAR(128),
    payload_json        JSONB NOT NULL,
    ttl_hops            INTEGER NOT NULL DEFAULT 8 CHECK (ttl_hops >= 0),
    retry_count         INTEGER NOT NULL DEFAULT 0 CHECK (retry_count >= 0),
    status              VARCHAR(24) NOT NULL DEFAULT 'QUEUED' CHECK (status IN ('QUEUED', 'SENT', 'ACKED', 'EXPIRED', 'FAILED')),
    expires_at          TIMESTAMPTZ NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_message_queue_pending ON message_queue (direction, status, expires_at);

-- -----------------------------------------------------------------------------
-- 9. Request Status History (Immutable audit log of SOS state transitions)
-- -----------------------------------------------------------------------------
CREATE TABLE request_status_history (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id          UUID NOT NULL REFERENCES emergency_requests(id) ON DELETE CASCADE,
    previous_status     VARCHAR(32),
    new_status          VARCHAR(32) NOT NULL,
    changed_by_user_id  UUID REFERENCES users(id) ON DELETE SET NULL,
    channel             VARCHAR(32) NOT NULL DEFAULT 'dashboard',
    notes               TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_status_history_request ON request_status_history (request_id, created_at DESC);
