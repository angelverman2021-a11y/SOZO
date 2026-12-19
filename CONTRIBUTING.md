# SOZO Engineering & Development Standards

This document defines the technical standards, repository conventions, and quality gates required across all SOZO modules.

---

## 1. Modular Architecture & Boundaries

- **Strict Module Isolation**: Each top-level directory (`mobile/`, `mesh/`, `backend/`, `ai/`, `dashboard/`, `integration/`, `database/`) owns a single domain responsibility.
- **Contract-First Integration**: Modules communicate only through versioned REST API contracts (`backend/app/api/v1/contracts.py`), SQL schemas (`database/migrations/`), or mesh packet schemas (`mesh/protocol/packet_schema.json`).
- **No Cross-Layer Leakage**:
  - `mobile/` must never embed direct database credentials or business-critical triage weights that cannot be overridden by the backend.
  - `ai/` must never perform medical diagnosis or prescription; it outputs **logistics demand forecasts and inventory redistribution recommendations only**.
  - `dashboard/` consumes backend APIs and GeoJSON overlays; it does not compute authoritative triage scores client-side.

---

## 2. Clean Code Practices

- **Python (`backend/`, `ai/`, `integration/`)**:
  - Python 3.11+, strict type hints (`mypy`), formatting and linting via `ruff`.
  - Small, single-purpose functions with early returns and explicit error handling.
  - Docstrings on all public classes, functions, and service interfaces.
- **Dart / Flutter (`mobile/`)**:
  - Effective Dart conventions, `flutter analyze` zero warnings, feature-first folder structure.
  - Repository pattern separating SQLite local persistence from UI state management.
- **JavaScript / GIS (`dashboard/`)**:
  - Modular ES6+ scripts, clear separation between Leaflet map layers, API client, and UI state.

---

## 3. Git Branch Workflow

- `main`: Protected branch. Only tested, reviewed, release-ready code.
- `develop`: Integration branch for completed features across modules.
- `feature/<module>-<short-description>`: Short-lived feature branches (e.g., `feature/mesh-ble-dedup`, `feature/ai-rf-pipeline`).
- `fix/<module>-<issue>`: Targeted bug fixes.
- **Commit Convention**: Conventional Commits (`feat(mesh): ...`, `fix(backend): ...`, `docs(architecture): ...`, `test(ai): ...`).

---

## 4. Environment Configuration

- All configuration is injected via environment variables (see `.env.example`).
- Hardcoded secrets, API keys, database passwords, or environment-specific URLs are prohibited.
- Offline-critical defaults (e.g., `MESH_DEFAULT_TTL_HOPS`, `MESH_PACKET_EXPIRY_SECONDS`) must have safe fallback constants documented in code.

---

## 5. Error Handling & Logging

- **Structured JSON Logging**: All backend, gateway, and AI services emit structured logs containing `timestamp`, `level`, `service`, `correlation_id` (or `sos_id` / `message_id`), and `event`.
- **Never Swallow Exceptions**: Offline sync and mesh relay failures must log diagnostic context and transition items to an explicit retry/dead-letter state rather than silently dropping packets.
- **Standardized API Errors**: All FastAPI endpoints return consistent JSON error envelopes:
  ```json
  {
    "error": {
      "code": "RESOURCE_NOT_FOUND",
      "message": "Emergency request not found.",
      "request_id": "req_01J..."
    }
  }
  ```

---

## 6. Security & Privacy Standards

- **Data Minimization**: SOS packets transmitted over public BLE/Wi-Fi Direct relays carry only essential triage, location, and encrypted payload fields—never plaintext PII.
- **Transport & Payload Encryption**:
  - Online: TLS 1.3 for all Gateway ↔ FastAPI ↔ Dashboard traffic.
  - Offline Mesh: Authenticated encryption (AES-256-GCM or ChaCha20-Poly1305) for sensitive medical/identity payloads + Ed25519/HMAC integrity verification.
- **Role-Based Access Control (RBAC)**: Strict separation between `citizen`, `volunteer`, `camp_manager`, `rescue_team`, and `command_admin` roles.
- **Auditability**: Every SOS status transition is immutably logged in `request_status_history`.

---

## 7. Testing & Simulation Requirements

- Every pull request must pass unit tests and contract validation for its module.
- Mesh protocol changes must pass multi-hop store-and-forward, deduplication, and TTL expiry simulation tests.
- AI model updates must report time-based split **MAE** and **RMSE** against the moving-average baseline before merging.
