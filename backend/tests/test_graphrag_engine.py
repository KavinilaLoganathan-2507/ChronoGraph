from pathlib import Path
from typing import Any, Dict, Optional

from app.core.config import Settings
from app.graph.schema import normalize_entity_name
from app.retrieval.graphrag_engine import GraphRAGEngine
from app.retrieval.question_analyzer import analyze_question
from app.schemas.document import ChunkPreview, DocumentRecord
from app.schemas.graph import EntityNode
from app.services.document_store import DocumentStore
from app.services.investigation_store import InvestigationStore
from app.temporal.reasoning_service import TemporalReasoningService
from tests.test_temporal_reasoning import InMemoryDatasetRepository


class FullInMemoryRepository(InMemoryDatasetRepository):
    """Extends InMemoryDatasetRepository with entity listing and stats for GraphRAG tests."""

    def get_dashboard_stats(self) -> Dict[str, int]:
        return {
            "documents_processed": 4,
            "entities_extracted": len(self.entities),
            "relationships_created": len(self.relationships),
            "events_identified": len(self.events),
            "investigations_count": 0,
        }

    def list_entities(
        self,
        entity_type: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 200,
        offset: int = 0,
    ) -> Dict[str, Any]:
        items = []
        for ent in self.entities.values():
            if entity_type and ent["entity_type"] != entity_type:
                continue
            norm = normalize_entity_name(ent["name"])
            if search and normalize_entity_name(search) not in norm:
                continue
            items.append(
                {
                    **ent,
                    "normalized_name": norm,
                    "recorded_at": "2026-08-15T10:00:00Z",
                }
            )
        return {"items": items[offset : offset + limit], "total": len(items)}


def _build_engine(tmp_path: Path) -> GraphRAGEngine:
    repo = FullInMemoryRepository()
    reasoning = TemporalReasoningService(repo)  # type: ignore[arg-type]
    doc_store = DocumentStore(
        uploads_dir=tmp_path / "uploads",
        index_path=tmp_path / "processed" / "docs.json",
    )
    doc_store.update_document(
        DocumentRecord(
            id="doc_exec_change_memos_2026",
            filename="leadership_change_memos_2026.txt",
            doc_type="txt",
            size_bytes=256,
            sha256="abc123",
            status="completed",
            uploaded_at="2026-08-15T10:15:00Z",
            chunks=[
                ChunkPreview(
                    chunk_id="chunk_0001",
                    index=0,
                    char_start=0,
                    char_end=120,
                    preview="2026-06-01: Employee A (Aarav Mehta) promoted from Contributor to Project Lead on Project Alpha.",
                )
            ],
        )
    )
    inv_store = InvestigationStore(tmp_path / "processed" / "invs.json")
    settings = Settings(LLM_API_KEY="", NEO4J_PASSWORD="")
    return GraphRAGEngine(
        repository=repo,  # type: ignore[arg-type]
        reasoning_service=reasoning,
        document_store=doc_store,
        investigation_store=inv_store,
        settings=settings,
    )


def test_question_analyzer_extracts_entities_and_temporal_intents(tmp_path: Path) -> None:
    repo = FullInMemoryRepository()
    catalog = [EntityNode(**item) for item in repo.list_entities()["items"]]

    q1 = analyze_question("Which department did Employee A belong to in February?", catalog)
    assert q1.needs_clarification is False
    assert [e.id for e in q1.identified_entities] == ["emp_01"]
    assert q1.temporal_intent.mode == "point_in_time"
    assert q1.temporal_intent.target_time == "2026-02-15T00:00:00Z"

    q2 = analyze_question(
        "Who was associated with Project Alpha in April, and how did their responsibility change by June?",
        catalog,
    )
    assert q2.temporal_intent.mode == "comparison"
    assert q2.temporal_intent.compare_time_a == "2026-04-15T00:00:00Z"
    assert q2.temporal_intent.compare_time_b == "2026-06-15T00:00:00Z"
    assert [e.id for e in q2.identified_entities] == ["proj_alpha"]

    q3 = analyze_question("Which facts were recorded in August 2026?", catalog)
    assert q3.temporal_intent.mode == "recorded_time"

    q_amb = analyze_question("What changed?", catalog)
    assert q_amb.needs_clarification is True
    assert q_amb.intent_type == "ambiguous"


def test_graphrag_project_alpha_april_to_june_comparison(tmp_path: Path) -> None:
    engine = _build_engine(tmp_path)
    result = engine.run_investigation(
        "Who was associated with Project Alpha in April, and how did their responsibility change by June?"
    )
    assert result.status == "completed"
    assert result.answer_mode == "deterministic_grounded"
    assert any(c.change_kind == "role_changed" and c.after_role == "Project Lead" for c in result.changes_detected)
    assert "Project Lead" in result.answer
    assert "doc_project_roster_2026" in result.source_documents
    assert "doc_exec_change_memos_2026" in result.source_documents
    assert any(ev.kind == "semantic_chunk" for ev in result.evidence)


def test_graphrag_point_in_time_and_time_range_queries(tmp_path: Path) -> None:
    engine = _build_engine(tmp_path)

    feb_res = engine.run_investigation("Which department did Employee A belong to in February?")
    assert feb_res.status == "completed"
    assert "Finance Department" in feb_res.answer
    assert "IT Department" not in feb_res.answer

    range_res = engine.run_investigation("What events occurred between March and June?")
    assert range_res.status == "completed"
    assert [e.id for e in range_res.relevant_events] == ["evt_004", "evt_005", "evt_006", "evt_007"]


def test_graphrag_handles_ambiguous_and_insufficient_evidence(tmp_path: Path) -> None:
    engine = _build_engine(tmp_path)

    ambiguous = engine.run_investigation("What happened?")
    assert ambiguous.status == "clarification_needed"
    assert ambiguous.answer_mode == "clarification"

    empty_res = engine.run_investigation(
        "Which department did Employee A belong to in 2024-01-15?",
        include_semantic=False,
    )
    assert empty_res.status == "insufficient_evidence"
    assert empty_res.answer_mode == "insufficient_evidence"
    assert empty_res.confidence == 0.0
