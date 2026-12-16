import { Search } from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';

export function InvestigationsPage() {
  return (
    <EmptyState
      badge="Planned: Phase 5 & Phase 6"
      icon={<Search className="h-6 w-6" />}
      title="GraphRAG Investigation Workspace"
      description="Ask natural-language forensic questions across time ranges and compare historical responsibilities with grounded source citations."
    />
  );
}
