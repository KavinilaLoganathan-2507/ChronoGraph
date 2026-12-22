# ChronoGraph — Temporal GraphRAG for Enterprise Forensics

**Organization:** Infotact Solutions  
**Domain:** Generative AI  
**Project Duration:** 14 December 2026 – 14 January 2027  

## Overview

ChronoGraph is a Generative AI enterprise forensic investigation platform that combines **Temporal Knowledge Graphs (Neo4j)**, **Temporal Reasoning**, and **Graph Retrieval-Augmented Generation (GraphRAG)** to analyze enterprise records, preserve historical entity and relationship changes, and answer time-aware natural-language investigation questions backed by traceable source evidence.

## Implemented Capabilities (Phases 1–8 Complete)

- **Temporal Knowledge Graph (Neo4j):** Parameterized Cypher repository (`backend/app/repositories/graph_repository.py`) preserving historical relationships across `Employee`, `Department`, `Project`, `Organization`, `System`, `Location`, `Event`, and `Document` nodes.
- **4-Dimensional UTC Time Model:** Strictly separates `valid_from`, `valid_to`, `event_time`, and `recorded_at` in UTC ISO 8601.
- **10-Stage Ingestion & Extraction Pipeline:** Supports PDF (`PyMuPDF`), CSV (`Pandas`), JSON, and TXT with private storage, chunking, conservative entity deduplication, UTC normalization, deterministic + optional LLM extraction, and conflict detection.
- **Temporal Reasoning Service:** Point-in-time state reconstruction, before-and-after responsibility comparisons, department/role change detection, project membership history, and ingestion-time (`recorded_at`) auditing.
- **GraphRAG & LLM Provider Abstraction:** Question understanding, entity & temporal intent extraction, ambiguity/insufficiency handling, optional TF-IDF semantic chunk retrieval, and configurable providers (`OpenAI`, `Anthropic`, `Gemini`) with deterministic grounded fallback and citation verification.
- **Interactive Forensic Dashboard:** React 18 + TypeScript + Tailwind CSS UI featuring Dashboard, Documents Manager, Data Processing Monitor, React Flow Knowledge Graph Explorer, GraphRAG Investigation Workspace, Recharts Timeline Explorer, Evidence Explorer, and Settings.
- **Synthetic Demonstration Dataset:** Explicitly labeled synthetic enterprise dataset (`data/sample/synthetic_enterprise_dataset.json`, 12 employees, 4 departments, 3 projects, 4 documents, 8 UTC events) and 7 verification questions (`data/sample/sample_questions.json`).
- **Authentication Mode:** Clearly scoped as a local development MVP without authentication (`local_mvp_no_auth`).

## Project Structure

```
ChronoGraph/
├── frontend/                  # React 18 + TypeScript + Vite + Tailwind + React Flow + Recharts
├── backend/                   # FastAPI + Pydantic + Neo4j Driver + PyMuPDF + Pandas + Pytest
├── data/
│   ├── sample/                # Synthetic enterprise dataset & sample questions
│   ├── uploads/               # Private uploaded documents (gitignored)
│   └── processed/             # Local document/investigation metadata stores (gitignored)
├── docs/
│   ├── architecture.md
│   ├── database-schema.md
│   ├── api-documentation.md
│   ├── final-project-report.md
│   ├── presentation-outline.md
│   ├── demo-script.md
│   └── development-log.md
├── scripts/seed_neo4j.py      # Idempotent Neo4j schema & synthetic dataset seeder
├── docker-compose.yml
├── .env.example
└── README.md
```

## Quick Start (Local Development)

### 1. Environment Variables

```powershell
Copy-Item .env.example .env
```

Configure `NEO4J_URI`, `NEO4J_USERNAME`, `NEO4J_PASSWORD`, and optionally `LLM_PROVIDER`, `LLM_API_KEY`, and `LLM_MODEL` in `.env`. Never commit `.env` or real secrets.

### 2. Neo4j Database & Synthetic Dataset

Start Neo4j (e.g., via Docker Compose or Neo4j Desktop) and seed the synthetic dataset:

```powershell
docker compose up -d neo4j
.\backend\.venv\Scripts\python.exe scripts\seed_neo4j.py --reset
```

### 3. Backend Startup (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

- Health check: `http://localhost:8000/api/health`
- Swagger UI: `http://localhost:8000/api/docs`

### 4. Frontend Startup (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` and proxies `/api/*` requests to `http://localhost:8000`.

### 5. Running Tests & Production Build

```powershell
# Backend unit & integration tests (live Neo4j test runs when Neo4j is configured & reachable)
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend tests & production build
cd frontend
npm test
npm run build
```

### 6. Containerized Deployment (Docker Compose)

```powershell
docker compose up --build -d
```

Services started by `docker-compose.yml`:
- `neo4j`: ports `7474`, `7687` with healthcheck
- `backend`: FastAPI + Uvicorn on port `8000` (`CHRONOGRAPH_DATA_DIR=/app/data`)
- `frontend`: Nginx serving the Vite production build on port `5173` and proxying `/api/*` to `backend:8000`

## Documentation Index

- [System Architecture](docs/architecture.md)
- [Neo4j Temporal Schema](docs/database-schema.md)
- [REST API Documentation](docs/api-documentation.md)
- [Final Project Report](docs/final-project-report.md)
- [Presentation Outline](docs/presentation-outline.md)
- [Final Demonstration Script](docs/demo-script.md)
- [Development Log](docs/development-log.md)
