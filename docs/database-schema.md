# ChronoGraph Temporal Knowledge Graph Schema (Neo4j)

## 1. Overview

ChronoGraph uses **Neo4j** as its primary Temporal Knowledge Graph store. Every entity, relationship, and enterprise event preserves historical state rather than overwriting past facts.

All timestamps across the schema and APIs are standardized in **UTC (ISO 8601, e.g., `2026-04-01T09:00:00Z`)**.

---

## 2. Four-Dimensional Temporal Model

ChronoGraph strictly separates real-world validity, event occurrence, and system ingestion time:

| Property | Scope | Meaning |
|---|---|---|
| `valid_from` | Temporal relationships | UTC datetime when the relationship/fact became true in the real world. |
| `valid_to` | Temporal relationships | UTC datetime when the relationship/fact ceased to be true (`null` if currently active). |
| `event_time` | `Event` nodes & relationships | UTC datetime when the underlying enterprise action or event occurred. |
| `recorded_at` | Nodes & relationships | UTC datetime when ChronoGraph ingested or recorded the fact in the database. |

### Why this distinction matters
- **Historical validity vs. upload time:** Uploading a January HR memo in December sets `recorded_at` to December while keeping `valid_from` / `event_time` in January.
- **Non-destructive history:** When Employee A moves from Finance to IT in March, the `WORKS_IN -> Finance` relationship is preserved with `valid_to = 2026-03-01T00:00:00Z`, and a new `WORKS_IN -> IT` relationship is created with `valid_from = 2026-03-01T00:00:00Z`.
- **Point-in-time reconstruction:** A fact is valid at query timestamp $T$ iff:
  `r.valid_from <= T AND (r.valid_to IS NULL OR r.valid_to > T)` (or inclusive end where appropriate; ChronoGraph treats `valid_from` as inclusive and `valid_to` as exclusive of the replacement instant so back-to-back transitions never double-count).

---

## 3. Node Labels & Properties

All domain entity nodes carry both a specific label and `:Entity` for unified indexed lookup, while `:Event` and `:Document` capture forensic timeline events and source provenance.

### Domain Entity Labels
- `:Employee:Entity`
- `:Department:Entity`
- `:Project:Entity`
- `:Organization:Entity`
- `:System:Entity`
- `:Location:Entity`

**Common Entity Properties:**
- `id` (`String`, unique): Stable canonical identifier (e.g., `emp_a`, `dept_finance`, `proj_alpha`).
- `name` (`String`): Display name.
- `normalized_name` (`String`): Lowercased, whitespace-normalized key for conservative entity resolution.
- `entity_type` (`String`): One of `Employee`, `Department`, `Project`, `Organization`, `System`, `Location`.
- `description` (`String`): Human-readable summary.
- `source_document` (`String`): Primary source document ID.
- `confidence` (`Float`): Extraction/validation confidence in `[0.0, 1.0]`.
- `validation_status` (`String`): `verified`, `pending`, or `flagged`.
- `recorded_at` (`DateTime` / UTC ISO string): System ingestion timestamp.

### `:Event` Nodes
- `id` (`String`, unique): Event identifier (e.g., `evt_001`).
- `title` (`String`): Short summary of the event.
- `event_type` (`String`): e.g., `department_transfer`, `project_assignment`, `role_change`, `system_access`.
- `description` (`String`): Detailed forensic description.
- `event_time` (`DateTime`): UTC timestamp when the event occurred.
- `recorded_at` (`DateTime`): UTC timestamp when stored.
- `source_document` (`String`): Provenance document ID.
- `evidence_passage` (`String`): Supporting text excerpt.
- `confidence` (`Float`): Extraction confidence.

### `:Document` Nodes
- `id` (`String`, unique): Document identifier (e.g., `doc_hr_ledger_2026`).
- `filename` (`String`): Original file name.
- `doc_type` (`String`): `csv`, `json`, `pdf`, `txt`.
- `title` (`String`): Human-readable title.
- `source_system` (`String`): Origin system (e.g., `HRIS`, `ProjectRegistry`, `IAM`).
- `is_synthetic` (`Boolean`): Explicitly marks synthetic demonstration records.
- `uploaded_at` (`DateTime`): UTC ingestion timestamp.

---

## 4. Relationship Types & Properties

### Temporal Domain Relationships
- `WORKS_IN` (`Employee` -> `Department`)
- `ASSIGNED_TO` (`Employee` -> `Project`)
- `MANAGES` (`Employee` -> `Project` | `Department` | `System`)
- `MEMBER_OF` (`Employee` -> `Organization` | `Department` | `Project`)
- `PARTICIPATED_IN` (`Employee` -> `Event` | `Project`)
- `TRANSFERRED_TO` (`Employee` -> `Department`)
- `CONNECTED_TO` (`Employee` -> `System`, `System` -> `System`)
- `OCCURRED_IN` (`Event` -> `Department` | `Project` | `Location` | `Organization`)
- `LOCATED_IN` (`Employee` | `Department` -> `Location`)
- `EVIDENCED_BY` (`Event` -> `Document`)

**Standard Properties on Temporal Relationships:**
- `rel_id` (`String`, unique): Unique relationship identifier so multiple historical states between the same two nodes never overwrite each other.
- `role` (`String`, optional): Role held during that validity window (e.g., `Contributor`, `Project Lead`, `Financial Analyst`).
- `valid_from` (`DateTime`): Start of real-world validity (UTC).
- `valid_to` (`DateTime | null`): End of real-world validity (UTC), or `null` if active.
- `event_time` (`DateTime`): When the underlying transition event occurred (UTC).
- `recorded_at` (`DateTime`): When ChronoGraph stored the edge (UTC).
- `source_document` (`String`): Source document ID.
- `evidence_passage` (`String`): Supporting excerpt from the source record.
- `confidence` (`Float`): Extraction confidence.

---

## 5. Constraints & Indexes

Defined idempotently on startup/seeding:
- Unique constraint on `:Entity(id)`
- Unique constraint on `:Event(id)`
- Unique constraint on `:Document(id)`
- Index on `:Entity(normalized_name)`
- Index on `:Entity(entity_type)`
- Index on `:Event(event_time)`
