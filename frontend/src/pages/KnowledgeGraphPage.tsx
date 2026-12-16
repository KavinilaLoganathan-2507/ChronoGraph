import { Network } from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';

export function KnowledgeGraphPage() {
  return (
    <EmptyState
      badge="Planned: Phase 6 (React Flow + Neo4j)"
      icon={<Network className="h-6 w-6" />}
      title="Temporal Knowledge Graph Explorer"
      description="Inspect interactive entity nodes, valid_from / valid_to relationships, date filters, and source provenance directly from Neo4j."
    />
  );
}
