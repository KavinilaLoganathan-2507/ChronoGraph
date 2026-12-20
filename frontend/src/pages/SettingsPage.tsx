import { ExternalLink, Settings } from 'lucide-react';
import { useOutletContext } from 'react-router-dom';
import type { LayoutOutletContext } from '../layouts/MainLayout';

export function SettingsPage() {
  const { health } = useOutletContext<LayoutOutletContext>();

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-6">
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

        <dl className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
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
    </div>
  );
}
