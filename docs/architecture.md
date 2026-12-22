# ChronoGraph — System Architecture

## 1. Purpose & Design Philosophy

ChronoGraph is a **Temporal GraphRAG** enterprise forensic investigation platform built for **Infotact Solutions**. Its core architectural goal is to preserve full historical fidelity across enterprise documents and relationships while grounding natural-language answers in verifiable, parameterized graph evidence.

## 2. High-Level Architecture

```
+-----------------------------------------------------------------------+
|                       React + TypeScript Frontend                     |
|  Dashboard | Documents | Processing | Graph (React Flow) | Timeline   |
|  Investigations (GraphRAG) | Evidence Explorer | Settings             |
+-----------------------------------+-----------------------------------+
                                    | Axios (/api/*)
                                    v
+-----------------------------------------------------------------------+
|                         FastAPI Backend (/api)                        |
|                                                                       |
|  [Routes]  health | dashboard | documents | entities | graph          |
|            temporal | timeline | investigations                       |
|                                                                       |
|  [Ingestion & Extraction]                                             |
|   Parsers (PDF/CSV/JSON/TXT) -> Cleaner/Chunker -> Entity Resolver    |
|   -> Deterministic/LLM Extractor -> Temporal Normalizer -> Validator  |
|                                                                       |
|  [Temporal Reasoning & GraphRAG]                                      |
|   Question Analyzer -> Parameterized Retrieval -> Semantic Chunks     |
|   -> Context Builder -> LLM Provider (OpenAI/Anthropic/Gemini/Determ) |
+-------------------+-------------------------------+-------------------+
                    | Neo4j Bolt Driver             | File / JSON Store
                    v                               v
        +-----------------------+       +-------------------------------+
        |  Neo4j Graph Database |       | Local Private Data Directory  |
        |  (:Entity, :Event,    |       | data/uploads/ &               |
        |   :Document, edges    |       | data/processed/               |
        |   with valid_from/to) |       | (gitignored, not public)      |
        +-----------------------+       +-------------------------------+
```

## 3. Core Architectural Decisions

### 3.1 Four-Dimensional UTC Temporal Model
All timestamps are normalized to **UTC (ISO 8601)** (`backend/app/temporal/clock.py`) and strictly separated:
1. `valid_from`: Real-world start of fact validity.
2. `valid_to`: Real-world end of fact validity (`null` when active).
3. `event_time`: Instant an underlying enterprise event occurred.
4. `recorded_at`: System ingestion/upload timestamp.

When a new state supersedes an earlier department assignment, `GraphRepository.close_superseded_relationships` sets `valid_to` on the older edge instead of overwriting or deleting it.

### 3.2 Parameterized Cypher & Injection Prevention
- ChronoGraph **never** executes raw LLM-generated Cypher queries.
- All graph reads/writes live in `GraphRepository` (`backend/app/repositories/graph_repository.py`) using `$parameter` bindings.
- Dynamic node labels and relationship types are checked against strict allow-lists in `backend/app/graph/schema.py`.

### 3.3 Provider-Independent Grounded Answer Synthesis
`backend/app/llm/provider.py` abstracts `OpenAIProvider`, `AnthropicProvider`, `GeminiProvider`, and `DeterministicGroundedProvider` behind `BaseLLMProvider`:
- Every LLM response must validate against `LLMStructuredResponse`.
- Cited evidence IDs are cross-checked against retrieved graph/chunk IDs; unverified IDs are stripped.
- When `LLM_API_KEY` is absent or an upstream call fails, `GraphRAGEngine` uses `DeterministicGroundedProvider` and clearly labels `answer_mode` and `limitations`.

### 3.4 MVP Security & Authentication Boundary
- This Phase 1–8 MVP runs as a local development platform without user authentication (`auth_mode: "local_mvp_no_auth"`), explicitly surfaced in `/api/health` and the UI sidebar.
- Uploaded enterprise files are stored privately under `data/uploads/` and never exposed as public static assets.
- Secrets (`NEO4J_PASSWORD`, `LLM_API_KEY`) are read only from `.env` / environment variables and never returned to the frontend.
