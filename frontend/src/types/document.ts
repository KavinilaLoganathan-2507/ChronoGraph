export type ProcessingStatus = 'uploaded' | 'processing' | 'completed' | 'failed';

export interface ChunkPreview {
  chunk_id: string;
  index: number;
  char_start: number;
  char_end: number;
  preview: string;
}

export interface ExtractedEntity {
  id?: string | null;
  name: string;
  entity_type: string;
  description: string;
  source_document: string;
  confidence: number;
  validation_status: 'verified' | 'pending' | 'flagged';
}

export interface ExtractedRelationship {
  rel_id?: string | null;
  source_name: string;
  source_type: string;
  target_name: string;
  target_type: string;
  rel_type: string;
  role?: string | null;
  valid_from?: string | null;
  valid_to?: string | null;
  event_time?: string | null;
  source_document: string;
  evidence_passage: string;
  confidence: number;
  timestamp_missing: boolean;
}

export interface ExtractedEvent {
  id?: string | null;
  title: string;
  event_type: string;
  description: string;
  event_time?: string | null;
  timestamp_missing: boolean;
  participant_names: string[];
  target_name?: string | null;
  source_document: string;
  evidence_passage: string;
  confidence: number;
}

export interface ExtractionConflict {
  conflict_type: string;
  severity: 'warning' | 'error';
  message: string;
  related_ids: string[];
}

export interface DocumentSummary {
  id: string;
  filename: string;
  doc_type: string;
  size_bytes: number;
  sha256: string;
  source_system: string;
  status: ProcessingStatus;
  uploaded_at: string;
  processed_at?: string | null;
  chunk_count: number;
  entity_count: number;
  relationship_count: number;
  event_count: number;
  graph_persisted: boolean;
  error_message?: string | null;
}

export interface DocumentRecord extends DocumentSummary {
  page_count: number;
  row_count: number;
  extractor_mode?: string | null;
  processing_logs: string[];
  chunks: ChunkPreview[];
  extracted_entities: ExtractedEntity[];
  extracted_relationships: ExtractedRelationship[];
  extracted_events: ExtractedEvent[];
  conflicts: ExtractionConflict[];
}

export interface DocumentListResponse {
  items: DocumentSummary[];
  total: number;
}

export interface DocumentUploadResponse {
  document: DocumentSummary;
  message: string;
}

export interface ProcessDocumentResponse {
  document: DocumentRecord;
  message: string;
}

export interface DeleteDocumentResponse {
  deleted_id: string;
  message: string;
}
