import {
  Activity,
  Bot,
  Clock,
  Database,
  FileText,
  GitBranch,
  Network,
  Server,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { LoadingState } from '../components/common/LoadingState';
import { StatCard } from '../components/common/StatCard';
import type { LayoutOutletContext } from '../layouts/MainLayout';
import {
  fetchDashboardActivity,
  fetchDashboardStats,
} from '../services/dashboardService';
import type {
  ActivityItem,
  DashboardStatsResponse,
} from '../types/dashboard';
import type { ComponentState } from '../types/health';

function statusBadgeClasses(state: ComponentState): string {
  switch (state) {
    case 'healthy':
      return 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300';
    case 'pending_integration':
      return 'border-blue-500/30 bg-blue-500/10 text-blue-300';
    case 'not_configured':
      return 'border-amber-500/30 bg-amber-500/10 text-amber-300';
    case 'unavailable':
      return 'border-rose-500/30 bg-rose-500/10 text-rose-300';
  }
}

export function DashboardPage() {
  const { health, healthLoading, healthError, refreshHealth } =
    useOutletContext<LayoutOutletContext>();
  const [stats, setStats] = useState<DashboardStatsResponse | null>(null);
  const [activity, setActivity] = useState<ActivityItem[]>([]);

  useEffect(() => {
    let active = true;
    async function loadDashboardData() {
      try {
        const [statsRes, activityRes] = await Promise.all([
          fetchDashboardStats(),
          fetchDashboardActivity(8),
        ]);
        if (active) {
          setStats(statsRes);
          setActivity(activityRes.items);
        }
      } catch {
        // Backend connectivity errors are surfaced via the health check panel
      }
    }
    void loadDashboardData();
    return () => {
      active = false;
    };
  }, [health?.timestamp_utc]);

  return (
    <div className="space-y-6">
      <section aria-label="Platform counters">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            label="Documents Processed"
            value={stats?.documents_processed ?? 0}
            helperText={
              stats?.neo4j_status === 'healthy'
                ? 'Source documents indexed in Neo4j'
                : 'Connect Neo4j to view stored documents'
            }
            icon={<FileText className="h-5 w-5" />}
            accent="blue"
          />
          <StatCard
            label="Entities Extracted"
            value={stats?.entities_extracted ?? 0}
            helperText="Employees, departments, projects & systems"
            icon={<Network className="h-5 w-5" />}
            accent="cyan"
          />
          <StatCard
            label="Temporal Relationships"
            value={stats?.relationships_created ?? 0}
            helperText="Historical edges preserved in Neo4j"
            icon={<GitBranch className="h-5 w-5" />}
            accent="violet"
          />
          <StatCard
            label="Events & Investigations"
            value={`${stats?.events_identified ?? 0} / ${stats?.investigations_count ?? 0}`}
            helperText="Timestamped events / GraphRAG investigations"
            icon={<Activity className="h-5 w-5" />}
            accent="emerald"
          />
        </div>
      </section>

      <section aria-label="Subsystem health status">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Live Backend &amp; Subsystem Status
          </h2>
          {health && (
            <span className="font-mono text-xs text-slate-400">
              UTC: {new Date(health.timestamp_utc).toISOString()}
            </span>
          )}
        </div>

        {healthLoading && !health ? (
          <LoadingState message="Connecting to ChronoGraph FastAPI backend..." />
        ) : healthError ? (
          <ErrorMessage
            title="Backend health check failed"
            message={healthError}
            onRetry={() => void refreshHealth()}
          />
        ) : health ? (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5 text-sm font-medium text-slate-200">
                  <Server className="h-4 w-4 text-cyan-400" />
                  <span>FastAPI Core</span>
                </div>
                <span
                  className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${statusBadgeClasses(
                    health.components.api.status,
                  )}`}
                >
                  {health.components.api.status}
                </span>
              </div>
              <p className="mt-3 text-xs leading-relaxed text-slate-400">
                {health.components.api.detail}
              </p>
              <p className="mt-2 font-mono text-[11px] text-slate-500">
                v{health.version} · {health.auth_mode}
              </p>
            </div>

            <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5 text-sm font-medium text-slate-200">
                  <Database className="h-4 w-4 text-blue-400" />
                  <span>Neo4j Graph DB</span>
                </div>
                <span
                  className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${statusBadgeClasses(
                    health.components.neo4j.status,
                  )}`}
                >
                  {health.components.neo4j.status}
                </span>
              </div>
              <p className="mt-3 text-xs leading-relaxed text-slate-400">
                {health.components.neo4j.detail}
              </p>
            </div>

            <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-5">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2.5 text-sm font-medium text-slate-200">
                  <Bot className="h-4 w-4 text-violet-400" />
                  <span>LLM Provider</span>
                </div>
                <span
                  className={`rounded-full border px-2.5 py-0.5 text-xs font-medium ${statusBadgeClasses(
                    health.components.llm_provider.status,
                  )}`}
                >
                  {health.components.llm_provider.status}
                </span>
              </div>
              <p className="mt-3 text-xs leading-relaxed text-slate-400">
                {health.components.llm_provider.detail}
              </p>
            </div>
          </div>
        ) : null}
      </section>

      <section aria-label="Recent investigation activity">
        {activity.length > 0 ? (
          <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-5">
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              Recent Temporal Graph Events
            </h2>
            <ul className="mt-4 divide-y divide-slate-800/80">
              {activity.map((item) => (
                <li
                  key={item.id}
                  className="flex flex-col gap-1 py-3 first:pt-0 last:pb-0 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div>
                    <p className="text-sm font-medium text-slate-100">
                      {item.title}
                    </p>
                    <p className="text-xs text-slate-400">{item.description}</p>
                  </div>
                  <div className="flex items-center gap-2 font-mono text-xs text-cyan-400">
                    <Clock className="h-3.5 w-3.5" />
                    <span>{item.event_time ?? 'N/A'}</span>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        ) : (
          <EmptyState
            badge="Phase 2 Database Ready"
            title="No enterprise records in Neo4j yet"
            description="Configure and start Neo4j, then run scripts/seed_neo4j.py to load the synthetic enterprise forensic dataset."
          />
        )}
      </section>
    </div>
  );
}
