# ChronoGraph — REST API Documentation

Base URL: `http://localhost:8000/api`  
Interactive OpenAPI / Swagger UI: `http://localhost:8000/api/docs`

All error responses return a consistent JSON envelope (`status`, `status_code`, `error`, `detail`, `timestamp_utc`).

---

## 1. Health & Telemetry

### `GET /api/health`
Returns backend status, `auth_mode`, UTC timestamp, and subsystem readiness (`api`, `neo4j`, `llm_provider`).

### `GET /api/dashboard/stats`
Returns live Neo4j counts (`documents_processed`, `entities_extracted`, `relationships_created`, `events_identified`), saved `investigations_count`, and `neo4j_status`. Returns `0`s with status when Neo4j is offline.

### `GET /api/dashboard/activity?limit=10`
Returns recent chronological events from Neo4j ordered by `event_time DESC`.

---

## 2. Document Management (`/api/documents`)

### `POST /api/documents/upload`
- **Content-Type:** `multipart/form-data` (`file`, optional `source_system`)
- **Validation:** `.pdf`, `.csv`, `.json`, `.txt`; non-empty; max `MAX_UPLOAD_SIZE_MB` (default 25 MB).
- **Responses:** `201 Created` (`DocumentUploadResponse`), `400 Bad Request` on invalid file.

### `GET /api/documents`
Lists uploaded documents (`DocumentListResponse`) ordered newest-first.

### `GET /api/documents/{document_id}`
Returns full `DocumentRecord` including chunk previews, extracted entities, relationships, events, conflict flags, and processing logs (`404` if missing).

### `POST /api/documents/{document_id}/process`
- **Body (optional):** `{"use_llm": false}`
- Executes the 10-stage ingestion pipeline and writes nodes/edges/events to Neo4j. Returns `ProcessDocumentResponse` (`status` = `"completed"` or `"failed"` with diagnostics).

### `DELETE /api/documents/{document_id}`
Deletes local uploaded file and metadata record (`200` or `404`).

---

## 3. Entities & Knowledge Graph (`/api/entities`, `/api/graph`)

### `GET /api/entities?entity_type=&search=&limit=50&offset=0`
Paginated entity listing from Neo4j (`400` if `entity_type` is not in allow-list; `503` if Neo4j is unavailable).

### `GET /api/entities/{entity_id}?at_time=`
Returns entity profile and full historical relationships, or relationships active at UTC `at_time` (`404` if not found).

### `GET /api/graph?entity_type=&rel_type=&start_date=&end_date=&source_document=&limit=100`
Returns filtered subgraph (`nodes`, `edges`) from Neo4j.

### `GET /api/graph/neighborhood/{entity_id}?at_time=`
Returns 1-hop neighborhood around `entity_id`, optionally filtered at UTC `at_time`.

---

## 4. Temporal Reasoning (`/api/temporal`)

### `GET /api/temporal/entity/{entity_id}/state?at_time=2026-04-15`
Reconstructs active departments, projects, managed targets, and systems at UTC `at_time`.

### `GET /api/temporal/entity/{entity_id}/compare?time_a=2026-04-15&time_b=2026-06-15`
Before-and-after comparison returning `snapshot_a`, `snapshot_b`, detected `changes` (`department_transfer`, `role_changed`, `added`, `removed`), `has_supported_changes`, factual `summary`, and `supporting_documents`.

### `GET /api/temporal/entity/{entity_id}/history?start_date=&end_date=`
Full chronological department history, project membership history, detected transitions, and timeline events.

### `GET /api/temporal/project/{project_id}/membership?at_time=`
Retrieves full project roster history or active members at `at_time`.

### `GET /api/temporal/entity/{entity_id}/recorded?recorded_start=&recorded_end=`
Audits facts by system ingestion timestamp (`recorded_at`).

---

## 5. Timeline (`/api/timeline`)

### `GET /api/timeline?entity_id=&start_date=&end_date=&limit=100`
Chronological enterprise events ordered by `event_time ASC`.

### `GET /api/timeline/entity/{entity_id}?start_date=&end_date=&limit=100`
Chronological events involving `entity_id`.

---

## 6. GraphRAG Investigations (`/api/investigations`)

### `POST /api/investigations/query`
- **Body:** `{"question": "...", "use_llm": true, "max_results": 25, "include_semantic": true}`
- **Returns:** `InvestigationRecord` with `status` (`completed`, `clarification_needed`, `insufficient_evidence`), `answer_mode`, `answer`, `confidence`, `limitations`, `understanding`, `relevant_relationships`, `relevant_events`, `changes_detected`, `evidence`, `source_documents`, `follow_up_questions`, and `retrieval_summary`.

### `GET /api/investigations`
Lists saved forensic investigations (`InvestigationListResponse`).

### `GET /api/investigations/{investigation_id}`
Retrieves a saved `InvestigationRecord` (`404` if missing).
