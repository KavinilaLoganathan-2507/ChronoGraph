# ChronoGraph — Temporal GraphRAG for Enterprise Forensics

**Organization:** Infotact Solutions  
**Domain:** Generative AI  
**Project Duration:** 14 December 2026 – 14 January 2027  

## Overview

ChronoGraph is a Generative AI-powered enterprise forensic investigation platform that combines **Temporal Knowledge Graphs (Neo4j)**, **Graph Retrieval-Augmented Generation (GraphRAG)**, and **Large Language Models** to analyze enterprise records, preserve historical entity and relationship changes, and answer time-aware natural-language investigation queries backed by traceable source evidence.

## Current Status — Phase 1 (Foundation)

- Monorepo structure initialized (`frontend/`, `backend/`, `data/`, `docs/`, `scripts/`).
- FastAPI backend scaffolded with structured configuration, logging, centralized JSON error handling, and `GET /api/health`.
- React + TypeScript + Vite + Tailwind CSS application shell implemented with responsive sidebar, top navbar, reusable UI states (`LoadingState`, `ErrorMessage`, `EmptyState`, `StatCard`), and 8 routed views.
- Local development MVP runs without authentication enabled (explicitly marked in the UI and `/api/health`).
- Environment template (`.env.example`) and container definitions (`docker-compose.yml`, backend & frontend `Dockerfile`) prepared.

> **Pending Phases:** Neo4j temporal schema & synthetic dataset (Phase 2), document ingestion & entity/relationship extraction (Phase 3), temporal reasoning (Phase 4), GraphRAG + LLM synthesis (Phase 5), full interactive frontend views (Phase 6), end-to-end QA (Phase 7), and final packaging (Phase 8).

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

Backend endpoints in Phase 1:
- Health check: `http://localhost:8000/api/health`
- Interactive API docs (Swagger UI): `http://localhost:8000/api/docs`

### 3. Frontend Setup (React + Vite)

In a separate terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173` and proxies `/api/*` requests to `http://localhost:8000`.

### 4. Running Tests

Backend tests:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

Frontend tests and production build check:
```powershell
cd frontend
npm test
npm run build
```

### 5. Docker Compose (Optional Local Stack)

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
