from typing import List, Literal, Optional
from pydantic import BaseModel, Field

EntityTypeLiteral = Literal[
    "Employee",
    "Department",
    "Project",
    "Organization",
    "System",
    "Location",
]

RelationshipTypeLiteral = Literal[
    "WORKS_IN",
    "ASSIGNED_TO",
    "MANAGES",
    "MEMBER_OF",
    "PARTICIPATED_IN",
    "TRANSFERRED_TO",
    "CONNECTED_TO",
    "LOCATED_IN",
]


class ExtractedEntity(BaseModel):
    """Structured entity output prior to graph persistence."""

    id: Optional[str] = None
    name: str = Field(..., min_length=1)
    entity_type: EntityTypeLiteral
    description: str = ""
    source_document: str
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    validation_status: Literal["verified", "pending", "flagged"] = "verified"


class ExtractedRelationship(BaseModel):
    """Structured temporal relationship output."""

    rel_id: Optional[str] = None
    source_name: str = Field(..., min_length=1)
    source_type: EntityTypeLiteral
    target_name: str = Field(..., min_length=1)
    target_type: EntityTypeLiteral
    rel_type: RelationshipTypeLiteral
    role: Optional[str] = None
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    event_time: Optional[str] = None
    source_document: str
    evidence_passage: str = Field(..., min_length=1)
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    timestamp_missing: bool = False


class ExtractedEvent(BaseModel):
    """Structured enterprise event output."""

    id: Optional[str] = None
    title: str = Field(..., min_length=1)
    event_type: str = Field(default="enterprise_event")
    description: str = ""
    event_time: Optional[str] = None
    timestamp_missing: bool = False
    participant_names: List[str] = Field(default_factory=list)
    target_name: Optional[str] = None
    source_document: str
    evidence_passage: str = Field(..., min_length=1)
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)


class ExtractionConflict(BaseModel):
    """Conflict or ambiguity detected during validation."""

    conflict_type: str
    severity: Literal["warning", "error"] = "warning"
    message: str
    related_ids: List[str] = Field(default_factory=list)


class ExtractionBundle(BaseModel):
    """Validated bundle of entities, temporal relationships, events, and conflicts."""

    source_document: str
    entities: List[ExtractedEntity] = Field(default_factory=list)
    relationships: List[ExtractedRelationship] = Field(default_factory=list)
    events: List[ExtractedEvent] = Field(default_factory=list)
    conflicts: List[ExtractionConflict] = Field(default_factory=list)
