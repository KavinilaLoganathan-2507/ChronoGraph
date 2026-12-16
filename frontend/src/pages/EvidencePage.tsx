import { FileSearch } from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';

export function EvidencePage() {
  return (
    <EmptyState
      badge="Planned: Phase 5 & Phase 6"
      icon={<FileSearch className="h-6 w-6" />}
      title="Evidence & Source Viewer"
      description="Verify extracted passages, entity resolutions, event timestamps, and validation statuses linked to every investigation answer."
    />
  );
}
