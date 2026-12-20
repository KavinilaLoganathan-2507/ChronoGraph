import { Calendar, FileText, ShieldCheck } from 'lucide-react';
import type { EvidenceItem } from '../../types/investigation';
import { formatUtcDate } from '../../utils/formatters';

interface EvidenceCardProps {
  item: EvidenceItem;
}

const kindBadge: Record<EvidenceItem['kind'], string> = {
  relationship: 'border-cyan-500/30 bg-cyan-500/10 text-cyan-300',
  event: 'border-violet-500/30 bg-violet-500/10 text-violet-300',
  semantic_chunk: 'border-blue-500/30 bg-blue-500/10 text-blue-300',
};

export function EvidenceCard({ item }: EvidenceCardProps) {
  return (
    <article className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-4 transition hover:border-slate-700">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${kindBadge[item.kind]}`}
            >
              {item.kind.replace('_', ' ')}
            </span>
            <h4 className="text-sm font-semibold text-slate-100">{item.title}</h4>
          </div>
          <p className="font-mono text-[11px] text-slate-500">
            ID: {item.evidence_id}
          </p>
        </div>

        <span className="inline-flex items-center gap-1 rounded-full border border-emerald-500/20 bg-emerald-500/10 px-2 py-0.5 text-[11px] font-medium text-emerald-300">
          <ShieldCheck className="h-3 w-3" />
          {(item.confidence * 100).toFixed(0)}% conf
        </span>
      </div>

      <blockquote className="mt-3 rounded-lg border-l-2 border-cyan-500/60 bg-obsidian-950/70 px-3 py-2 text-xs leading-relaxed text-slate-200">
        {item.evidence_passage}
      </blockquote>

      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-slate-400">
        <span className="inline-flex items-center gap-1">
          <FileText className="h-3 w-3 text-blue-400" />
          Source:{' '}
          <strong className="font-mono text-slate-200">
            {item.document_filename || item.source_document || 'Unknown'}
          </strong>
        </span>

        {(item.valid_from || item.valid_to) && (
          <span className="inline-flex items-center gap-1 font-mono">
            <Calendar className="h-3 w-3 text-cyan-400" />
            Valid: {formatUtcDate(item.valid_from)} → {formatUtcDate(item.valid_to)}
          </span>
        )}

        {item.event_time && (
          <span className="inline-flex items-center gap-1 font-mono">
            <Calendar className="h-3 w-3 text-violet-400" />
            Event: {formatUtcDate(item.event_time)}
          </span>
        )}

        {item.recorded_at && (
          <span className="font-mono text-slate-500">
            Recorded: {formatUtcDate(item.recorded_at)}
          </span>
        )}
      </div>
    </article>
  );
}
