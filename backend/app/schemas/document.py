from typing import List, Literal, Optional
from pydantic import BaseModel, Field

from app.extraction.schemas import (
    ExtractedEntity,
    ExtractedEvent,
    ExtractedRelationship,
    ExtractionConflict,
)

ProcessingStatus = Literal["uploaded", "processing", "completed", "failed"]


class ChunkPreview(BaseModel):
    """Preview metadata for a cleaned text chunk."""

    chunk_id: str
    index: int
    char_start: int
    char_end: int
    preview: str


class DocumentRecord(BaseModel):
    """Stored metadata and processing audit state for an uploaded document."""

    id: str
    filename: str
    doc_type: str
    size_bytes: int
    sha256: str
    source_system: str = "manual_upload"
    status: ProcessingStatus = "uploaded"
    uploaded_at: str
    processed_at: Optional[str] = None
    page_count: int = 0
    row_count: int = 0
    chunk_count: int = 0
    entity_count: int = 0
    relationship_count: int = 0
    event_count: int = 0
    graph_persisted: bool = False
    extractor_mode: Optional[str] = None
    error_message: Optional[str] = None
    processing_logs: List[str] = Field(default_factory=list)
    chunks: List[ChunkPreview] = Field(default_factory=list)
    extracted_entities: List[ExtractedEntity] = Field(default_factory=list)
    extracted_relationships: List[ExtractedRelationship] = Field(default_factory=list)
    extracted_events: List[ExtractedEvent] = Field(default_factory=list)
    conflicts: List[ExtractionConflict] = Field(default_factory=list)


class DocumentSummary(BaseModel):
    """Compact document metadata for listing views."""

    id: str
    filename: str
    doc_type: str
    size_bytes: int
    sha256: str
    source_system: str
    status: ProcessingStatus
    uploaded_at: str
    processed_at: Optional[str] = None
    chunk_count: int = 0
    entity_count: int = 0
    relationship_count: int = 0
    event_count: int = 0
    graph_persisted: bool = False
    error_message: Optional[str] = None


class DocumentListResponse(BaseModel):
    """Response for GET /api/documents."""

    items: List[DocumentSummary]
    total: int


class DocumentUploadResponse(BaseModel):
    """Response for POST /api/documents/upload."""

    document: DocumentSummary
    message: str


class ProcessDocumentRequest(BaseModel):
    """Optional parameters for POST /api/documents/{document_id}/process."""

    use_llm: bool = False


class ProcessDocumentResponse(BaseModel):
    """Response for POST /api/documents/{document_id}/process."""

    document: DocumentRecord
    message: str


class DeleteDocumentResponse(BaseModel):
    """Response for DELETE /api/documents/{document_id}."""

    deleted_id: str
    message: str
