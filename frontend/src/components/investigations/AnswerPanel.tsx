import {
  AlertCircle,
  ArrowRight,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  Download,
  FileText,
  GitCompare,
  HelpCircle,
  Info,
} from 'lucide-react';
import { useState } from 'react';
import type { InvestigationRecord } from '../../types/investigation';
import { formatShortDate, getEntityColor } from '../../utils/formatters';
import { EvidenceCard } from '../evidence/EvidenceCard';

interface AnswerPanelProps {
  record: InvestigationRecord;
  onFollowUpClick?: (question: string) => void;
}

export function AnswerPanel({ record, onFollowUpClick }: AnswerPanelProps) {
  const [copied, setCopied] = useState(false);

  const statusStyles =
    record.status === 'completed'
      ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
      : record.status === 'clarification_needed'
        ? 'border-amber-500/30 bg-amber-500/10 text-amber-300'
        : 'border-rose-500/30 bg-rose-500/10 text-rose-300';

  async function handleCopyBrief() {
    const brief = [
      `Question: ${record.question}`,
      `Status: ${record.status} (${record.answer_mode})`,
      `Answer:\n${record.answer}`,
      `Sources: ${record.source_documents.join(', ') || 'None'}`,
    ].join('\n\n');
    try {
      await navigator.clipboard?.writeText(brief);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // Clipboard unavailable in headless environments
    }
  }

  function handleExportJson() {
    const blob = new Blob([JSON.stringify(record, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `${record.id}_forensic_report.json`;
    link.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-5">
      <div className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/90 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${statusStyles}`}
            >
              {record.status === 'completed' ? (
                <CheckCircle2 className="h-3.5 w-3.5" />
              ) : (
                <AlertCircle className="h-3.5 w-3.5" />
              )}
              {record.status.replace('_', ' ')}
            </span>

            <span className="rounded-full border border-violet-500/30 bg-violet-500/10 px-2.5 py-0.5 font-mono text-[11px] text-violet-300">
              mode: {record.answer_mode}
            </span>

            <span className="inline-flex items-center gap-1 rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-0.5 font-mono text-[11px] text-cyan-200">
              <Clock className="h-3 w-3" />
              {record.understanding.temporal_intent.mode}
            </span>

            <span className="rounded-full border border-slate-700 bg-obsidian-950 px-2.5 py-0.5 font-mono text-[11px] text-slate-300">
              {(record.confidence * 100).toFixed(0)}% confidence
            </span>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => void handleCopyBrief()}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-obsidian-950 px-2.5 py-1 text-[11px] font-medium text-slate-300 hover:border-slate-500 hover:text-white"
            >
              {copied ? (
                <Check className="h-3 w-3 text-emerald-400" />
              ) : (
                <Copy className="h-3 w-3" />
              )}
              {copied ? 'Copied' : 'Copy Brief'}
            </button>
            <button
              type="button"
              onClick={handleExportJson}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-obsidian-950 px-2.5 py-1 text-[11px] font-medium text-slate-300 hover:border-slate-500 hover:text-white"
            >
              <Download className="h-3 w-3" />
              Export JSON
            </button>
          </div>
        </div>

        <h3 className="mt-4 text-sm font-semibold text-cyan-300">
          Evidence-Grounded Answer
        </h3>
        <div className="mt-2 whitespace-pre-line rounded-lg border border-slate-800 bg-obsidian-950/70 p-4 text-sm leading-relaxed text-slate-100">
          {record.answer}
        </div>

        {record.limitations.length > 0 && (
          <div className="mt-4 rounded-lg border border-amber-500/20 bg-amber-950/15 p-3 text-xs text-amber-200/90">
            <div className="flex items-center gap-1.5 font-semibold text-amber-300">
              <Info className="h-3.5 w-3.5" />
              <span>Limitations &amp; Grounding Notes</span>
            </div>
            <ul className="mt-1 list-disc space-y-0.5 pl-4">
              {record.limitations.map((lim, idx) => (
                <li key={idx}>{lim}</li>
              ))}
            </ul>
          </div>
        )}

        <div className="mt-4 grid grid-cols-1 gap-4 border-t border-slate-800/80 pt-4 md:grid-cols-2">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Identified Entities ({record.understanding.identified_entities.length})
            </p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {record.understanding.identified_entities.length > 0 ? (
                record.understanding.identified_entities.map((ent) => {
                  const colors = getEntityColor(ent.entity_type);
                  return (
                    <span
                      key={ent.id}
                      className={`rounded-md border px-2 py-0.5 text-xs ${colors.bg} ${colors.border} ${colors.text}`}
                    >
                      {ent.name} ({ent.entity_type})
                    </span>
                  );
                })
              ) : (
                <span className="text-xs text-slate-500">None identified</span>
              )}
            </div>
          </div>

          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Supporting Documents ({record.source_documents.length})
            </p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {record.source_documents.length > 0 ? (
                record.source_documents.map((docId) => (
                  <span
                    key={docId}
                    className="inline-flex items-center gap-1 rounded-md border border-blue-500/30 bg-blue-500/10 px-2 py-0.5 font-mono text-xs text-blue-200"
                  >
                    <FileText className="h-3 w-3" />
                    {docId}
                  </span>
                ))
              ) : (
                <span className="text-xs text-slate-500">None</span>
              )}
            </div>
          </div>
        </div>

        <p className="mt-3 font-mono text-[11px] text-slate-500">
          Retrieval trace: {record.retrieval_summary}
        </p>
      </div>

      {record.changes_detected.length > 0 && (
        <div className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-5">
          <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <GitCompare className="h-4 w-4 text-violet-400" />
            <span>Detected Historical Changes ({record.changes_detected.length})</span>
          </div>
          <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
            {record.changes_detected.map((ch, idx) => (
              <div
                key={`${ch.target_id}-${idx}`}
                className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-3 text-xs"
              >
                <span className="rounded bg-violet-500/15 px-1.5 py-0.5 font-mono text-[10px] uppercase text-violet-300">
                  {ch.change_kind}
                </span>
                <p className="mt-1.5 font-semibold text-slate-100">
                  {ch.target_name} ({ch.rel_type})
                </p>
                <p className="mt-1 text-slate-300">
                  {ch.before_role ?? 'None'}{' '}
                  <ArrowRight className="mx-1 inline h-3 w-3 text-cyan-400" />{' '}
                  {ch.after_role ?? 'Ended'}
                </p>
                {ch.effective_from && (
                  <p className="mt-1 font-mono text-[11px] text-slate-400">
                    Effective: {formatShortDate(ch.effective_from)}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {record.evidence.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            Retrieved Evidence &amp; Provenance ({record.evidence.length})
          </h3>
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
            {record.evidence.map((ev) => (
              <EvidenceCard key={`${ev.kind}-${ev.evidence_id}`} item={ev} />
            ))}
          </div>
        </div>
      )}

      {record.follow_up_questions.length > 0 && (
        <div className="rounded-xl border border-slate-800/90 bg-obsidian-900/75 p-4">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-300">
            <HelpCircle className="h-3.5 w-3.5 text-cyan-400" />
            <span>Suggested Follow-Up Questions</span>
          </div>
          <div className="mt-2 flex flex-wrap gap-2">
            {record.follow_up_questions.map((fq) => (
              <button
                key={fq}
                type="button"
                onClick={() => onFollowUpClick?.(fq)}
                className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-1.5 text-xs text-cyan-200 transition hover:border-cyan-500/50 hover:bg-cyan-500/10"
              >
                {fq}
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
