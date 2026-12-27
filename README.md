<div align="center">
  <img src="assets/branding/sozo-banner.jpg" alt="SOZO – Help. Connect. Recover." width="100%" />
  <h1>SOZO – Help. Connect. Recover.</h1>
  <p><strong>Offline-First Disaster Resilience, Emergency Coordination, and Predictive Healthcare Logistics Platform</strong></p>
</div>

---

## 1. Project Overview

**SOZO** is an offline-first emergency communication, triage, and medical logistics platform engineered for disaster scenarios—especially severe floods—where cellular networks, internet connectivity, power grids, and physical transport infrastructure fail.

SOZO connects **citizens/victims**, **volunteers/ASHA workers**, **medical relief camps**, and **rescue teams** through a decentralized **BLE / Wi-Fi Direct store-and-forward mesh network** bridged via **Rescue Gateways** to a centralized **FastAPI + PostgreSQL/PostGIS** command backend, **AI-based medicine demand forecasting**, and a **GIS Rescue Command Dashboard**.

> **Engineering Status Notice**
> This workspace is the **central technical blueprint and foundational repository scaffold** for SOZO. It establishes the system architecture, database schemas, API contracts, offline mesh protocol specifications, AI forecasting pipeline template, GIS dashboard shell, and phased implementation roadmap. All application modules are clearly marked below as either **Scaffolded (Blueprint/Schema/Stub)** or **Planned (To Be Implemented)**.

---

## 2. System Architecture Overview

<div align="center">
  <img src="assets/architecture/sozo-system-architecture.jpg" alt="SOZO System Architecture" width="100%" />
</div>

### End-to-End Data Flow

1. **Forward Emergency Flow (Offline → Online)**
   - **Citizen / Volunteer (or No-App User via Help Portal / SMS)** → **SOZO Flutter Mobile App** → **Local SQLite Database** → **SOS Queue**
   - **BLE / Wi-Fi Direct Mesh** → **Nearby Phones / Relay Nodes** → **SOZO Gateway Node / Rescue Gateway** → **FastAPI Backend** → **PostgreSQL + PostGIS**
2. **Intelligence & Logistics Processing**
   - **SOS Priority Engine**: Deterministic multi-factor triage scoring & urgency ranking.
   - **Resource Matching Engine**: Geospatial & inventory-aware camp/team matching.
   - **AI Demand Forecasting**: Random Forest Regressor for medicine consumption & shortage prediction.
   - **GIS & Safe Routing**: Flood-aware, obstruction-aware routing over PostGIS + Leaflet/OSM.
3. **Command & Return Flow (Online → Offline)**
   - **Rescue Command Dashboard** → **Rescue Teams / Medical Camps** → **Delivery & Status Updates** → **FastAPI Backend** → **Rescue Gateway** → **BLE / Wi-Fi Direct Mesh** → **SOZO Flutter Mobile App** (Citizen & Family Reconnect updates).

For complete sequence diagrams, module boundaries, and security architecture, see [docs/01-system-architecture.md](docs/01-system-architecture.md).

---

## 3. Core Modules & Implementation Status

| Module | Directory | Current Status | Blueprint / Spec |
| :--- | :--- | :--- | :--- |
| Flutter Citizen Mobile Application | [`mobile/`](mobile/README.md) | **Planned** (Logo & structure scaffolded) | [System Architecture](docs/01-system-architecture.md) |
| Offline BLE & Wi-Fi Direct Mesh | [`mesh/`](mesh/README.md) | **Planned** (Packet schema & protocol spec) | [Offline Mesh Design](docs/04-offline-mesh-communication.md) |
| Local SQLite Storage & SOS Queue | [`database/sqlite/`](database/sqlite/local_schema.sql) | **Schema Defined** (SQL DDL ready) | [Database & API Design](docs/03-database-and-api-design.md) |
| Gateway & Offline-to-Online Sync | [`integration/`](integration/README.md) | **Planned** (Sync contract & bridge spec) | [Offline Mesh Design](docs/04-offline-mesh-communication.md) |
| Offline Relay Simulator | [`relay_simulator/`](relay_simulator/README.md) | **Implemented** (Multi-hop engine, topology, `/relay/ingest`, LoRa bridge stub) | [Relay Simulator](relay_simulator/README.md) |
| Python FastAPI Backend | [`backend/`](backend/README.md) | **Scaffolded** (Entrypoint, Pydantic contracts, stubs) | [Database & API Design](docs/03-database-and-api-design.md) |
| PostgreSQL + PostGIS Database | [`database/migrations/`](database/migrations/001_initial_schema.sql) | **Schema Defined** (9-table PostGIS DDL) | [Database & API Design](docs/03-database-and-api-design.md) |
| SOS Priority & Triage Engine | [`backend/app/services/priority_engine.py`](backend/app/services/priority_engine.py) | **Interface & Formula Scaffolded** | [System Architecture](docs/01-system-architecture.md) |
| AI Medicine Demand Forecasting | [`ai/`](ai/README.md) | **Template Implemented** (RF + Baseline pipeline) | [AI Medical Logistics](docs/05-ai-medical-logistics.md) |
| Medical Resource Matching & Inventory | [`backend/app/services/resource_matcher.py`](backend/app/services/resource_matcher.py) | **Interface Scaffolded** | [Database & API Design](docs/03-database-and-api-design.md) |
| GIS Rescue Dashboard (Leaflet + OSM) | [`dashboard/`](dashboard/README.md) | **Prototype Shell** (UI layout & Leaflet shell) | [GIS Rescue Dashboard](docs/06-gis-rescue-dashboard.md) |
| Flood-Aware & Safe Routing | [`docs/06-gis-rescue-dashboard.md`](docs/06-gis-rescue-dashboard.md) | **Planned** (PostGIS/OSRM routing spec) | [GIS Rescue Dashboard](docs/06-gis-rescue-dashboard.md) |
| Family Reconnect & Status Updates | [`mobile/`](mobile/README.md) | **Planned** (API & packet status model defined) | [Database & API Design](docs/03-database-and-api-design.md) |
| Security, Auth, Encryption & Privacy | [`docs/01-system-architecture.md`](docs/01-system-architecture.md) | **Specified** (E2EE, Ed25519, JWT, RBAC) | [System Architecture](docs/01-system-architecture.md) |

---

## 4. Repository Structure

```text
SOZO/
├── assets/                     # Official branding logo & system architecture diagram
├── docs/                       # Complete technical blueprint (Phases 1–6, DB/API, Mesh, AI, GIS, QA)
├── mobile/                     # Flutter Citizen & Volunteer Mobile Application
├── mesh/                       # BLE & Wi-Fi Direct store-and-forward mesh protocol & packet schemas
├── backend/                    # Python FastAPI backend, API contracts, triage & matching services
├── ai/                         # Scikit-learn Random Forest medicine demand forecasting pipeline
├── dashboard/                  # GIS Rescue Command Dashboard (Leaflet + OpenStreetMap)
├── integration/                # Gateway sync bridges (LoRa/Satellite/HTTP) & disaster simulator
├── relay_simulator/            # Independent offline multi-hop Relay Simulator & /relay/ingest client
├── database/                   # PostgreSQL + PostGIS migrations, SQLite local schema, dev seeds
├── tests/                      # Unit, contract, mesh simulation, AI evaluation, and E2E test suites
├── .env.example                # Environment variable template
├── .gitignore                  # Repository ignore rules
└── CONTRIBUTING.md             # Engineering standards, Git workflow, and code quality rules
```

---

## 5. Technical Blueprint Index

1. [01 — Complete System Architecture & Security](docs/01-system-architecture.md)
2. [02 — Phased Application Development Roadmap (Phases 1–6)](docs/02-development-roadmap.md)
3. [03 — Database Schema (PostGIS & SQLite) and REST API Contracts](docs/03-database-and-api-design.md)
4. [04 — Offline BLE / Wi-Fi Direct Mesh Communication Design](docs/04-offline-mesh-communication.md)
5. [05 — AI Medicine Demand Forecasting & Medical Logistics](docs/05-ai-medical-logistics.md)
6. [06 — GIS Rescue Command Dashboard & Safe Routing](docs/06-gis-rescue-dashboard.md)
7. [07 — Testing, Simulation, and Integration Strategy](docs/07-testing-and-integration.md)
