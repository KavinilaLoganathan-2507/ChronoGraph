import type { EntityNode, TemporalRelationship } from './graph';
import type { ResponsibilityChange } from './investigation';

export interface EntityStateSnapshot {
  entity: EntityNode;
  at_time: string;
  active_relationships: TemporalRelationship[];
  departments: string[];
  projects: string[];
  managed_targets: string[];
  connected_systems: string[];
  supporting_documents: string[];
}

export interface PeriodComparisonResponse {
  entity: EntityNode;
  time_a: string;
  time_b: string;
  snapshot_a: EntityStateSnapshot;
  snapshot_b: EntityStateSnapshot;
  changes: ResponsibilityChange[];
  has_supported_changes: boolean;
  summary: string;
  supporting_documents: string[];
}
