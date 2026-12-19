# SOZO Test & Verification Suites (`tests/`)

Automated verification suites aligned with [docs/07-testing-and-integration.md](../docs/07-testing-and-integration.md).

## Planned Structure
- `unit/` — Priority scoring, resource matching, SQLite queue, and AI feature engineering unit tests.
- `contracts/` — FastAPI Pydantic schema & `mesh/protocol/packet_schema.json` validation tests.
- `mesh/` — Multi-hop store-and-forward, deduplication, and TTL expiry simulation tests.
- `ai/` — Random Forest vs Moving-Average baseline MAE/RMSE regression gates.
- `e2e/` — Full disaster response loop tests (Offline SOS → Mesh → Gateway → Backend → Dashboard → Return ACK).
