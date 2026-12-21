import json
from pathlib import Path

from app.core.config import Settings
from app.retrieval.graphrag_engine import GraphRAGEngine
from app.services.document_store import DocumentStore
from app.services.investigation_store import InvestigationStore
from app.services.seed_service import DEFAULT_DATASET_PATH
from app.temporal.reasoning_service import TemporalReasoningService
from tests.test_graphrag_engine import FullInMemoryRepository


def test_all_seven_sample_questions_against_graphrag(tmp_path: Path) -> None:
    """Validate every benchmark question in sample_questions.json for temporal accuracy & provenance."""
    questions_path = Path(DEFAULT_DATASET_PATH).parent / "sample_questions.json"
    with questions_path.open("r", encoding="utf-8") as handle:
        benchmark = json.load(handle)

    repo = FullInMemoryRepository()
    reasoning = TemporalReasoningService(repo)  # type: ignore[arg-type]
    doc_store = DocumentStore(tmp_path / "uploads", tmp_path / "processed" / "docs.json")
    inv_store = InvestigationStore(tmp_path / "processed" / "invs.json")
    engine = GraphRAGEngine(
        repository=repo,  # type: ignore[arg-type]
        reasoning_service=reasoning,
        document_store=doc_store,
        investigation_store=inv_store,
        settings=Settings(LLM_API_KEY=""),
    )

    questions = {q["id"]: q for q in benchmark["questions"]}
    assert len(questions) >= 7

    # q_01: February department
    r1 = engine.run_investigation(questions["q_01"]["question"], include_semantic=False)
    assert r1.status == "completed"
    assert "Finance Department" in r1.answer
    assert "doc_hr_ledger_2026" in r1.source_documents

    # q_02: Project Alpha in April
    r2 = engine.run_investigation(questions["q_02"]["question"], include_semantic=False)
    assert r2.status == "completed"
    assert "doc_project_roster_2026" in r2.source_documents
    assert any("Employee A" in rel.source_name for rel in r2.relevant_relationships)

    # q_03: Who managed Project Alpha in June
    r3 = engine.run_investigation(questions["q_03"]["question"], include_semantic=False)
    assert r3.status == "completed"
    assert "Employee A" in r3.answer
    assert "doc_exec_change_memos_2026" in r3.source_documents

    # q_04: Changes in Employee A's role Jan-Jun
    r4 = engine.run_investigation(questions["q_04"]["question"], include_semantic=False)
    assert r4.status == "completed"
    assert "Project Lead" in r4.answer

    # q_05: Events between March and June
    r5 = engine.run_investigation(questions["q_05"]["question"], include_semantic=False)
    assert r5.status == "completed"
    assert [e.id for e in r5.relevant_events] == ["evt_004", "evt_005", "evt_006", "evt_007"]

    # q_06: Supporting documents
    r6 = engine.run_investigation(questions["q_06"]["question"], include_semantic=False)
    assert r6.status == "completed"
    assert "doc_project_roster_2026" in r6.source_documents
    assert "doc_exec_change_memos_2026" in r6.source_documents

    # q_07: State on 2026-04-15
    r7 = engine.run_investigation(questions["q_07"]["question"], include_semantic=False)
    assert r7.status == "completed"
    assert "IT Department" in r7.answer
    assert "Project Alpha" in r7.answer
