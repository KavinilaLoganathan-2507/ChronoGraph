# ChronoGraph — Temporal GraphRAG for Enterprise Forensics


## Overview

ChronoGraph is a Generative AI-powered enterprise forensic investigation platform that combines **Temporal Knowledge Graphs (Neo4j)**, **Graph Retrieval-Augmented Generation (GraphRAG)**, and **Large Language Models** to analyze enterprise records, preserve historical entity and relationship changes, and answer time-aware natural-language investigation queries backed by traceable source evidence.

## Current Status — Phase 6 (Interactive Forensic Frontend)

- Monorepo structure initialized (`frontend/`, `backend/`, `data/`, `docs/`, `scripts/`).
- FastAPI backend configured with Neo4j driver (`Neo4jConnectionManager`), schema constraints/indexes (`docs/database-schema.md`), and UTC temporal normalization (`valid_from`, `valid_to`, `event_time`, `recorded_at`).
- Implemented `GraphRepository` with strictly parameterized Cypher queries for non-destructive historical relationships, point-in-time reconstruction, range filtering, ingestion-time auditing, filtered subgraphs, and chronological timelines.
- Built modular 10-stage ingestion pipeline supporting PDF (PyMuPDF), CSV (Pandas), JSON, and TXT with conservative entity resolution, deterministic + optional LLM extraction, and conflict validation.
- Implemented `TemporalReasoningService` (`backend/app/temporal/reasoning_service.py`) for before-and-after responsibility comparisons, department/role change detection, project membership history, and evidence-backed state snapshots.
- Built `GraphRAGEngine` (`backend/app/retrieval/graphrag_engine.py`) with question understanding, entity & temporal intent extraction, ambiguity/insufficiency handling, optional TF-IDF semantic chunk retrieval, and configurable LLM provider abstraction (`OpenAI`, `Anthropic`, `Gemini`, plus deterministic grounded fallback).
- Exposed `/api/health`, `/api/dashboard/*`, `/api/documents/*`, `/api/entities/*`, `/api/graph/*`, `/api/temporal/*`, `/api/investigations/*`, and `/api/timeline/*` endpoints.
- Added explicitly labeled synthetic enterprise forensic dataset (`data/sample/synthetic_enterprise_dataset.json`) and idempotent seeder (`scripts/seed_neo4j.py`).
- Completed interactive React + TypeScript + Tailwind CSS forensic frontend: Dashboard, Documents Manager (`UploadDropzone`), Data Processing Monitor (`ProcessingStatus`), React Flow Knowledge Graph Explorer (`GraphCanvas`), GraphRAG Investigation Workspace (`InvestigationInput` + `AnswerPanel`), Recharts Timeline Explorer (`TimelineView`), Evidence Explorer (`EvidenceCard`), and Settings.

> **Pending Phases:** End-to-end QA & optimization (Phase 7), and final deployment packaging, project report, presentation, & demo script (Phase 8).

## Project Architecture

```
ChronoGraph/
├── frontend/          # React 18 + TypeScript + Vite + Tailwind CSS
├── backend/           # FastAPI + Pydantic + Uvicorn + Pytest
├── data/
│   ├── sample/        # Synthetic enterprise forensic datasets (Phase 2+)
│   └── processed/     # Processed artifacts & outputs
├── docs/              # Architecture, schema, API docs, and development log
├── scripts/           # Helper scripts
├── docker-compose.yml
├── .env.example
└── README.md
```

## Local Setup Instructions

### 1. Environment Variables

Copy `.env.example` to `.env` at the repository root and customize values if needed:

```powershell
Copy-Item .env.example .env
```

Never commit `.env` or real API keys/passwords into source control.

### 2. Backend Setup (Python + FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Backend endpoints:
- Health check: `http://localhost:8000/api/health`
- Interactive API docs (Swagger UI): `http://localhost:8000/api/docs`
- Dashboard stats & activity: `/api/dashboard/stats`, `/api/dashboard/activity`
- Entities, Graph & Timeline: `/api/entities`, `/api/graph`, `/api/timeline`

### 3. Neo4j Database & Synthetic Dataset Setup (Phase 2)

Ensure Neo4j is running (e.g., `docker compose up -d neo4j` or Neo4j Desktop) and `.env` has `NEO4J_URI`, `NEO4J_USERNAME`, and `NEO4J_PASSWORD` set. Then apply constraints/indexes and load the synthetic dataset:

```powershell
.\backend\.venv\Scripts\python.exe scripts\seed_neo4j.py --reset
```

See [docs/database-schema.md](docs/database-schema.md) for the full temporal schema specification.

### 4. Frontend Setup (React + Vite)

In a separate terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` and proxies `/api/*` requests to `http://localhost:8000`.

### 5. Running Tests

Backend unit tests (and integration tests when Neo4j is running):
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

Frontend tests and production build check:
```powershell
cd frontend
npm test
npm run build
```

### 6. Docker Compose (Optional Local Stack)

```powershell
docker compose up --build
```

## Temporal Design Principles

ChronoGraph maintains strict separation between four temporal dimensions (implemented across Phases 2–5):
- `valid_from`: UTC timestamp when a fact becomes true in the real world.
- `valid_to`: UTC timestamp when a fact ceases to be true (`null` if currently active).
- `event_time`: UTC timestamp when an underlying enterprise event occurred.
- `recorded_at`: UTC timestamp when the platform ingested or recorded the fact.

All timestamps are standardized in **UTC (ISO 8601)**.
