import { Download, FileSearch, Search } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { LoadingState } from '../components/common/LoadingState';
import { EvidenceCard } from '../components/evidence/EvidenceCard';
import { extractApiErrorMessage } from '../services/api';
import { fetchGraph } from '../services/graphService';
import { fetchTimeline } from '../services/timelineService';
import type { EvidenceItem } from '../types/investigation';

export function EvidencePage() {
  const [items, setItems] = useState<EvidenceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [sourceFilter, setSourceFilter] = useState('');
  const [kindFilter, setKindFilter] = useState<'' | 'relationship' | 'event'>('');

  const loadEvidence = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [graphRes, timelineRes] = await Promise.all([
        fetchGraph({ limit: 150 }),
        fetchTimeline({ limit: 150 }),
      ]);

      const nodeNames = new Map(graphRes.nodes.map((n) => [n.id, n.name]));
      const collected: EvidenceItem[] = [];

      for (const edge of graphRes.edges) {
        const src = nodeNames.get(edge.source) ?? edge.source;
        const tgt = nodeNames.get(edge.target) ?? edge.target;
        collected.push({
          evidence_id: edge.rel_id,
          kind: 'relationship',
          title: `${src} [${edge.rel_type}] ${tgt}`,
          source_document: edge.source_document,
          evidence_passage:
            edge.evidence_passage ||
            `${src} ${edge.rel_type} ${tgt}${edge.role ? ` (${edge.role})` : ''}`,
          valid_from: edge.valid_from,
          valid_to: edge.valid_to,
          event_time: edge.event_time,
          recorded_at: edge.recorded_at,
          confidence: edge.confidence,
        });
      }

      for (const evt of timelineRes.events) {
        collected.push({
          evidence_id: evt.id,
          kind: 'event',
          title: evt.title,
          source_document: evt.source_document,
          evidence_passage: evt.evidence_passage || evt.description || evt.title,
          event_time: evt.event_time,
          recorded_at: evt.recorded_at,
          confidence: evt.confidence,
        });
      }

      setItems(collected);
    } catch (err) {
      setError(extractApiErrorMessage(err));
      setItems([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadEvidence();
  }, [loadEvidence]);

  const sources = useMemo(
    () =>
      Array.from(
        new Set(items.map((i) => i.source_document).filter(Boolean) as string[]),
      ).sort(),
    [items],
  );

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return items.filter((item) => {
      if (kindFilter && item.kind !== kindFilter) return false;
      if (sourceFilter && item.source_document !== sourceFilter) return false;
      if (!q) return true;
      return (
        item.title.toLowerCase().includes(q) ||
        item.evidence_passage.toLowerCase().includes(q) ||
        (item.source_document ?? '').toLowerCase().includes(q)
      );
    });
  }, [items, search, sourceFilter, kindFilter]);

  function handleExportFiltered() {
    const blob = new Blob([JSON.stringify(filtered, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'chronograph_evidence_export.json';
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-5">
      <div className="forensic-card space-y-3 rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search evidence passages, entities, or relationships..."
              className="w-full rounded-lg border border-slate-700 bg-obsidian-950 py-2 pl-9 pr-3 text-xs text-slate-100 placeholder-slate-500 outline-none focus:border-cyan-500"
            />
          </div>

          <select
            aria-label="Filter by source document"
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-500"
          >
            <option value="">All Source Documents ({sources.length})</option>
            {sources.map((src) => (
              <option key={src} value={src}>
                {src}
              </option>
            ))}
          </select>

          {filtered.length > 0 && (
            <button
              type="button"
              onClick={handleExportFiltered}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs font-medium text-slate-200 hover:border-cyan-500/40"
            >
              <Download className="h-3.5 w-3.5" />
              Export ({filtered.length})
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          {(
            [
              ['', `All (${items.length})`],
              [
                'relationship',
                `Relationships (${items.filter((i) => i.kind === 'relationship').length})`,
              ],
              [
                'event',
                `Events (${items.filter((i) => i.kind === 'event').length})`,
              ],
            ] as ['' | 'relationship' | 'event', string][]
          ).map(([val, label]) => (
            <button
              key={val || 'all'}
              type="button"
              onClick={() => setKindFilter(val)}
              className={`rounded-full border px-3 py-1 text-[11px] font-medium transition ${
                kindFilter === val
                  ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-200'
                  : 'border-slate-800 bg-obsidian-950 text-slate-400 hover:text-slate-200'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {error && (
        <ErrorMessage
          title="Unable to load evidence"
          message={error}
          onRetry={() => void loadEvidence()}
        />
      )}

      {loading ? (
        <LoadingState message="Loading traceable evidence and source passages..." />
      ) : filtered.length === 0 ? (
        <EmptyState
          icon={<FileSearch className="h-6 w-6" />}
          title="No source evidence records found"
          description="Connect Neo4j and seed or ingest documents to inspect traceable passages and timestamps."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {filtered.map((item) => (
            <EvidenceCard key={`${item.kind}-${item.evidence_id}`} item={item} />
          ))}
        </div>
      )}
    </div>
  );
}
