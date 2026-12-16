import { Menu, RefreshCw } from 'lucide-react';
import type { HealthResponse } from '../../types/health';

interface NavbarProps {
  title: string;
  subtitle: string;
  health: HealthResponse | null;
  healthLoading: boolean;
  onRefreshHealth: () => void;
  onOpenSidebar: () => void;
}

export function Navbar({
  title,
  subtitle,
  health,
  healthLoading,
  onRefreshHealth,
  onOpenSidebar,
}: NavbarProps) {
  const isBackendHealthy = health?.status === 'ok';

  return (
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-800/80 bg-obsidian-950/90 px-4 backdrop-blur-md sm:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenSidebar}
          className="rounded-lg border border-slate-800 bg-obsidian-900 p-2 text-slate-300 hover:bg-obsidian-800 lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-4 w-4" />
        </button>

        <div>
          <h1 className="text-base font-semibold tracking-tight text-slate-100 sm:text-lg">
            {title}
          </h1>
          <p className="hidden text-xs text-slate-400 sm:block">{subtitle}</p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div
          className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-medium ${
            isBackendHealthy
              ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
              : 'border-amber-500/30 bg-amber-500/10 text-amber-300'
          }`}
        >
          <span
            className={`h-2 w-2 rounded-full ${
              isBackendHealthy ? 'bg-emerald-400' : 'bg-amber-400'
            }`}
          />
          <span>
            {healthLoading
              ? 'Checking API...'
              : isBackendHealthy
                ? `API Online (${health.environment})`
                : 'API Unreachable'}
          </span>
        </div>

        <button
          type="button"
          onClick={onRefreshHealth}
          disabled={healthLoading}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-obsidian-900 px-2.5 py-1.5 text-xs font-medium text-slate-300 transition hover:border-slate-700 hover:text-white disabled:opacity-50"
          title="Refresh backend health"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${healthLoading ? 'animate-spin' : ''}`}
          />
          <span className="hidden sm:inline">Refresh</span>
        </button>
      </div>
    </header>
  );
}
