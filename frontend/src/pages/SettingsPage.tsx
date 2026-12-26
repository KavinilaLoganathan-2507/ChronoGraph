import {
  Bot,
  Database,
  ExternalLink,
  Server,
  Settings,
  ShieldCheck,
} from 'lucide-react';
import { useOutletContext } from 'react-router-dom';
import type { LayoutOutletContext } from '../layouts/MainLayout';

export function SettingsPage() {
  const { health } = useOutletContext<LayoutOutletContext>();

  return (
    <div className="space-y-6">
      <div className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg border border-slate-700 bg-obsidian-800 text-cyan-400">
              <Settings className="h-5 w-5" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-slate-100">
                Runtime Environment Overview
              </h2>
              <p className="text-xs text-slate-400">
                Sensitive credentials are configured exclusively on the backend via environment variables.
              </p>
            </div>
          </div>

          <a
            href="/api/docs"
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
          >
            <span>Open Swagger API Docs</span>
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>

        <dl className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-4">
            <dt className="text-xs uppercase tracking-wider text-slate-400">
              Service Name
            </dt>
            <dd className="mt-1 font-mono text-sm text-slate-100">
              {health?.service ?? 'ChronoGraph'}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-4">
            <dt className="text-xs uppercase tracking-wider text-slate-400">
              Environment
            </dt>
            <dd className="mt-1 font-mono text-sm text-slate-100">
              {health?.environment ?? 'unknown'}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-4">
            <dt className="text-xs uppercase tracking-wider text-slate-400">
              Authentication Mode
            </dt>
            <dd className="mt-1 font-mono text-sm text-slate-100">
              {health?.auth_mode ?? 'local_mvp_no_auth'}
            </dd>
          </div>
          <div className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-4">
            <dt className="text-xs uppercase tracking-wider text-slate-400">
              Timestamp Standard
            </dt>
            <dd className="mt-1 font-mono text-sm text-slate-100">
              UTC (ISO 8601)
            </dd>
          </div>
        </dl>
      </div>

      {health && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-5">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <Server className="h-4 w-4 text-cyan-400" />
              <span>API Core</span>
            </div>
            <p className="mt-2 font-mono text-xs text-cyan-300">
              {health.components.api.status}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              {health.components.api.detail}
            </p>
          </div>

          <div className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-5">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <Database className="h-4 w-4 text-blue-400" />
              <span>Neo4j Graph</span>
            </div>
            <p className="mt-2 font-mono text-xs text-blue-300">
              {health.components.neo4j.status}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              {health.components.neo4j.detail}
            </p>
          </div>

          <div className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-5">
            <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <Bot className="h-4 w-4 text-violet-400" />
              <span>LLM Synthesis</span>
            </div>
            <p className="mt-2 font-mono text-xs text-violet-300">
              {health.components.llm_provider.status}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              {health.components.llm_provider.detail}
            </p>
          </div>
        </div>
      )}

      <div className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
          <ShieldCheck className="h-4 w-4 text-emerald-400" />
          <span>Forensic Integrity &amp; Temporal Guardrails</span>
        </div>
        <ul className="mt-3 grid grid-cols-1 gap-2 text-xs text-slate-400 sm:grid-cols-2">
          <li>• Strict separation of valid_from, valid_to, event_time, and recorded_at in UTC.</li>
          <li>• Parameterized Neo4j Cypher queries only; no arbitrary LLM-generated queries executed.</li>
          <li>• Conservative entity resolution prevents case/whitespace duplication.</li>
          <li>• Non-destructive historical relationships preserved across organizational transitions.</li>
        </ul>
      </div>
    </div>
  );
}
