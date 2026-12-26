import { Cpu, Play, RefreshCw } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { LoadingState } from '../components/common/LoadingState';
import {
  ProcessingStatus,
  StatusBadge,
} from '../components/documents/ProcessingStatus';
import { extractApiErrorMessage } from '../services/api';
import {
  getDocumentDetail,
  listDocuments,
  processDocument,
} from '../services/documentService';
import type { DocumentRecord, DocumentSummary } from '../types/document';

export function ProcessingPage() {
  const [summaries, setSummaries] = useState<DocumentSummary[]>([]);
  const [selected, setSelected] = useState<DocumentRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [processingId, setProcessingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listDocuments();
      setSummaries(res.items);
      if (res.items.length > 0) {
        const detail = await getDocumentDetail(res.items[0].id);
        setSelected(detail);
      } else {
        setSelected(null);
      }
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const queueStats = useMemo(
    () => ({
      total: summaries.length,
      completed: summaries.filter((s) => s.status === 'completed').length,
      pending: summaries.filter((s) => s.status === 'uploaded').length,
      failed: summaries.filter((s) => s.status === 'failed').length,
    }),
    [summaries],
  );

  async function handleSelect(docId: string) {
    setError(null);
    try {
      const detail = await getDocumentDetail(docId);
      setSelected(detail);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    }
  }

  async function handleRunPipeline(docId: string, useLlm: boolean) {
    setProcessingId(docId);
    setError(null);
    try {
      const res = await processDocument(docId, useLlm);
      setSelected(res.document);
      const listRes = await listDocuments();
      setSummaries(listRes.items);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setProcessingId(null);
    }
  }

  if (loading) {
    return <LoadingState message="Loading ingestion pipeline status..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            10-Stage Ingestion &amp; Extraction Monitor
          </h2>
          <p className="text-xs text-slate-400">
            Inspect extraction outputs, temporal normalization warnings, and Neo4j graph construction logs.
          </p>
        </div>
        <button
          type="button"
          onClick={() => void loadAll()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-obsidian-900 px-3 py-1.5 text-xs text-slate-300 hover:border-slate-700"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {summaries.length > 0 && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 px-4 py-3">
            <p className="text-[11px] uppercase tracking-wider text-slate-400">
              Queue Total
            </p>
            <p className="mt-1 font-mono text-lg font-semibold text-slate-100">
              {queueStats.total}
            </p>
          </div>
          <div className="forensic-card rounded-xl border border-emerald-500/20 bg-obsidian-900/85 px-4 py-3">
            <p className="text-[11px] uppercase tracking-wider text-slate-400">
              Completed
            </p>
            <p className="mt-1 font-mono text-lg font-semibold text-emerald-300">
              {queueStats.completed}
            </p>
          </div>
          <div className="forensic-card rounded-xl border border-blue-500/20 bg-obsidian-900/85 px-4 py-3">
            <p className="text-[11px] uppercase tracking-wider text-slate-400">
              Pending
            </p>
            <p className="mt-1 font-mono text-lg font-semibold text-blue-300">
              {queueStats.pending}
            </p>
          </div>
          <div className="forensic-card rounded-xl border border-rose-500/20 bg-obsidian-900/85 px-4 py-3">
            <p className="text-[11px] uppercase tracking-wider text-slate-400">
              Failed
            </p>
            <p className="mt-1 font-mono text-lg font-semibold text-rose-300">
              {queueStats.failed}
            </p>
          </div>
        </div>
      )}

      {error && (
        <ErrorMessage
          title="Pipeline error"
          message={error}
          onRetry={() => void loadAll()}
        />
      )}

      {summaries.length === 0 ? (
        <EmptyState
          icon={<Cpu className="h-6 w-6" />}
          title="No documents in processing queue"
          description="Upload a document in the Documents page to inspect its chunking, entity resolution, and Neo4j construction stages."
        />
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="space-y-2 lg:col-span-4">
            {summaries.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => void handleSelect(item.id)}
                className={`forensic-card w-full rounded-xl border p-3.5 text-left transition ${
                  selected?.id === item.id
                    ? 'border-cyan-500/50 bg-cyan-500/10'
                    : 'border-slate-800/90 bg-obsidian-900/85 hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-sm font-medium text-slate-100">
                    {item.filename}
                  </span>
                  <StatusBadge status={item.status} />
                </div>
                <p className="mt-1.5 font-mono text-[11px] text-slate-400">
                  {item.entity_count} entities · {item.relationship_count} rels ·{' '}
                  {item.event_count} events
                </p>
              </button>
            ))}
          </div>

          <div className="space-y-4 lg:col-span-8">
            {selected && (
              <>
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    disabled={processingId === selected.id}
                    onClick={() => void handleRunPipeline(selected.id, false)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25 disabled:opacity-50"
                  >
                    <Play className="h-3.5 w-3.5" />
                    Run Deterministic Pipeline
                  </button>
                  <button
                    type="button"
                    disabled={processingId === selected.id}
                    onClick={() => void handleRunPipeline(selected.id, true)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-violet-500/40 bg-violet-500/15 px-3 py-1.5 text-xs font-semibold text-violet-200 hover:bg-violet-500/25 disabled:opacity-50"
                  >
                    <Play className="h-3.5 w-3.5" />
                    Run with LLM Extraction
                  </button>
                </div>

                <ProcessingStatus document={selected} />
              </>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
