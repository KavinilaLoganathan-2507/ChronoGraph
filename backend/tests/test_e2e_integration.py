from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi.testclient import TestClient

from app.api.deps import (
    get_document_store,
    get_graph_repository,
    get_graphrag_engine,
    get_investigation_store,
    get_neo4j_manager,
)
from app.core.config import Settings
from app.graph.schema import normalize_entity_name
from app.main import app
from app.retrieval.graphrag_engine import GraphRAGEngine
from app.services.document_store import DocumentStore
from app.services.ingestion_pipeline import IngestionPipeline
from app.services.investigation_store import InvestigationStore
from app.temporal.clock import parse_utc_datetime
from app.temporal.reasoning_service import TemporalReasoningService


class StatefulInMemoryGraphRepository:
    """Full in-memory Neo4j behavioral mirror for end-to-end ingestion + GraphRAG tests."""

    def __init__(self) -> None:
        self.documents: Dict[str, Dict[str, Any]] = {}
        self.entities: Dict[str, Dict[str, Any]] = {}
        self.relationships: Dict[str, Dict[str, Any]] = {}
        self.events: Dict[str, Dict[str, Any]] = {}

    def ensure_schema(self) -> None:
        return None

    def upsert_document(self, doc: Dict[str, Any]) -> None:
        self.documents[doc["id"]] = dict(doc)

    def upsert_entity(self, entity: Dict[str, Any]) -> None:
        eid = entity["id"]
        self.entities[eid] = {
            **entity,
            "normalized_name": normalize_entity_name(entity["name"]),
        }

    def close_superseded_relationships(
        self,
        source_id: str,
        rel_type: str,
        new_target_id: str,
        effective_from: str,
    ) -> None:
        eff_dt = parse_utc_datetime(effective_from)
        for rel_id, rel in list(self.relationships.items()):
            if (
                rel["source_id"] == source_id
                and rel["rel_type"] == rel_type
                and rel["target_id"] != new_target_id
                and rel.get("valid_to") is None
                and rel.get("valid_from") is not None
                and parse_utc_datetime(rel["valid_from"]) < eff_dt
            ):
                self.relationships[rel_id] = {**rel, "valid_to": effective_from}

    def create_temporal_relationship(self, rel: Dict[str, Any]) -> None:
        self.relationships[rel["rel_id"]] = dict(rel)

    def upsert_event(self, event: Dict[str, Any]) -> None:
        self.events[event["id"]] = dict(event)

    def _enrich_rel(self, rel: Dict[str, Any]) -> Dict[str, Any]:
        src = self.entities[rel["source_id"]]
        tgt = self.entities[rel["target_id"]]
        return {
            **rel,
            "source_name": src["name"],
            "source_type": src["entity_type"],
            "target_name": tgt["name"],
            "target_type": tgt["entity_type"],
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
            if search and normalize_entity_name(search) not in ent["normalized_name"]:
                continue
            items.append(ent)
        return {"items": items[offset : offset + limit], "total": len(items)}

    def get_entity_with_history(self, entity_id: str) -> Optional[Dict[str, Any]]:
        ent = self.entities.get(entity_id)
        if not ent:
            return None
        rels = [
            self._enrich_rel(r)
            for r in self.relationships.values()
            if r["source_id"] == entity_id or r["target_id"] == entity_id
        ]
        rels.sort(key=lambda r: (r.get("valid_from") or "", r.get("event_time") or ""))
        return {"entity": ent, "relationships": rels}

    def get_relationships_at_time(self, entity_id: str, at_time: str) -> List[Dict[str, Any]]:
        t = parse_utc_datetime(at_time)
        out = []
        for rel in self.relationships.values():
            if rel["source_id"] != entity_id and rel["target_id"] != entity_id:
                continue
            vf = parse_utc_datetime(rel["valid_from"]) if rel.get("valid_from") else None
            vt = parse_utc_datetime(rel["valid_to"]) if rel.get("valid_to") else None
            if (vf is None or vf <= t) and (vt is None or vt > t):
                out.append(self._enrich_rel(rel))
        return out

    def get_relationships_in_range(
        self,
        entity_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        sd = parse_utc_datetime(start_date) if start_date else None
        ed = parse_utc_datetime(end_date) if end_date else None
        out = []
        for rel in self.relationships.values():
            if rel["source_id"] != entity_id and rel["target_id"] != entity_id:
                continue
            vf = parse_utc_datetime(rel["valid_from"]) if rel.get("valid_from") else None
            vt = parse_utc_datetime(rel["valid_to"]) if rel.get("valid_to") else None
            if (sd is None or vt is None or vt > sd) and (ed is None or vf is None or vf <= ed):
                out.append(self._enrich_rel(rel))
        return out

    def get_facts_recorded_in_range(
        self,
        entity_id: str,
        recorded_start: Optional[str] = None,
        recorded_end: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        rs = parse_utc_datetime(recorded_start) if recorded_start else None
        re_ = parse_utc_datetime(recorded_end) if recorded_end else None
        out = []
        for rel in self.relationships.values():
            if rel["source_id"] != entity_id and rel["target_id"] != entity_id:
                continue
            rec = parse_utc_datetime(rel["recorded_at"])
            if (rs is None or rec >= rs) and (re_ is None or rec <= re_):
                out.append(self._enrich_rel(rel))
        return out

    def get_timeline(
        self,
        entity_id: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        sd = parse_utc_datetime(start_date) if start_date else None
        ed = parse_utc_datetime(end_date) if end_date else None
        rows = []
        for evt in self.events.values():
            pids = evt.get("participant_ids", [])
            if entity_id and entity_id not in pids:
                continue
            et = parse_utc_datetime(evt["event_time"])
            if (sd is None or et >= sd) and (ed is None or et <= ed):
                rows.append(
                    {
                        **evt,
                        "participant_names": [
                            self.entities[pid]["name"] for pid in pids if pid in self.entities
                        ],
                        "location_or_target": (
                            self.entities[evt["target_entity_id"]]["name"]
                            if evt.get("target_entity_id") in self.entities
                            else None
                        ),
                    }
                )
        rows.sort(key=lambda e: e["event_time"])
        return rows[:limit]

    def get_graph(self, **_kwargs) -> Dict[str, Any]:
        nodes = list(self.entities.values())
        edges = [
            {
                **r,
                "source": r["source_id"],
                "target": r["target_id"],
            }
            for r in self.relationships.values()
        ]
        return {"nodes": nodes, "edges": edges}

    def get_dashboard_stats(self) -> Dict[str, int]:
        return {
            "documents_processed": len(self.documents),
            "entities_extracted": len(self.entities),
            "relationships_created": len(self.relationships),
            "events_identified": len(self.events),
            "investigations_count": 0,
        }


class HealthyStubNeo4j:
    def check_health(self):
        return "healthy", "Connected to stateful test repository"


def test_end_to_end_ingestion_to_graphrag_traceability(tmp_path: Path) -> None:
    """Verify full flow: upload multi-format records -> ingest -> temporal graph -> GraphRAG -> traceable evidence."""
    repo = StatefulInMemoryGraphRepository()
    doc_store = DocumentStore(tmp_path / "uploads", tmp_path / "processed" / "docs.json")
    inv_store = InvestigationStore(tmp_path / "processed" / "invs.json")
    settings = Settings(LLM_API_KEY="")
    reasoning = TemporalReasoningService(repo)  # type: ignore[arg-type]
    engine = GraphRAGEngine(
        repository=repo,  # type: ignore[arg-type]
        reasoning_service=reasoning,
        document_store=doc_store,
        investigation_store=inv_store,
        settings=settings,
    )
    pipeline = IngestionPipeline(store=doc_store, repository=repo, settings=settings)  # type: ignore[arg-type]

    # Step 1: Upload and process January-March HR CSV
    hr_csv = (
        b"employee,department,rel_type,valid_from,role,description\n"
        b"Employee A,Finance Department,WORKS_IN,2026-01-10,Financial Analyst,Onboarded to Finance\n"
        b"Employee A,IT Department,WORKS_IN,2026-03-01,Systems Specialist,Transferred to IT\n"
    )
    up1 = doc_store.save_upload("hr_q1.csv", hr_csv, source_system="HRIS")
    proc1 = pipeline.process_document(up1.id)
    assert proc1.status == "completed"

    # Step 2: Upload and process April-June Project Alpha memo TXT
    memo_txt = (
        b"On April 5, 2026, Employee A joined Project Alpha as Contributor.\n"
        b"On June 1, 2026, Employee A became Project Lead of Project Alpha.\n"
    )
    up2 = doc_store.save_upload("alpha_memo.txt", memo_txt, source_system="PMO")
    proc2 = pipeline.process_document(up2.id)
    assert proc2.status == "completed"

    # Step 3: Verify historical preservation (both Finance and IT WORKS_IN edges exist, Finance closed at Mar 1)
    hist = repo.get_entity_with_history("emp_employee_a")
    assert hist is not None
    works_in = [r for r in hist["relationships"] if r["rel_type"] == "WORKS_IN"]
    assert len(works_in) == 2
    fin_edge = next(r for r in works_in if r["target_id"] == "dept_finance_department")
    assert fin_edge["valid_to"] == "2026-03-01T00:00:00Z"

    # Step 4: Verify GraphRAG retrieval and full source traceability via FastAPI
    app.dependency_overrides[get_document_store] = lambda: doc_store
    app.dependency_overrides[get_graph_repository] = lambda: repo
    app.dependency_overrides[get_graphrag_engine] = lambda: engine
    app.dependency_overrides[get_investigation_store] = lambda: inv_store
    app.dependency_overrides[get_neo4j_manager] = lambda: HealthyStubNeo4j()

    try:
        client = TestClient(app)

        # Query February department
        feb_q = client.post(
            "/api/investigations/query",
            json={"question": "Which department did Employee A belong to in February?"},
        )
        assert feb_q.status_code == 200
        feb_data = feb_q.json()
        assert "Finance Department" in feb_data["answer"]
        assert up1.id in feb_data["source_documents"]
        assert any(
            ev["source_document"] == up1.id and ev["document_filename"] == "hr_q1.csv"
            for ev in feb_data["evidence"]
        )

        # Query April-to-June Project Alpha change
        cmp_q = client.post(
            "/api/investigations/query",
            json={"question": "Compare Employee A's responsibilities in April and June."},
        )
        assert cmp_q.status_code == 200
        cmp_data = cmp_q.json()
        assert cmp_data["status"] == "completed"
        assert "Project Lead" in cmp_data["answer"]
        assert up2.id in cmp_data["source_documents"]

        # Dashboard stats reflect both documents and both saved investigations
        stats = client.get("/api/dashboard/stats").json()
        assert stats["documents_processed"] == 2
        assert stats["investigations_count"] == 2
    finally:
        app.dependency_overrides.clear()
