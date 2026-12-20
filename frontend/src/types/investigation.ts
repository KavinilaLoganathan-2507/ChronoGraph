import type {
  EntityNode,
  TemporalRelationship,
  TimelineEvent,
} from './graph';

export interface TemporalIntent {
  mode:
    | 'point_in_time'
    | 'comparison'
    | 'time_range'
    | 'recorded_time'
    | 'all_history';
  target_time?: string | null;
  compare_time_a?: string | null;
  compare_time_b?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  extracted_expressions: string[];
}

export interface QuestionUnderstanding {
  question: string;
  intent_type: string;
  identified_entities: EntityNode[];
  temporal_intent: TemporalIntent;
  needs_clarification: boolean;
  clarification_question?: string | null;
}

export interface ResponsibilityChange {
  change_kind:
    | 'department_transfer'
    | 'role_changed'
    | 'added'
    | 'removed'
    | 'unchanged';
  rel_type: string;
  target_id: string;
  target_name: string;
  target_type: string;
  before_role?: string | null;
  after_role?: string | null;
  effective_from?: string | null;
  effective_to?: string | null;
  evidence_passages: string[];
  source_documents: string[];
}

export interface EvidenceItem {
  evidence_id: string;
  kind: 'relationship' | 'event' | 'semantic_chunk';
  title: string;
  source_document?: string | null;
  document_filename?: string | null;
  evidence_passage: string;
  valid_from?: string | null;
  valid_to?: string | null;
  event_time?: string | null;
  recorded_at?: string | null;
  confidence: number;
}

export interface InvestigationQueryRequest {
  question: string;
  use_llm?: boolean;
  max_results?: number;
  include_semantic?: boolean;
}

export interface InvestigationRecord {
  id: string;
  question: string;
  created_at: string;
  status: 'completed' | 'clarification_needed' | 'insufficient_evidence';
  answer_mode:
    | 'llm'
    | 'deterministic_grounded'
    | 'clarification'
    | 'insufficient_evidence';
  llm_provider: string;
  llm_model: string;
  answer: string;
  confidence: number;
  limitations: string[];
  understanding: QuestionUnderstanding;
  relevant_relationships: TemporalRelationship[];
  relevant_events: TimelineEvent[];
  changes_detected: ResponsibilityChange[];
  evidence: EvidenceItem[];
  source_documents: string[];
  follow_up_questions: string[];
  retrieval_summary: string;
}

export interface InvestigationSummary {
  id: string;
  question: string;
  created_at: string;
  status: 'completed' | 'clarification_needed' | 'insufficient_evidence';
  answer_mode:
    | 'llm'
    | 'deterministic_grounded'
    | 'clarification'
    | 'insufficient_evidence';
  confidence: number;
  evidence_count: number;
  source_documents: string[];
}

export interface InvestigationListResponse {
  items: InvestigationSummary[];
  total: number;
}
