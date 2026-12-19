# SOZO FastAPI Backend (`backend/`)

Central REST API, triage prioritization, resource matching, and gateway synchronization service.

## Status
- **Scaffolded**: `main.py` entrypoint, `config.py` settings, `contracts.py` Pydantic v2 API contracts, and `priority_engine.py` / `resource_matcher.py` service interfaces.
- **Planned**: Database repository wiring (SQLAlchemy/asyncpg + GeoAlchemy2), JWT/RBAC middleware, and live PostGIS route integration.

## Local Run (Scaffold)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
