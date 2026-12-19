from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.graph import EntityNode, TemporalRelationship, TimelineEvent


ChangeKind = Literal[
    "department_transfer",
    "role_changed",
    "added",
    "removed",
    "unchanged",
]


class EntityStateSnapshot(BaseModel):
    """Point-in-time reconstruction of an entity's valid relationships at a UTC instant."""

    entity: EntityNode
    at_time: str
    active_relationships: List[TemporalRelationship] = Field(default_factory=list)
    departments: List[str] = Field(default_factory=list)
    projects: List[str] = Field(default_factory=list)
    managed_targets: List[str] = Field(default_factory=list)
    connected_systems: List[str] = Field(default_factory=list)
    supporting_documents: List[str] = Field(default_factory=list)


class ResponsibilityChange(BaseModel):
    """Evidence-backed change detected between two timestamps."""

    change_kind: ChangeKind
    rel_type: str
    target_id: str
    target_name: str
    target_type: str
    before_role: Optional[str] = None
    after_role: Optional[str] = None
    effective_from: Optional[str] = None
    effective_to: Optional[str] = None
    evidence_passages: List[str] = Field(default_factory=list)
    source_documents: List[str] = Field(default_factory=list)


class PeriodComparisonResponse(BaseModel):
    """Before-and-after historical comparison between two UTC timestamps."""

    entity: EntityNode
    time_a: str
    time_b: str
    snapshot_a: EntityStateSnapshot
    snapshot_b: EntityStateSnapshot
    changes: List[ResponsibilityChange] = Field(default_factory=list)
    has_supported_changes: bool
    summary: str
    supporting_documents: List[str] = Field(default_factory=list)


class DepartmentHistoryRecord(BaseModel):
    """Historical department membership entry."""

    rel_id: str
    department_id: str
    department_name: str
    rel_type: str
    role: Optional[str] = None
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    event_time: Optional[str] = None
    source_document: Optional[str] = None
    evidence_passage: Optional[str] = None


class ProjectMembershipRecord(BaseModel):
    """Historical or active project membership/leadership entry."""

    rel_id: str
    employee_id: str
    employee_name: str
    project_id: str
    project_name: str
    rel_type: str
    role: Optional[str] = None
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    event_time: Optional[str] = None
    source_document: Optional[str] = None
    evidence_passage: Optional[str] = None


class EntityHistoryAnalysisResponse(BaseModel):
    """Full chronological reconstruction of an entity's roles, departments, projects, and events."""

    entity: EntityNode
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    department_history: List[DepartmentHistoryRecord] = Field(default_factory=list)
    project_history: List[ProjectMembershipRecord] = Field(default_factory=list)
    detected_transitions: List[ResponsibilityChange] = Field(default_factory=list)
    timeline_events: List[TimelineEvent] = Field(default_factory=list)
    summary: str


class ProjectRosterResponse(BaseModel):
    """Project membership reconstruction (full history or point-in-time)."""

    project: EntityNode
    at_time: Optional[str] = None
    memberships: List[ProjectMembershipRecord] = Field(default_factory=list)
    supporting_documents: List[str] = Field(default_factory=list)


class RecordedFactsResponse(BaseModel):
    """Facts filtered by system ingestion time (recorded_at) rather than valid_from."""

    entity_id: str
    recorded_start: Optional[str] = None
    recorded_end: Optional[str] = None
    facts: List[TemporalRelationship] = Field(default_factory=list)
