export function formatUtcDate(iso?: string | null): string {
  if (!iso) return 'Present / Unbounded';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toISOString().replace('T', ' ').replace('.000Z', ' UTC').replace('Z', ' UTC');
}

export function formatShortDate(iso?: string | null): string {
  if (!iso) return 'Present';
  return iso.slice(0, 10);
}

export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function getEntityColor(entityType: string): {
  bg: string;
  border: string;
  text: string;
  hex: string;
} {
  switch (entityType) {
    case 'Employee':
      return {
        bg: 'bg-cyan-500/15',
        border: 'border-cyan-400/50',
        text: 'text-cyan-200',
        hex: '#06b6d4',
      };
    case 'Department':
      return {
        bg: 'bg-blue-500/15',
        border: 'border-blue-400/50',
        text: 'text-blue-200',
        hex: '#3b82f6',
      };
    case 'Project':
      return {
        bg: 'bg-violet-500/15',
        border: 'border-violet-400/50',
        text: 'text-violet-200',
        hex: '#8b5cf6',
      };
    case 'System':
      return {
        bg: 'bg-amber-500/15',
        border: 'border-amber-400/50',
        text: 'text-amber-200',
        hex: '#f59e0b',
      };
    case 'Organization':
      return {
        bg: 'bg-emerald-500/15',
        border: 'border-emerald-400/50',
        text: 'text-emerald-200',
        hex: '#10b981',
      };
    default:
      return {
        bg: 'bg-slate-500/15',
        border: 'border-slate-400/50',
        text: 'text-slate-200',
        hex: '#94a3b8',
      };
  }
}
