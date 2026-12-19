from typing import Dict, List, Optional, Tuple

from app.repositories.graph_repository import GraphRepository
from app.schemas.graph import EntityNode, TemporalRelationship, TimelineEvent
from app.schemas.temporal import (
    DepartmentHistoryRecord,
    EntityHistoryAnalysisResponse,
    EntityStateSnapshot,
    PeriodComparisonResponse,
    ProjectMembershipRecord,
    ProjectRosterResponse,
    RecordedFactsResponse,
    ResponsibilityChange,
)
from app.temporal.clock import parse_utc_datetime


def _to_utc_iso(ts: str) -> str:
    return parse_utc_datetime(ts).isoformat().replace("+00:00", "Z")


class TemporalReasoningService:
    """Deterministic temporal reasoning over historical Neo4j graph facts.

    Strictly avoids inferring undocumented changes: every detected change is
    directly backed by retrieved relationships and source documents.
    """

    def __init__(self, repository: GraphRepository) -> None:
        self._repository = repository

    def get_state_at_time(
        self, entity_id: str, at_time: str
    ) -> Optional[EntityStateSnapshot]:
        """Reconstruct an entity's active roles, departments, and projects at a UTC instant."""
        detail = self._repository.get_entity_with_history(entity_id)
        if detail is None:
            return None

        at_iso = _to_utc_iso(at_time)
        rels_raw = self._repository.get_relationships_at_time(entity_id, at_iso)
        rels = [TemporalRelationship(**r) for r in rels_raw]

        departments = sorted(
            {
                f"{r.target_name} ({r.role})" if r.role else r.target_name
                for r in rels
                if r.source_id == entity_id
                and r.rel_type == "WORKS_IN"
                and r.target_type == "Department"
            }
        )
        projects = sorted(
            {
                f"{r.target_name} ({r.role})" if r.role else r.target_name
                for r in rels
                if r.source_id == entity_id
                and r.rel_type in {"ASSIGNED_TO", "MANAGES", "PARTICIPATED_IN"}
                and r.target_type == "Project"
            }
        )
        managed_targets = sorted(
            {
                r.target_name
                for r in rels
                if r.source_id == entity_id and r.rel_type == "MANAGES"
            }
        )
        connected_systems = sorted(
            {
                r.target_name
                for r in rels
                if r.source_id == entity_id and r.rel_type == "CONNECTED_TO"
            }
        )
        docs = sorted({r.source_document for r in rels if r.source_document})

        return EntityStateSnapshot(
            entity=EntityNode(**detail["entity"]),
            at_time=at_iso,
            active_relationships=rels,
            departments=departments,
            projects=projects,
            managed_targets=managed_targets,
            connected_systems=connected_systems,
            supporting_documents=docs,
        )

    def compare_periods(
        self,
        entity_id: str,
        time_a: str,
        time_b: str,
    ) -> Optional[PeriodComparisonResponse]:
        """Compare an entity's responsibilities and memberships between two UTC timestamps."""
        iso_a = _to_utc_iso(time_a)
        iso_b = _to_utc_iso(time_b)

        snap_a = self.get_state_at_time(entity_id, iso_a)
        if snap_a is None:
            return None
        snap_b = self.get_state_at_time(entity_id, iso_b)
        assert snap_b is not None

        changes: List[ResponsibilityChange] = []

        # Ignore redundant TRANSFERRED_TO edges when comparing active state; focus on state edges
        state_a = [
            r
            for r in snap_a.active_relationships
            if r.source_id == entity_id and r.rel_type != "TRANSFERRED_TO"
        ]
        state_b = [
            r
            for r in snap_b.active_relationships
            if r.source_id == entity_id and r.rel_type != "TRANSFERRED_TO"
        ]

        # 1. Detect department transfer explicitly if WORKS_IN targets differ
        depts_a = {r.target_id: r for r in state_a if r.rel_type == "WORKS_IN"}
        depts_b = {r.target_id: r for r in state_b if r.rel_type == "WORKS_IN"}

        if set(depts_a.keys()) != set(depts_b.keys()) and depts_a and depts_b:
            for tid, rel_a in depts_a.items():
                if tid not in depts_b:
                    # Find destination department in B
                    for new_tid, rel_b in depts_b.items():
                        if new_tid not in depts_a:
                            passages = [p for p in [rel_a.evidence_passage, rel_b.evidence_passage] if p]
                            docs = sorted(
                                {d for d in [rel_a.source_document, rel_b.source_document] if d}
                            )
                            changes.append(
                                ResponsibilityChange(
                                    change_kind="department_transfer",
                                    rel_type="WORKS_IN",
                                    target_id=rel_b.target_id,
                                    target_name=f"{rel_a.target_name} -> {rel_b.target_name}",
                                    target_type="Department",
                                    before_role=rel_a.role,
                                    after_role=rel_b.role,
                                    effective_from=rel_b.valid_from,
                                    effective_to=rel_b.valid_to,
                                    evidence_passages=passages,
                                    source_documents=docs,
                                )
                            )

        # 2. Index remaining (rel_type, target_id) excluding paired WORKS_IN transfers
        map_a: Dict[Tuple[str, str], TemporalRelationship] = {
            (r.rel_type, r.target_id): r for r in state_a
        }
        map_b: Dict[Tuple[str, str], TemporalRelationship] = {
            (r.rel_type, r.target_id): r for r in state_b
        }

        transferred_dept_ids = {
            c.target_id for c in changes if c.change_kind == "department_transfer"
        }

        for key in sorted(set(map_a.keys()) | set(map_b.keys())):
            rel_type, target_id = key
            if rel_type == "WORKS_IN" and changes and (
                target_id in depts_a and target_id not in depts_b
                or target_id in transferred_dept_ids
            ):
                continue

            in_a = map_a.get(key)
            in_b = map_b.get(key)

            if in_a and not in_b:
                changes.append(
                    ResponsibilityChange(
                        change_kind="removed",
                        rel_type=rel_type,
                        target_id=in_a.target_id,
                        target_name=in_a.target_name,
                        target_type=in_a.target_type,
                        before_role=in_a.role,
                        after_role=None,
                        effective_from=in_a.valid_from,
                        effective_to=in_a.valid_to,
                        evidence_passages=[in_a.evidence_passage] if in_a.evidence_passage else [],
                        source_documents=[in_a.source_document] if in_a.source_document else [],
                    )
                )
            elif in_b and not in_a:
                changes.append(
                    ResponsibilityChange(
                        change_kind="added",
                        rel_type=rel_type,
                        target_id=in_b.target_id,
                        target_name=in_b.target_name,
                        target_type=in_b.target_type,
                        before_role=None,
                        after_role=in_b.role,
                        effective_from=in_b.valid_from,
                        effective_to=in_b.valid_to,
                        evidence_passages=[in_b.evidence_passage] if in_b.evidence_passage else [],
                        source_documents=[in_b.source_document] if in_b.source_document else [],
                    )
                )
            elif in_a and in_b and (in_a.role or "") != (in_b.role or ""):
                passages = [p for p in [in_a.evidence_passage, in_b.evidence_passage] if p]
                docs = sorted({d for d in [in_a.source_document, in_b.source_document] if d})
                changes.append(
                    ResponsibilityChange(
                        change_kind="role_changed",
                        rel_type=rel_type,
                        target_id=in_b.target_id,
                        target_name=in_b.target_name,
                        target_type=in_b.target_type,
                        before_role=in_a.role,
                        after_role=in_b.role,
                        effective_from=in_b.valid_from,
                        effective_to=in_b.valid_to,
                        evidence_passages=passages,
                        source_documents=docs,
                    )
                )

        supporting_docs = sorted(
            set(snap_a.supporting_documents) | set(snap_b.supporting_documents)
        )
        has_changes = len(changes) > 0

        if not state_a and not state_b:
            summary = (
                f"No supported relationships were recorded for {snap_a.entity.name} "
                f"at {iso_a} or {iso_b}."
            )
        elif not has_changes:
            summary = (
                f"No supported responsibility or membership changes were found for "
                f"{snap_a.entity.name} between {iso_a} and {iso_b}."
            )
        else:
            parts = []
            for ch in changes:
                if ch.change_kind == "department_transfer":
                    parts.append(
                        f"transferred department ({ch.target_name}, role: {ch.before_role or 'N/A'} -> {ch.after_role or 'N/A'})"
                    )
                elif ch.change_kind == "role_changed":
                    parts.append(
                        f"role on {ch.target_name} ({ch.rel_type}) changed from {ch.before_role or 'N/A'} to {ch.after_role or 'N/A'}"
                    )
                elif ch.change_kind == "added":
                    role_txt = f" as {ch.after_role}" if ch.after_role else ""
                    parts.append(f"gained {ch.rel_type} {ch.target_name}{role_txt}")
                elif ch.change_kind == "removed":
                    role_txt = f" (was {ch.before_role})" if ch.before_role else ""
                    parts.append(f"ended {ch.rel_type} {ch.target_name}{role_txt}")
            summary = f"Between {iso_a} and {iso_b}, {snap_a.entity.name}: " + "; ".join(parts) + "."

        return PeriodComparisonResponse(
            entity=snap_a.entity,
            time_a=iso_a,
            time_b=iso_b,
            snapshot_a=snap_a,
            snapshot_b=snap_b,
            changes=changes,
            has_supported_changes=has_changes,
            summary=summary,
            supporting_documents=supporting_docs,
        )

    def analyze_entity_history(
        self,
        entity_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> Optional[EntityHistoryAnalysisResponse]:
        """Reconstruct department history, project memberships, role transitions, and event sequence."""
        detail = self._repository.get_entity_with_history(entity_id)
        if detail is None:
            return None

        entity = EntityNode(**detail["entity"])
        start_iso = _to_utc_iso(start_date) if start_date else None
        end_iso = _to_utc_iso(end_date) if end_date else None

        rels_raw = (
            self._repository.get_relationships_in_range(entity_id, start_iso, end_iso)
            if (start_iso or end_iso)
            else detail["relationships"]
        )
        rels = [TemporalRelationship(**r) for r in rels_raw]

        dept_history = [
            DepartmentHistoryRecord(
                rel_id=r.rel_id,
                department_id=r.target_id,
                department_name=r.target_name,
                rel_type=r.rel_type,
                role=r.role,
                valid_from=r.valid_from,
                valid_to=r.valid_to,
                event_time=r.event_time,
                source_document=r.source_document,
                evidence_passage=r.evidence_passage,
            )
            for r in rels
            if r.source_id == entity_id
            and r.rel_type in {"WORKS_IN", "TRANSFERRED_TO"}
            and r.target_type == "Department"
        ]

        proj_history = [
            ProjectMembershipRecord(
                rel_id=r.rel_id,
                employee_id=r.source_id,
                employee_name=r.source_name,
                project_id=r.target_id,
                project_name=r.target_name,
                rel_type=r.rel_type,
                role=r.role,
                valid_from=r.valid_from,
                valid_to=r.valid_to,
                event_time=r.event_time,
                source_document=r.source_document,
                evidence_passage=r.evidence_passage,
            )
            for r in rels
            if r.source_id == entity_id
            and r.rel_type in {"ASSIGNED_TO", "MANAGES", "PARTICIPATED_IN"}
            and r.target_type == "Project"
        ]

        # Detect chronological transitions directly from consecutive department/project records
        transitions: List[ResponsibilityChange] = []
        works_in_seq = [d for d in dept_history if d.rel_type == "WORKS_IN"]
        for prev_d, curr_d in zip(works_in_seq, works_in_seq[1:]):
            if prev_d.department_id != curr_d.department_id:
                transitions.append(
                    ResponsibilityChange(
                        change_kind="department_transfer",
                        rel_type="WORKS_IN",
                        target_id=curr_d.department_id,
                        target_name=f"{prev_d.department_name} -> {curr_d.department_name}",
                        target_type="Department",
                        before_role=prev_d.role,
                        after_role=curr_d.role,
                        effective_from=curr_d.valid_from,
                        effective_to=curr_d.valid_to,
                        evidence_passages=[
                            p for p in [prev_d.evidence_passage, curr_d.evidence_passage] if p
                        ],
                        source_documents=sorted(
                            {d for d in [prev_d.source_document, curr_d.source_document] if d}
                        ),
                    )
                )

        by_project: Dict[str, List[ProjectMembershipRecord]] = {}
        for p in proj_history:
            if p.rel_type == "ASSIGNED_TO":
                by_project.setdefault(p.project_id, []).append(p)
        for p_recs in by_project.values():
            for prev_p, curr_p in zip(p_recs, p_recs[1:]):
                if (prev_p.role or "") != (curr_p.role or ""):
                    transitions.append(
                        ResponsibilityChange(
                            change_kind="role_changed",
                            rel_type="ASSIGNED_TO",
                            target_id=curr_p.project_id,
                            target_name=curr_p.project_name,
                            target_type="Project",
                            before_role=prev_p.role,
                            after_role=curr_p.role,
                            effective_from=curr_p.valid_from,
                            effective_to=curr_p.valid_to,
                            evidence_passages=[
                                x for x in [prev_p.evidence_passage, curr_p.evidence_passage] if x
                            ],
                            source_documents=sorted(
                                {d for d in [prev_p.source_document, curr_p.source_document] if d}
                            ),
                        )
                    )

        timeline_rows = self._repository.get_timeline(
            entity_id=entity_id,
            start_date=start_iso,
            end_date=end_iso,
        )
        timeline_events = [TimelineEvent(**row) for row in timeline_rows]

        summary = (
            f"{entity.name}: {len(dept_history)} department record(s), "
            f"{len(proj_history)} project membership/management record(s), "
            f"{len(transitions)} documented transition(s), and "
            f"{len(timeline_events)} timeline event(s)."
        )

        return EntityHistoryAnalysisResponse(
            entity=entity,
            start_date=start_iso,
            end_date=end_iso,
            department_history=dept_history,
            project_history=proj_history,
            detected_transitions=transitions,
            timeline_events=timeline_events,
            summary=summary,
        )

    def get_project_membership(
        self,
        project_id: str,
        at_time: Optional[str] = None,
    ) -> Optional[ProjectRosterResponse]:
        """Reconstruct project membership history or point-in-time roster."""
        detail = self._repository.get_entity_with_history(project_id)
        if detail is None:
            return None

        project = EntityNode(**detail["entity"])
        at_iso = _to_utc_iso(at_time) if at_time else None

        rels_raw = (
            self._repository.get_relationships_at_time(project_id, at_iso)
            if at_iso
            else detail["relationships"]
        )
        rels = [TemporalRelationship(**r) for r in rels_raw]

        memberships = [
            ProjectMembershipRecord(
                rel_id=r.rel_id,
                employee_id=r.source_id,
                employee_name=r.source_name,
                project_id=r.target_id,
                project_name=r.target_name,
                rel_type=r.rel_type,
                role=r.role,
                valid_from=r.valid_from,
                valid_to=r.valid_to,
                event_time=r.event_time,
                source_document=r.source_document,
                evidence_passage=r.evidence_passage,
            )
            for r in rels
            if r.target_id == project_id
            and r.rel_type in {"ASSIGNED_TO", "MANAGES", "PARTICIPATED_IN"}
        ]
        docs = sorted({m.source_document for m in memberships if m.source_document})

        return ProjectRosterResponse(
            project=project,
            at_time=at_iso,
            memberships=memberships,
            supporting_documents=docs,
        )

    def get_facts_by_recorded_time(
        self,
        entity_id: str,
        recorded_start: Optional[str] = None,
        recorded_end: Optional[str] = None,
    ) -> Optional[RecordedFactsResponse]:
        """Retrieve facts filtered by system ingestion time (recorded_at)."""
        detail = self._repository.get_entity_with_history(entity_id)
        if detail is None:
            return None

        start_iso = _to_utc_iso(recorded_start) if recorded_start else None
        end_iso = _to_utc_iso(recorded_end) if recorded_end else None

        rows = self._repository.get_facts_recorded_in_range(
            entity_id=entity_id,
            recorded_start=start_iso,
            recorded_end=end_iso,
        )
        return RecordedFactsResponse(
            entity_id=entity_id,
            recorded_start=start_iso,
            recorded_end=end_iso,
            facts=[TemporalRelationship(**r) for r in rows],
        )
