import { Clock, FileText, Filter, RefreshCw } from 'lucide-react';
import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type FormEvent,
} from 'react';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { LoadingState } from '../components/common/LoadingState';
import { TimelineView } from '../components/timeline/TimelineView';
import { extractApiErrorMessage } from '../services/api';
import { listEntities } from '../services/graphService';
import {
  fetchTimeline,
  type TimelineFilterParams,
} from '../services/timelineService';
import type { EntityNode, TimelineEvent } from '../types/graph';
import { formatShortDate, formatUtcDate } from '../utils/formatters';

export function TimelinePage() {
  const [events, setEvents] = useState<TimelineEvent[]>([]);
  const [entities, setEntities] = useState<EntityNode[]>([]);
  const [selectedEvent, setSelectedEvent] = useState<TimelineEvent | null>(
    null,
  );
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [entityId, setEntityId] = useState('');
  const [eventTypeFilter, setEventTypeFilter] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const loadTimeline = useCallback(async (filters: TimelineFilterParams = {}) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchTimeline(filters);
      setEvents(res.events);
      setSelectedEvent(res.events[0] ?? null);
    } catch (err) {
      setError(extractApiErrorMessage(err));
      setEvents([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadTimeline({});
    void listEntities({ limit: 200 })
      .then((res) => setEntities(res.items))
      .catch(() => setEntities([]));
  }, [loadTimeline]);

  const eventTypes = useMemo(
    () => Array.from(new Set(events.map((e) => e.event_type))).sort(),
    [events],
  );

  const visibleEvents = useMemo(() => {
    if (!eventTypeFilter) return events;
    return events.filter((e) => e.event_type === eventTypeFilter);
  }, [events, eventTypeFilter]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    await loadTimeline({
      entity_id: entityId || undefined,
      start_date: startDate || undefined,
      end_date: endDate || undefined,
    });
  }

  async function handleReset() {
    setEntityId('');
    setEventTypeFilter('');
    setStartDate('');
    setEndDate('');
    await loadTimeline({});
  }

  return (
    <div className="space-y-5">
      <form
        onSubmit={(e) => void handleSubmit(e)}
        className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-4"
      >
        <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
          <Filter className="h-3.5 w-3.5 text-cyan-400" />
          <span>Chronological Event Filters (UTC)</span>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <select
            aria-label="Filter timeline by entity"
            value={entityId}
            onChange={(e) => setEntityId(e.target.value)}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-500"
          >
            <option value="">All Entities</option>
            {entities.map((ent) => (
              <option key={ent.id} value={ent.id}>
                {ent.name} ({ent.entity_type})
              </option>
            ))}
          </select>

          <select
            aria-label="Filter timeline by event type"
            value={eventTypeFilter}
            onChange={(e) => setEventTypeFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-500"
          >
            <option value="">All Event Types</option>
            {eventTypes.map((et) => (
              <option key={et} value={et}>
                {et}
              </option>
            ))}
          </select>

          <input
            type="date"
            aria-label="Timeline start date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-500"
          />

          <input
            type="date"
            aria-label="Timeline end date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-500"
          />
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-3 font-mono text-xs text-slate-400">
            <span>{visibleEvents.length} chronological event(s)</span>
            {visibleEvents.length > 0 && (
              <span className="text-cyan-400">
                Span: {formatShortDate(visibleEvents[0].event_time)} →{' '}
                {formatShortDate(visibleEvents[visibleEvents.length - 1].event_time)}
              </span>
            )}
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => void handleReset()}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-1.5 text-xs text-slate-300"
            >
              <RefreshCw className="h-3 w-3" />
              Reset
            </button>
            <button
              type="submit"
              className="rounded-lg bg-cyan-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-cyan-500"
            >
              Filter Timeline
            </button>
          </div>
        </div>
      </form>

      {error && (
        <ErrorMessage
          title="Unable to load timeline"
          message={error}
          onRetry={() => void loadTimeline({})}
        />
      )}

      {loading ? (
        <LoadingState message="Reconstructing chronological UTC timeline..." />
      ) : visibleEvents.length === 0 ? (
        <EmptyState
          icon={<Clock className="h-6 w-6" />}
          title="No timeline events matched"
          description="Seed Neo4j or ingest enterprise documents with timestamps to view chronological events."
        />
      ) : (
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
          <div className="xl:col-span-8">
            <TimelineView
              events={visibleEvents}
              selectedEventId={selectedEvent?.id ?? null}
              onSelectEvent={setSelectedEvent}
            />
          </div>

          <aside className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-5 xl:col-span-4">
            {selectedEvent ? (
              <div className="space-y-3 text-xs">
                <span className="rounded-full border border-violet-500/30 bg-violet-500/10 px-2.5 py-0.5 font-mono text-violet-300">
                  {selectedEvent.event_type}
                </span>
                <h3 className="text-base font-semibold text-slate-100">
                  {selectedEvent.title}
                </h3>
                <p className="text-slate-300">{selectedEvent.description}</p>
                <p className="font-mono text-cyan-300">
                  <strong>Event Time:</strong>{' '}
                  {formatUtcDate(selectedEvent.event_time)}
                </p>
                <p className="font-mono text-slate-500">
                  <strong>Recorded At:</strong>{' '}
                  {formatUtcDate(selectedEvent.recorded_at)}
                </p>
                {selectedEvent.participant_names.length > 0 && (
                  <p className="text-slate-300">
                    <strong>Entities:</strong>{' '}
                    {selectedEvent.participant_names.join(', ')}
                  </p>
                )}
                {selectedEvent.location_or_target && (
                  <p className="text-slate-300">
                    <strong>Target:</strong> {selectedEvent.location_or_target}
                  </p>
                )}
                <p className="inline-flex items-center gap-1 font-mono text-blue-300">
                  <FileText className="h-3.5 w-3.5" />
                  <span>{selectedEvent.source_document ?? 'Unknown'}</span>
                </p>
                {selectedEvent.evidence_passage && (
                  <blockquote className="rounded-lg border-l-2 border-cyan-500 bg-obsidian-950 p-3 text-slate-200">
                    {selectedEvent.evidence_passage}
                  </blockquote>
                )}
              </div>
            ) : (
              <p className="text-xs text-slate-400">
                Select an event to inspect its supporting passage.
              </p>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}
