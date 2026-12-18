from typing import Optional
from fastapi import APIRouter, Body, Depends, File, Form, HTTPException, UploadFile, status

from app.api.deps import get_document_store, get_ingestion_pipeline
from app.core.config import Settings, get_settings
from app.schemas.document import (
    DeleteDocumentResponse,
    DocumentListResponse,
    DocumentRecord,
    DocumentSummary,
    DocumentUploadResponse,
    ProcessDocumentRequest,
    ProcessDocumentResponse,
)
from app.services.document_store import DocumentStore, DocumentValidationError
from app.services.ingestion_pipeline import IngestionPipeline

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/upload",
    response_model=DocumentUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and validate an enterprise document (PDF, CSV, JSON, TXT)",
)
async def upload_document(
    file: UploadFile = File(...),
    source_system: str = Form(default="manual_upload"),
    store: DocumentStore = Depends(get_document_store),
    settings: Settings = Depends(get_settings),
) -> DocumentUploadResponse:
    content = await file.read()
    try:
        record = store.save_upload(
            filename=file.filename or "",
            content=content,
            max_size_mb=settings.max_upload_size_mb,
            source_system=source_system,
        )
    except DocumentValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    summary = DocumentSummary(
        id=record.id,
        filename=record.filename,
        doc_type=record.doc_type,
        size_bytes=record.size_bytes,
        sha256=record.sha256,
        source_system=record.source_system,
        status=record.status,
        uploaded_at=record.uploaded_at,
        processed_at=record.processed_at,
        chunk_count=record.chunk_count,
        entity_count=record.entity_count,
        relationship_count=record.relationship_count,
        event_count=record.event_count,
        graph_persisted=record.graph_persisted,
        error_message=record.error_message,
    )
    return DocumentUploadResponse(
        document=summary,
        message=f"Document '{record.filename}' uploaded and validated.",
    )


@router.get(
    "",
    response_model=DocumentListResponse,
    summary="List uploaded enterprise documents and processing status",
)
async def list_documents(
    store: DocumentStore = Depends(get_document_store),
) -> DocumentListResponse:
    items = store.list_documents()
    return DocumentListResponse(items=items, total=len(items))


@router.get(
    "/{document_id}",
    response_model=DocumentRecord,
    summary="Get document metadata, chunks preview, extracted items, and processing logs",
)
async def get_document(
    document_id: str,
    store: DocumentStore = Depends(get_document_store),
) -> DocumentRecord:
    record = store.get_document(document_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found.")
    return record


@router.post(
    "/{document_id}/process",
    response_model=ProcessDocumentResponse,
    summary="Run the temporal extraction and graph construction pipeline on an uploaded document",
)
async def process_document(
    document_id: str,
    payload: Optional[ProcessDocumentRequest] = Body(default=None),
    pipeline: IngestionPipeline = Depends(get_ingestion_pipeline),
) -> ProcessDocumentResponse:
    use_llm = payload.use_llm if payload else False
    try:
        updated = pipeline.process_document(document_id, use_llm=use_llm)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    msg = (
        f"Document '{updated.filename}' processed successfully."
        if updated.status == "completed"
        else f"Document '{updated.filename}' processing failed: {updated.error_message}"
    )
    return ProcessDocumentResponse(document=updated, message=msg)


@router.delete(
    "/{document_id}",
    response_model=DeleteDocumentResponse,
    summary="Delete an uploaded document and its local metadata",
)
async def delete_document(
    document_id: str,
    store: DocumentStore = Depends(get_document_store),
) -> DeleteDocumentResponse:
    deleted = store.delete_document(document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found.")
    return DeleteDocumentResponse(
        deleted_id=document_id,
        message=f"Document '{document_id}' deleted.",
    )
