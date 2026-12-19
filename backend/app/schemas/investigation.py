from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from app.schemas.graph import EntityNode, TemporalRelationship, TimelineEvent
from app.schemas.temporal import ResponsibilityChange

TemporalIntentMode = Literal[
    "point_in_time",
    "comparison",
    "time_range",
    "recorded_time",
    "all_history",
]

QuestionIntentType = Literal[
    "state_at_time",
    "comparison",
    "membership",
    "timeline_events",
    "change_history",
    "provenance",
    "ambiguous",
]

InvestigationStatus = Literal[
    "completed",
    "clarification_needed",
    "insufficient_evidence",
]

AnswerMode = Literal[
    "llm",
    "deterministic_grounded",
    "clarification",
    "insufficient_evidence",
]


class TemporalIntent(BaseModel):
    """Structured temporal parameters extracted from an investigation question."""

    mode: TemporalIntentMode = "all_history"
    target_time: Optional[str] = None
    compare_time_a: Optional[str] = None
    compare_time_b: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    extracted_expressions: List[str] = Field(default_factory=list)


class QuestionUnderstanding(BaseModel):
    """Result of parsing entities, temporal intent, and ambiguity from a question."""

    question: str
    intent_type: QuestionIntentType
    identified_entities: List[EntityNode] = Field(default_factory=list)
    temporal_intent: TemporalIntent = Field(default_factory=TemporalIntent)
    needs_clarification: bool = False
    clarification_question: Optional[str] = None


class EvidenceItem(BaseModel):
    """Traceable source evidence unit backing an investigation answer."""

    evidence_id: str
    kind: Literal["relationship", "event", "semantic_chunk"]
    title: str
    source_document: Optional[str] = None
    document_filename: Optional[str] = None
    evidence_passage: str
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    event_time: Optional[str] = None
    recorded_at: Optional[str] = None
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class InvestigationQueryRequest(BaseModel):
    """Input payload for POST /api/investigations/query."""

    question: str = Field(..., min_length=2, max_length=2000)
    use_llm: bool = True
    max_results: int = Field(default=25, ge=1, le=100)
    include_semantic: bool = True


class InvestigationRecord(BaseModel):
    """Complete structured response and audit record for a GraphRAG investigation."""

    id: str
    question: str
    created_at: str
    status: InvestigationStatus
    answer_mode: AnswerMode
    llm_provider: str
    llm_model: str
    answer: str
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    limitations: List[str] = Field(default_factory=list)
    understanding: QuestionUnderstanding
    relevant_relationships: List[TemporalRelationship] = Field(default_factory=list)
    relevant_events: List[TimelineEvent] = Field(default_factory=list)
    changes_detected: List[ResponsibilityChange] = Field(default_factory=list)
    evidence: List[EvidenceItem] = Field(default_factory=list)
    source_documents: List[str] = Field(default_factory=list)
    follow_up_questions: List[str] = Field(default_factory=list)
    retrieval_summary: str = ""


class InvestigationSummary(BaseModel):
    """Compact investigation entry for listing history."""

    id: str
    question: str
    created_at: str
    status: InvestigationStatus
    answer_mode: AnswerMode
    confidence: float
    evidence_count: int
    source_documents: List[str] = Field(default_factory=list)


class InvestigationListResponse(BaseModel):
    """Response for GET /api/investigations."""

    items: List[InvestigationSummary]
    total: int
