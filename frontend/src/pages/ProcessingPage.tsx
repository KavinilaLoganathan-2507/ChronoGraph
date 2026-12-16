import { Cpu } from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';

export function ProcessingPage() {
  return (
    <EmptyState
      badge="Planned: Phase 3"
      icon={<Cpu className="h-6 w-6" />}
      title="Data Processing Pipeline"
      description="Monitor text extraction, chunking, entity and relationship extraction, temporal normalization, and ingestion audit logs."
    />
  );
}
