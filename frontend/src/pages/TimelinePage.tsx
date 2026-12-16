import { Clock } from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';

export function TimelinePage() {
  return (
    <EmptyState
      badge="Planned: Phase 4 & Phase 6"
      icon={<Clock className="h-6 w-6" />}
      title="Chronological Timeline Explorer"
      description="Trace chronological enterprise events, department transfers, role transitions, and historical state reconstruction in UTC."
    />
  );
}
