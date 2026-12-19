from typing import Any, Dict, List, Optional

from app.graph.schema import normalize_entity_name
from app.services.seed_service import DEFAULT_DATASET_PATH, load_synthetic_dataset
from app.temporal.clock import parse_utc_datetime
from app.temporal.reasoning_service import TemporalReasoningService


class InMemoryDatasetRepository:
    """Deterministic in-memory GraphRepository backed by synthetic_enterprise_dataset.json."""

    def __init__(self) -> None:
        data = load_synthetic_dataset(DEFAULT_DATASET_PATH)
        self.entities = {e["id"]: e for e in data["entities"]}
        self.relationships = data["relationships"]
        self.events = data["events"]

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

    def get_entity_with_history(self, entity_id: str) -> Optional[Dict[str, Any]]:
        ent = self.entities.get(entity_id)
        if not ent:
            return None
        formatted_ent = {
            **ent,
            "normalized_name": normalize_entity_name(ent["name"]),
            "recorded_at": "2026-08-15T10:00:00Z",
        }
        rels = [
            self._enrich_rel(r)
            for r in self.relationships
            if r["source_id"] == entity_id or r["target_id"] == entity_id
        ]
        rels.sort(key=lambda r: (r.get("valid_from") or "", r.get("event_time") or ""))
        return {"entity": formatted_ent, "relationships": rels}

    def get_relationships_at_time(self, entity_id: str, at_time: str) -> List[Dict[str, Any]]:
        target_dt = parse_utc_datetime(at_time)
        active = []
        for rel in self.relationships:
            if rel["source_id"] != entity_id and rel["target_id"] != entity_id:
                continue
            vf = parse_utc_datetime(rel["valid_from"]) if rel.get("valid_from") else None
            vt = parse_utc_datetime(rel["valid_to"]) if rel.get("valid_to") else None
            if (vf is None or vf <= target_dt) and (vt is None or vt > target_dt):
                active.append(self._enrich_rel(rel))
        active.sort(key=lambda r: r.get("valid_from") or "")
        return active

    def get_relationships_in_range(
        self,
        entity_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        start_dt = parse_utc_datetime(start_date) if start_date else None
        end_dt = parse_utc_datetime(end_date) if end_date else None
        matched = []
        for rel in self.relationships:
            if rel["source_id"] != entity_id and rel["target_id"] != entity_id:
                continue
            vf = parse_utc_datetime(rel["valid_from"]) if rel.get("valid_from") else None
            vt = parse_utc_datetime(rel["valid_to"]) if rel.get("valid_to") else None
            if (start_dt is None or vt is None or vt > start_dt) and (
                end_dt is None or vf is None or vf <= end_dt
            ):
                matched.append(self._enrich_rel(rel))
        matched.sort(key=lambda r: r.get("valid_from") or "")
        return matched

    def get_facts_recorded_in_range(
        self,
        entity_id: str,
        recorded_start: Optional[str] = None,
        recorded_end: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        rs = parse_utc_datetime(recorded_start) if recorded_start else None
        re_ = parse_utc_datetime(recorded_end) if recorded_end else None
        matched = []
        for rel in self.relationships:
            if rel["source_id"] != entity_id and rel["target_id"] != entity_id:
                continue
            rec = parse_utc_datetime(rel["recorded_at"])
            if (rs is None or rec >= rs) and (re_ is None or rec <= re_):
                matched.append(self._enrich_rel(rel))
        return matched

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
        for evt in self.events:
            if entity_id and entity_id not in evt.get("participant_ids", []):
                continue
            et = parse_utc_datetime(evt["event_time"])
            if (sd is None or et >= sd) and (ed is None or et <= ed):
                rows.append(
                    {
                        **evt,
                        "participant_names": [
                            self.entities[pid]["name"] for pid in evt.get("participant_ids", [])
                        ],
                        "location_or_target": (
                            self.entities[evt["target_entity_id"]]["name"]
                            if evt.get("target_entity_id")
                            else None
                        ),
                    }
                )
        rows.sort(key=lambda e: e["event_time"])
        return rows[:limit]


def test_employee_a_department_transfer_feb_vs_mar() -> None:
    service = TemporalReasoningService(InMemoryDatasetRepository())  # type: ignore[arg-type]

    feb_state = service.get_state_at_time("emp_01", "2026-02-15")
    assert feb_state is not None
    assert feb_state.departments == ["Finance Department (Financial Analyst)"]

    comparison = service.compare_periods("emp_01", "2026-02-15", "2026-03-15")
    assert comparison is not None
    assert comparison.has_supported_changes is True
    assert any(
        c.change_kind == "department_transfer"
        and "Finance Department -> IT Department" in c.target_name
        and "doc_hr_ledger_2026" in c.source_documents
        for c in comparison.changes
    )


def test_employee_a_project_alpha_apr_vs_jun() -> None:
    service = TemporalReasoningService(InMemoryDatasetRepository())  # type: ignore[arg-type]
    comparison = service.compare_periods("emp_01", "2026-04-15", "2026-06-15")
    assert comparison is not None
    assert comparison.has_supported_changes is True

    role_change = next(
        c for c in comparison.changes if c.change_kind == "role_changed" and c.target_id == "proj_alpha"
    )
    assert role_change.before_role == "Contributor"
    assert role_change.after_role == "Project Lead"
    assert "doc_project_roster_2026" in role_change.source_documents
    assert "doc_exec_change_memos_2026" in role_change.source_documents

    manages_added = next(
        c for c in comparison.changes if c.change_kind == "added" and c.rel_type == "MANAGES"
    )
    assert manages_added.target_id == "proj_alpha"


def test_no_false_change_inferred_when_state_is_stable() -> None:
    service = TemporalReasoningService(InMemoryDatasetRepository())  # type: ignore[arg-type]
    comparison = service.compare_periods("emp_05", "2026-02-01", "2026-06-01")
    assert comparison is not None
    assert comparison.has_supported_changes is False
    assert comparison.changes == []
    assert "No supported responsibility or membership changes" in comparison.summary


def test_insufficient_evidence_when_period_predates_records() -> None:
    service = TemporalReasoningService(InMemoryDatasetRepository())  # type: ignore[arg-type]
    comparison = service.compare_periods("emp_01", "2025-11-01", "2025-12-01")
    assert comparison is not None
    assert comparison.has_supported_changes is False
    assert "No supported relationships were recorded" in comparison.summary


def test_project_alpha_roster_april_vs_june() -> None:
    service = TemporalReasoningService(InMemoryDatasetRepository())  # type: ignore[arg-type]

    apr_roster = service.get_project_membership("proj_alpha", at_time="2026-04-15")
    assert apr_roster is not None
    apr_emp_ids = {(m.employee_id, m.rel_type, m.role) for m in apr_roster.memberships}
    assert ("emp_01", "ASSIGNED_TO", "Contributor") in apr_emp_ids
    assert ("emp_03", "ASSIGNED_TO", "Infrastructure Engineer") in apr_emp_ids
    assert ("emp_09", "ASSIGNED_TO", "Compliance Reviewer") in apr_emp_ids
    assert ("emp_02", "MANAGES", "Initial Project Lead") in apr_emp_ids

    jun_roster = service.get_project_membership("proj_alpha", at_time="2026-06-15")
    assert jun_roster is not None
    jun_managers = [m for m in jun_roster.memberships if m.rel_type == "MANAGES"]
    assert len(jun_managers) == 1
    assert jun_managers[0].employee_id == "emp_01"


def test_analyze_entity_history_and_recorded_at_separation() -> None:
    service = TemporalReasoningService(InMemoryDatasetRepository())  # type: ignore[arg-type]

    history = service.analyze_entity_history("emp_01")
    assert history is not None
    assert len(history.department_history) >= 2
    assert len(history.project_history) >= 2
    assert any(t.change_kind == "department_transfer" for t in history.detected_transitions)
    assert any(t.change_kind == "role_changed" for t in history.detected_transitions)
    assert [e.id for e in history.timeline_events] == ["evt_001", "evt_004", "evt_005", "evt_007"]

    # Historical facts (Jan-Jun) were recorded_at on August 15
    aug_recorded = service.get_facts_by_recorded_time(
        "emp_01",
        recorded_start="2026-08-01T00:00:00Z",
        recorded_end="2026-08-31T23:59:59Z",
    )
    assert aug_recorded is not None
    assert len(aug_recorded.facts) >= 5

    jan_recorded = service.get_facts_by_recorded_time(
        "emp_01",
        recorded_start="2026-01-01T00:00:00Z",
        recorded_end="2026-02-01T00:00:00Z",
    )
    assert jan_recorded is not None
    assert len(jan_recorded.facts) == 0
