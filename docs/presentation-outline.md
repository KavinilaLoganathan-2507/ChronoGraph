# ChronoGraph — Presentation Outline

## Slide 1: Title Slide
- **Title:** ChronoGraph — Temporal GraphRAG for Enterprise Forensics
- **Organization:** Infotact Solutions | Generative AI
- **Tagline:** Connecting entities, relationships, and time for evidence-backed enterprise investigations.

## Slide 2: Problem Statement
- Enterprise investigations span HR ledgers, project rosters, IAM audit logs, and memos.
- Standard RAG chunks lose cross-entity structure and overwrite historical state ("Who led Project Alpha in April vs. June?").
- **Requirement:** Answers must respect *when* facts were valid, preserve past states, and cite exact source documents.

## Slide 3: Solution Overview — ChronoGraph
- Combines **Neo4j Temporal Knowledge Graphs** + **Deterministic Temporal Reasoning** + **Grounded GraphRAG**.
- Strict 4-dimensional UTC time model: `valid_from`, `valid_to`, `event_time`, `recorded_at`.
- Zero ungrounded claims: every answer links directly to graph edges, events, and source passages.

## Slide 4: System Architecture
- Frontend: React 18, TypeScript, Tailwind CSS, React Flow, Recharts.
- Backend: FastAPI, Pydantic, PyMuPDF, Pandas, Python `neo4j` driver.
- Graph & Storage: Neo4j 5 (`:Employee`, `:Department`, `:Project`, `:System`, `:Organization`, `:Location`, `:Event`, `:Document`) + private upload store.

## Slide 5: 10-Stage Ingestion & Temporal Model
- `Upload -> Parse -> Clean -> Chunk -> Extract -> Normalize UTC -> Resolve Entities -> Validate Conflicts -> Neo4j Graph`.
- Non-destructive updates: transfers set `valid_to` on superseded `WORKS_IN` edges while keeping historical records intact.

## Slide 6: Safe GraphRAG & LLM Abstraction
- Question Understanding -> Entity Matching -> Temporal Intent (`point_in_time`, `comparison`, `time_range`, `recorded_time`) -> Parameterized Cypher -> Optional TF-IDF Semantic Chunks -> LLM / Deterministic Grounded Synthesis.
- Security guardrails: no raw LLM-generated Cypher; hallucinated citation IDs are stripped.

## Slide 7: Live Demo Walkthrough
- Dashboard live telemetry -> Knowledge Graph Explorer (React Flow) -> Investigation Workspace (`"Who was associated with Project Alpha in April, and how did their responsibility change by June?"`) -> Timeline Explorer (Recharts) -> Evidence Explorer.

## Slide 8: Testing, Performance & Future Scope
- `42` backend tests + `8` frontend tests passing; `React.lazy` bundle optimization (`254.77 kB` initial JS).
- Future scope: multi-tenant RBAC authentication, vector embeddings via Sentence Transformers/ChromaDB, and automated scheduled connectors.
