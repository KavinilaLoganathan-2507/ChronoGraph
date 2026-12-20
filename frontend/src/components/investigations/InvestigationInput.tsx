import { Send, Sparkles } from 'lucide-react';
import { useState, type FormEvent } from 'react';

interface InvestigationInputProps {
  onSubmit: (
    question: string,
    options: { useLlm: boolean; includeSemantic: boolean },
  ) => Promise<void>;
  loading: boolean;
  initialQuestion?: string;
}

const EXAMPLE_QUESTIONS = [
  'Who was associated with Project Alpha in April, and how did their responsibility change by June?',
  'Which department did Employee A belong to in February?',
  "Compare Employee A's responsibilities in April and June.",
  'Who managed Project Alpha in June?',
  'What events occurred between March and June?',
  'Which facts were recorded in August 2026?',
];

export function InvestigationInput({
  onSubmit,
  loading,
  initialQuestion = '',
}: InvestigationInputProps) {
  const [question, setQuestion] = useState(initialQuestion);
  const [useLlm, setUseLlm] = useState(true);
  const [includeSemantic, setIncludeSemantic] = useState(true);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!question.trim() || loading) return;
    await onSubmit(question.trim(), { useLlm, includeSemantic });
  }

  function handleExampleClick(example: string) {
    setQuestion(example);
  }

  return (
    <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-5">
      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
        <div>
          <label
            htmlFor="investigation-question"
            className="block text-sm font-semibold text-slate-100"
          >
            Forensic Investigation Question
          </label>
          <p className="mt-0.5 text-xs text-slate-400">
            Ask natural-language questions combining entities, relationships, and UTC dates or ranges.
          </p>
          <textarea
            id="investigation-question"
            rows={3}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g. Compare Employee A's responsibilities in April and June."
            disabled={loading}
            className="mt-3 w-full rounded-xl border border-slate-700/80 bg-obsidian-950 px-4 py-3 text-sm text-slate-100 placeholder-slate-500 outline-none transition focus:border-cyan-500"
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-4 text-xs text-slate-300">
            <label className="inline-flex cursor-pointer items-center gap-2">
              <input
                type="checkbox"
                checked={useLlm}
                onChange={(e) => setUseLlm(e.target.checked)}
                className="rounded border-slate-600 bg-obsidian-950 text-cyan-500 focus:ring-cyan-500"
              />
              <span>Use configured LLM (falls back to grounded synthesis if unset)</span>
            </label>

            <label className="inline-flex cursor-pointer items-center gap-2">
              <input
                type="checkbox"
                checked={includeSemantic}
                onChange={(e) => setIncludeSemantic(e.target.checked)}
                className="rounded border-slate-600 bg-obsidian-950 text-cyan-500 focus:ring-cyan-500"
              />
              <span>Include semantic chunk retrieval</span>
            </label>
          </div>

          <button
            type="submit"
            disabled={loading || question.trim().length < 2}
            className="inline-flex items-center gap-2 rounded-lg bg-gradient-to-r from-blue-600 to-cyan-500 px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" />
            {loading ? 'Investigating...' : 'Run Investigation'}
          </button>
        </div>
      </form>

      <div className="mt-4 border-t border-slate-800/80 pt-4">
        <div className="mb-2 flex items-center gap-1.5 text-xs font-medium text-slate-400">
          <Sparkles className="h-3.5 w-3.5 text-violet-400" />
          <span>Example Investigation Prompts</span>
        </div>
        <div className="flex flex-wrap gap-2">
          {EXAMPLE_QUESTIONS.map((example) => (
            <button
              key={example}
              type="button"
              onClick={() => handleExampleClick(example)}
              className="rounded-lg border border-slate-800 bg-obsidian-950/70 px-2.5 py-1.5 text-left text-xs text-slate-300 transition hover:border-cyan-500/40 hover:text-cyan-200"
            >
              {example}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
