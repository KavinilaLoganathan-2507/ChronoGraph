export interface DashboardStatsResponse {
  documents_processed: number;
  entities_extracted: number;
  relationships_created: number;
  events_identified: number;
  investigations_count: number;
  neo4j_status: string;
  neo4j_detail: string;
}

export interface ActivityItem {
  id: string;
  kind: string;
  title: string;
  description: string;
  event_time: string | null;
  recorded_at: string | null;
  source_document: string | null;
}

export interface DashboardActivityResponse {
  items: ActivityItem[];
  total: number;
}
