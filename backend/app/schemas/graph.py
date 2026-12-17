from typing import List, Optional
from pydantic import BaseModel, Field


class EntityNode(BaseModel):
    """Domain entity stored in the Neo4j Temporal Knowledge Graph."""

    id: str
    name: str
    normalized_name: str
    entity_type: str
    description: str = ""
    source_document: Optional[str] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    validation_status: str = "verified"
    recorded_at: Optional[str] = None


class TemporalRelationship(BaseModel):
    """Temporal edge between two entities with strict validity & provenance metadata."""

    rel_id: str
    source_id: str
    source_name: str
    source_type: str
    target_id: str
    target_name: str
    target_type: str
    rel_type: str
    role: Optional[str] = None
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    event_time: Optional[str] = None
    recorded_at: Optional[str] = None
    source_document: Optional[str] = None
    evidence_passage: Optional[str] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class EntityListResponse(BaseModel):
    """Paginated list of graph entities."""

    items: List[EntityNode]
    total: int
    limit: int
    offset: int


class EntityDetailResponse(BaseModel):
    """Entity profile together with its full historical relationships."""

    entity: EntityNode
    relationships: List[TemporalRelationship]


class GraphNode(BaseModel):
    """Graph visualization node."""

    id: str
    name: str
    entity_type: str
    description: str = ""
    source_document: Optional[str] = None
    confidence: float = 1.0
    validation_status: str = "verified"


class GraphEdge(BaseModel):
    """Graph visualization edge carrying temporal bounds and evidence."""

    rel_id: str
    source: str
    target: str
    rel_type: str
    role: Optional[str] = None
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    event_time: Optional[str] = None
    recorded_at: Optional[str] = None
    source_document: Optional[str] = None
    evidence_passage: Optional[str] = None
    confidence: float = 1.0


class GraphResponse(BaseModel):
    """Subgraph payload returned by /api/graph."""

    nodes: List[GraphNode]
    edges: List[GraphEdge]
    total_nodes: int
    total_edges: int


class NeighborhoodResponse(BaseModel):
    """Entity neighborhood subgraph response."""

    center_entity_id: str
    at_time: Optional[str] = None
    nodes: List[GraphNode]
    edges: List[GraphEdge]


class TimelineEvent(BaseModel):
    """Chronological enterprise event with linked entity IDs and source passage."""

    id: str
    title: str
    event_type: str
    description: str
    event_time: str
    recorded_at: Optional[str] = None
    source_document: Optional[str] = None
    evidence_passage: Optional[str] = None
    confidence: float = 1.0
    participant_ids: List[str] = Field(default_factory=list)
    participant_names: List[str] = Field(default_factory=list)
    location_or_target: Optional[str] = None


class TimelineResponse(BaseModel):
    """Chronological list of enterprise events."""

    events: List[TimelineEvent]
    total: int


class DashboardStatsResponse(BaseModel):
    """Real-time counters queried directly from Neo4j."""

    documents_processed: int
    entities_extracted: int
    relationships_created: int
    events_identified: int
    investigations_count: int
    neo4j_status: str
    neo4j_detail: str


class ActivityItem(BaseModel):
    """Recent graph activity entry derived from stored events."""

    id: str
    kind: str
    title: str
    description: str
    event_time: Optional[str] = None
    recorded_at: Optional[str] = None
    source_document: Optional[str] = None


class DashboardActivityResponse(BaseModel):
    """Recent activity feed from the graph database."""

    items: List[ActivityItem]
    total: int
