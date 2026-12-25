import { Command, Globe, Menu, RefreshCw } from 'lucide-react';
import type { HealthResponse } from '../../types/health';

interface NavbarProps {
  title: string;
  subtitle: string;
  health: HealthResponse | null;
  healthLoading: boolean;
  onRefreshHealth: () => void;
  onOpenSidebar: () => void;
  onOpenQuickJump?: () => void;
}

export function Navbar({
  title,
  subtitle,
  health,
  healthLoading,
  onRefreshHealth,
  onOpenSidebar,
  onOpenQuickJump,
}: NavbarProps) {
  const isBackendHealthy = health?.status === 'ok';

  return (
    <header className="sticky top-0 z-20 border-b border-slate-800/90 bg-obsidian-950/85 backdrop-blur-md">
      <div className="h-[2px] w-full bg-gradient-to-r from-blue-500/40 via-cyan-400/50 to-violet-500/40" />
      <div className="flex h-16 items-center justify-between px-4 sm:px-6">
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
            <h1 className="text-base font-semibold tracking-tight text-slate-50 sm:text-lg">
              {title}
            </h1>
            <p className="hidden text-xs text-slate-400 sm:block">{subtitle}</p>
          </div>
        </div>

        <div className="flex items-center gap-2.5">
          {onOpenQuickJump && (
            <button
              type="button"
              onClick={onOpenQuickJump}
              className="hidden items-center gap-2 rounded-lg border border-slate-800 bg-obsidian-900/90 px-2.5 py-1 text-xs text-slate-400 transition hover:border-slate-700 hover:text-slate-200 md:inline-flex"
              title="Quick jump (Ctrl+K)"
            >
              <Command className="h-3 w-3 text-cyan-400" />
              <span>Quick Jump</span>
              <kbd className="rounded bg-obsidian-950 px-1.5 py-0.5 font-mono text-[10px] text-slate-500">
                Ctrl+K
              </kbd>
            </button>
          )}

          <span className="hidden items-center gap-1.5 rounded-lg border border-slate-800 bg-obsidian-900/90 px-2.5 py-1 font-mono text-[11px] text-slate-400 md:inline-flex">
            <Globe className="h-3 w-3 text-cyan-400" />
            UTC
          </span>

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
      </div>
    </header>
  );
}
