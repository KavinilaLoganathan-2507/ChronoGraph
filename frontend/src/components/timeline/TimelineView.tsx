import { Calendar, FileText, Users } from 'lucide-react';
import { useMemo } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { TimelineEvent } from '../../types/graph';
import { formatUtcDate } from '../../utils/formatters';

interface TimelineViewProps {
  events: TimelineEvent[];
  selectedEventId: string | null;
  onSelectEvent: (event: TimelineEvent) => void;
}

export function TimelineView({
  events,
  selectedEventId,
  onSelectEvent,
}: TimelineViewProps) {
  const monthlySeries = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const evt of events) {
      const monthKey = evt.event_time ? evt.event_time.slice(0, 7) : 'Unknown';
      counts[monthKey] = (counts[monthKey] ?? 0) + 1;
    }
    return Object.entries(counts)
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([month, count]) => ({ month, events: count }));
  }, [events]);

  return (
    <div className="space-y-5">
      {monthlySeries.length > 0 && (
        <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-5">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
            Event Frequency by Month (UTC)
          </h3>
          <div className="mt-4 h-48 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={monthlySeries}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1f2d4d" />
                <XAxis dataKey="month" stroke="#94a3b8" fontSize={12} />
                <YAxis
                  allowDecimals={false}
                  stroke="#94a3b8"
                  fontSize={12}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#0b1120',
                    borderColor: '#1f2d4d',
                    color: '#f1f5f9',
                    fontSize: '12px',
                  }}
                />
                <Bar dataKey="events" fill="#06b6d4" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      <div className="relative space-y-3 border-l-2 border-slate-800 pl-5">
        {events.map((evt) => {
          const isSelected = selectedEventId === evt.id;
          return (
            <button
              key={evt.id}
              type="button"
              onClick={() => onSelectEvent(evt)}
              className={`relative block w-full rounded-xl border p-4 text-left transition ${
                isSelected
                  ? 'border-cyan-500/60 bg-cyan-500/10'
                  : 'border-slate-800/80 bg-obsidian-900/80 hover:border-slate-700'
              }`}
            >
              <span
                className={`absolute -left-[27px] top-5 h-3 w-3 rounded-full border-2 ${
                  isSelected
                    ? 'border-cyan-300 bg-cyan-400'
                    : 'border-slate-600 bg-obsidian-950'
                }`}
              />

              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="rounded bg-violet-500/15 px-2 py-0.5 font-mono text-[11px] text-violet-300">
                  {evt.event_type}
                </span>
                <span className="inline-flex items-center gap-1 font-mono text-xs text-cyan-300">
                  <Calendar className="h-3.5 w-3.5" />
                  {formatUtcDate(evt.event_time)}
                </span>
              </div>

              <h4 className="mt-2 text-sm font-semibold text-slate-100">
                {evt.title}
              </h4>
              <p className="mt-1 text-xs text-slate-400">{evt.description}</p>

              <div className="mt-2.5 flex flex-wrap items-center gap-4 text-[11px] text-slate-400">
                {evt.participant_names.length > 0 && (
                  <span className="inline-flex items-center gap-1">
                    <Users className="h-3 w-3 text-cyan-400" />
                    {evt.participant_names.join(', ')}
                  </span>
                )}
                {evt.source_document && (
                  <span className="inline-flex items-center gap-1 font-mono">
                    <FileText className="h-3 w-3 text-blue-400" />
                    {evt.source_document}
                  </span>
                )}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
