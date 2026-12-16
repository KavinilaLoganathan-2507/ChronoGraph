import { FileText } from 'lucide-react';
import { EmptyState } from '../components/common/EmptyState';

export function DocumentsPage() {
  return (
    <EmptyState
      badge="Planned: Phase 3"
      icon={<FileText className="h-6 w-6" />}
      title="Document Management"
      description="Upload, validate, and track enterprise PDF, CSV, JSON, and TXT records with source metadata and processing status."
    />
  );
}
