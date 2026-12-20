import { AlertTriangle, CheckCircle2, Clock, XCircle } from 'lucide-react';
import type { DocumentRecord, ProcessingStatus as DocStatus } from '../../types/document';

export function StatusBadge({ status }: { status: DocStatus }) {
  switch (status) {
    case 'completed':
      return (
        <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
          <CheckCircle2 className="h-3 w-3" />
          completed
        </span>
      );
    case 'failed':
      return (
        <span className="inline-flex items-center gap-1 rounded-full border border-rose-500/30 bg-rose-500/10 px-2.5 py-0.5 text-xs font-medium text-rose-300">
          <XCircle className="h-3 w-3" />
          failed
        </span>
      );
    case 'processing':
      return (
        <span className="inline-flex items-center gap-1 rounded-full border border-blue-500/30 bg-blue-500/10 px-2.5 py-0.5 text-xs font-medium text-blue-300">
          <Clock className="h-3 w-3 animate-spin" />
          processing
        </span>
      );
    default:
      return (
        <span className="inline-flex items-center gap-1 rounded-full border border-slate-600 bg-slate-800 px-2.5 py-0.5 text-xs font-medium text-slate-300">
          uploaded
        </span>
      );
  }
}

const PIPELINE_STAGES = [
  'Upload',
  'Text Extraction',
  'Cleaning & Chunking',
  'Entity & Relation Extraction',
  'Temporal Normalization',
  'Validation',
  'Neo4j Construction',
];

export function ProcessingStatus({ document }: { document: DocumentRecord }) {
  const isCompleted = document.status === 'completed';
  const isFailed = document.status === 'failed';

  return (
    <div className="space-y-4 rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">
            {document.filename}
          </h3>
          <p className="font-mono text-xs text-slate-400">
            {document.id} · mode: {document.extractor_mode ?? 'pending'}
          </p>
        </div>
        <StatusBadge status={document.status} />
      </div>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-7">
        {PIPELINE_STAGES.map((stage, idx) => {
          const active =
            isCompleted ||
            (isFailed && idx < PIPELINE_STAGES.length - 1) ||
            (document.status === 'uploaded' && idx === 0);
          const stageFailed = isFailed && idx === PIPELINE_STAGES.length - 1;
          return (
            <div
              key={stage}
              className={`rounded-lg border px-2.5 py-2 text-center text-[11px] font-medium ${
                stageFailed
                  ? 'border-rose-500/40 bg-rose-500/10 text-rose-200'
                  : active
                    ? 'border-cyan-500/30 bg-cyan-500/10 text-cyan-200'
                    : 'border-slate-800 bg-obsidian-950/60 text-slate-500'
              }`}
            >
              {stage}
            </div>
          );
        })}
      </div>

      {document.error_message && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-950/20 p-3 text-xs text-rose-200">
          <span className="font-semibold">Processing Error: </span>
          {document.error_message}
        </div>
      )}

      {document.conflicts.length > 0 && (
        <div className="space-y-2 rounded-lg border border-amber-500/30 bg-amber-950/20 p-3">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-amber-300">
            <AlertTriangle className="h-3.5 w-3.5" />
            <span>Temporal &amp; Validation Flags ({document.conflicts.length})</span>
          </div>
          <ul className="space-y-1 text-xs text-amber-200/90">
            {document.conflicts.map((c, idx) => (
              <li key={`${c.conflict_type}-${idx}`}>
                [{c.conflict_type}] {c.message}
              </li>
            ))}
          </ul>
        </div>
      )}

      {document.processing_logs.length > 0 && (
        <div>
          <h4 className="mb-1.5 text-xs font-semibold uppercase tracking-wider text-slate-400">
            Audit Logs
          </h4>
          <ul className="max-h-40 space-y-1 overflow-y-auto rounded-lg border border-slate-800 bg-obsidian-950/80 p-3 font-mono text-[11px] text-slate-300">
            {document.processing_logs.map((line, i) => (
              <li key={i}>{line}</li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
