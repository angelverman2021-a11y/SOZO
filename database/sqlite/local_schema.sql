-- =============================================================================
-- SOZO – Help. Connect. Recover.
-- Local SQLite Schema for Flutter Mobile App & Relay Nodes
-- =============================================================================

PRAGMA foreign_keys = ON;

-- Outbound & Relay SOS Queue (Store-and-Forward)
CREATE TABLE IF NOT EXISTS sos_queue (
    message_id          TEXT PRIMARY KEY,          -- UUIDv7
    origin_device_id    TEXT NOT NULL,
    category            TEXT NOT NULL,
    latitude            REAL NOT NULL,
    longitude           REAL NOT NULL,
    headcount           INTEGER NOT NULL DEFAULT 1,
    urgency_hint        TEXT NOT NULL DEFAULT 'HIGH',
    payload_encrypted   TEXT NOT NULL,             -- Base64 AES-256-GCM ciphertext
    signature_hex       TEXT NOT NULL,             -- Ed25519 signature
    ttl_hops            INTEGER NOT NULL DEFAULT 8,
    hop_count           INTEGER NOT NULL DEFAULT 0,
    sync_status         TEXT NOT NULL DEFAULT 'QUEUED' CHECK (sync_status IN ('QUEUED', 'RELAYED', 'SYNCED', 'ACKED', 'EXPIRED')),
    retry_count         INTEGER NOT NULL DEFAULT 0,
    next_retry_at       INTEGER NOT NULL,          -- Unix epoch seconds
    expires_at          INTEGER NOT NULL,          -- Unix epoch seconds
    created_at          INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sos_queue_sync ON sos_queue (sync_status, next_retry_at);

-- Deduplication Cache (Prevents relay loops)
CREATE TABLE IF NOT EXISTS seen_messages (
    message_id          TEXT PRIMARY KEY,
    first_seen_at       INTEGER NOT NULL,
    expires_at          INTEGER NOT NULL
);

-- Local Request Status & Family Reconnect Cache
CREATE TABLE IF NOT EXISTS request_status_cache (
    message_id          TEXT PRIMARY KEY,
    current_status      TEXT NOT NULL,
    assigned_team_code  TEXT,
    eta_minutes         INTEGER,
    last_message        TEXT,
    updated_at          INTEGER NOT NULL
);
