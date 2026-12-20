export interface EntityNode {
  id: string;
  name: string;
  normalized_name: string;
  entity_type: string;
  description: string;
  source_document?: string | null;
  confidence: number;
  validation_status: string;
  recorded_at?: string | null;
}

export interface TemporalRelationship {
  rel_id: string;
  source_id: string;
  source_name: string;
  source_type: string;
  target_id: string;
  target_name: string;
  target_type: string;
  rel_type: string;
  role?: string | null;
  valid_from?: string | null;
  valid_to?: string | null;
  event_time?: string | null;
  recorded_at?: string | null;
  source_document?: string | null;
  evidence_passage?: string | null;
  confidence: number;
}

export interface EntityListResponse {
  items: EntityNode[];
  total: number;
  limit: number;
  offset: number;
}

export interface EntityDetailResponse {
  entity: EntityNode;
  relationships: TemporalRelationship[];
}

export interface GraphNode {
  id: string;
  name: string;
  entity_type: string;
  description: string;
  source_document?: string | null;
  confidence: number;
  validation_status: string;
}

export interface GraphEdge {
  rel_id: string;
  source: string;
  target: string;
  rel_type: string;
  role?: string | null;
  valid_from?: string | null;
  valid_to?: string | null;
  event_time?: string | null;
  recorded_at?: string | null;
  source_document?: string | null;
  evidence_passage?: string | null;
  confidence: number;
}

export interface GraphResponse {
  nodes: GraphNode[];
  edges: GraphEdge[];
  total_nodes: number;
  total_edges: number;
}

export interface TimelineEvent {
  id: string;
  title: string;
  event_type: string;
  description: string;
  event_time: string;
  recorded_at?: string | null;
  source_document?: string | null;
  evidence_passage?: string | null;
  confidence: number;
  participant_ids: string[];
  participant_names: string[];
  location_or_target?: string | null;
}

export interface TimelineResponse {
  events: TimelineEvent[];
  total: number;
}
