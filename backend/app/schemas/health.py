from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


ComponentState = Literal["healthy", "not_configured", "pending_integration", "unavailable"]


class ComponentStatus(BaseModel):
    """Status details for an individual subsystem."""

    status: ComponentState
    detail: str


class HealthComponents(BaseModel):
    """Health breakdown across core platform subsystems."""

    api: ComponentStatus
    neo4j: ComponentStatus
    llm_provider: ComponentStatus


class HealthResponse(BaseModel):
    """Response payload for GET /api/health."""

    status: Literal["ok", "degraded"]
    service: str
    title: str = Field(default="Temporal GraphRAG for Enterprise Forensics")
    version: str
    environment: str
    auth_mode: str = Field(
        default="local_mvp_no_auth",
        description="Phase 1 MVP runs locally without authentication enabled.",
    )
    timestamp_utc: datetime
    components: HealthComponents
