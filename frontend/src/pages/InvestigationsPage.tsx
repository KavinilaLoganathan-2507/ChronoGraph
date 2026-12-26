import { History, Search } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { LoadingState } from '../components/common/LoadingState';
import { AnswerPanel } from '../components/investigations/AnswerPanel';
import { InvestigationInput } from '../components/investigations/InvestigationInput';
import { extractApiErrorMessage } from '../services/api';
import {
  getInvestigationDetail,
  listInvestigations,
  runInvestigationQuery,
} from '../services/investigationService';
import type {
  InvestigationRecord,
  InvestigationSummary,
} from '../types/investigation';
import { formatUtcDate } from '../utils/formatters';

export function InvestigationsPage() {
  const [activeRecord, setActiveRecord] = useState<InvestigationRecord | null>(
    null,
  );
  const [history, setHistory] = useState<InvestigationSummary[]>([]);
  const [historyFilter, setHistoryFilter] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadHistory = useCallback(async () => {
    try {
      const res = await listInvestigations();
      setHistory(res.items);
    } catch {
      // Initial history load stays silent if backend is unreachable
    }
  }, []);

  useEffect(() => {
    void loadHistory();
  }, [loadHistory]);

  const filteredHistory = useMemo(() => {
    const q = historyFilter.trim().toLowerCase();
    if (!q) return history;
    return history.filter((item) =>
      item.question.toLowerCase().includes(q),
    );
  }, [history, historyFilter]);

  async function handleQuery(
    question: string,
    options: { useLlm: boolean; includeSemantic: boolean },
  ) {
    setSubmitting(true);
    setError(null);
    try {
      const result = await runInvestigationQuery({
        question,
        use_llm: options.useLlm,
        include_semantic: options.includeSemantic,
      });
      setActiveRecord(result);
      await loadHistory();
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSelectHistory(investigationId: string) {
    setError(null);
    try {
      const detail = await getInvestigationDetail(investigationId);
      setActiveRecord(detail);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    }
  }

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
      <div className="space-y-6 xl:col-span-9">
        <InvestigationInput onSubmit={handleQuery} loading={submitting} />

        {error && (
          <ErrorMessage
            title="Investigation failed"
            message={error}
          />
        )}

        {submitting ? (
          <LoadingState message="Executing temporal GraphRAG retrieval and evidence verification..." />
        ) : activeRecord ? (
          <AnswerPanel
            record={activeRecord}
            onFollowUpClick={(fq) =>
              void handleQuery(fq, { useLlm: true, includeSemantic: true })
            }
          />
        ) : (
          <EmptyState
            icon={<Search className="h-6 w-6" />}
            title="Start a Forensic Investigation"
            description="Submit a natural-language question above or choose an example prompt to trace entity history, temporal transitions, and verified source passages."
          />
        )}
      </div>

      <aside className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-4 xl:col-span-3">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
          <History className="h-3.5 w-3.5 text-cyan-400" />
          <span>Saved Investigations ({history.length})</span>
        </div>

        {history.length > 0 && (
          <div className="relative mt-3">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-500" />
            <input
              type="text"
              aria-label="Filter saved investigations"
              value={historyFilter}
              onChange={(e) => setHistoryFilter(e.target.value)}
              placeholder="Filter past questions..."
              className="w-full rounded-lg border border-slate-700 bg-obsidian-950 py-1.5 pl-8 pr-2.5 text-xs text-slate-100 placeholder-slate-500 outline-none focus:border-cyan-500"
            />
          </div>
        )}

        {filteredHistory.length === 0 ? (
          <p className="mt-4 text-xs text-slate-500">
            {history.length === 0
              ? 'No saved investigations yet.'
              : 'No saved investigations match your filter.'}
          </p>
        ) : (
          <ul className="mt-3 max-h-[540px] space-y-2 overflow-y-auto pr-1">
            {filteredHistory.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  onClick={() => void handleSelectHistory(item.id)}
                  className={`w-full rounded-lg border p-3 text-left transition ${
                    activeRecord?.id === item.id
                      ? 'border-cyan-500/50 bg-cyan-500/10'
                      : 'border-slate-800 bg-obsidian-950/70 hover:border-slate-700'
                  }`}
                >
                  <p className="line-clamp-2 text-xs font-medium text-slate-100">
                    {item.question}
                  </p>
                  <div className="mt-1.5 flex items-center justify-between font-mono text-[10px] text-slate-400">
                    <span>{item.status}</span>
                    <span>{item.evidence_count} evidence</span>
                  </div>
                  <p className="mt-1 font-mono text-[10px] text-slate-500">
                    {formatUtcDate(item.created_at)}
                  </p>
                </button>
              </li>
            ))}
          </ul>
        )}
      </aside>
    </div>
  );
}
