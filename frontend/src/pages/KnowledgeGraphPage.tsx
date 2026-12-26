import {
  Crosshair,
  Filter,
  GitCompare,
  Network,
  RefreshCw,
  Search,
} from 'lucide-react';
import { useCallback, useEffect, useMemo, useState, type FormEvent } from 'react';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { LoadingState } from '../components/common/LoadingState';
import { GraphCanvas } from '../components/graph/GraphCanvas';
import { extractApiErrorMessage } from '../services/api';
import {
  fetchGraph,
  fetchNeighborhood,
  getEntityDetail,
  type GraphFilterParams,
} from '../services/graphService';
import { compareEntityPeriods } from '../services/temporalService';
import type {
  EntityDetailResponse,
  GraphEdge,
  GraphNode,
} from '../types/graph';
import type { PeriodComparisonResponse } from '../types/temporal';
import { formatUtcDate, getEntityColor } from '../utils/formatters';

const ENTITY_TYPES = [
  'Employee',
  'Department',
  'Project',
  'Organization',
  'System',
  'Location',
];

const REL_TYPES = [
  'WORKS_IN',
  'ASSIGNED_TO',
  'MANAGES',
  'TRANSFERRED_TO',
  'MEMBER_OF',
  'PARTICIPATED_IN',
  'CONNECTED_TO',
  'LOCATED_IN',
];

export function KnowledgeGraphPage() {
  const [nodes, setNodes] = useState<GraphNode[]>([]);
  const [edges, setEdges] = useState<GraphEdge[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [entityType, setEntityType] = useState('');
  const [relType, setRelType] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [sourceDocument, setSourceDocument] = useState('');
  const [nodeSearch, setNodeSearch] = useState('');

  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [selectedEdge, setSelectedEdge] = useState<GraphEdge | null>(null);
  const [entityHistory, setEntityHistory] =
    useState<EntityDetailResponse | null>(null);

  const [compareTimeA, setCompareTimeA] = useState('2026-04-15');
  const [compareTimeB, setCompareTimeB] = useState('2026-06-15');
  const [comparison, setComparison] =
    useState<PeriodComparisonResponse | null>(null);
  const [comparing, setComparing] = useState(false);

  const loadGraph = useCallback(async (filters: GraphFilterParams = {}) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchGraph(filters);
      setNodes(res.nodes);
      setEdges(res.edges);
    } catch (err) {
      setError(extractApiErrorMessage(err));
      setNodes([]);
      setEdges([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadGraph({});
  }, [loadGraph]);

  const visibleNodes = useMemo(() => {
    const q = nodeSearch.trim().toLowerCase();
    if (!q) return nodes;
    return nodes.filter(
      (n) =>
        n.name.toLowerCase().includes(q) ||
        n.id.toLowerCase().includes(q) ||
        n.entity_type.toLowerCase().includes(q),
    );
  }, [nodes, nodeSearch]);

  const visibleEdges = useMemo(() => {
    if (!nodeSearch.trim()) return edges;
    const ids = new Set(visibleNodes.map((n) => n.id));
    return edges.filter((e) => ids.has(e.source) && ids.has(e.target));
  }, [edges, visibleNodes, nodeSearch]);

  async function handleFilterSubmit(e: FormEvent) {
    e.preventDefault();
    setSelectedNode(null);
    setSelectedEdge(null);
    setEntityHistory(null);
    setComparison(null);
    await loadGraph({
      entity_type: entityType || undefined,
      rel_type: relType || undefined,
      start_date: startDate || undefined,
      end_date: endDate || undefined,
      source_document: sourceDocument.trim() || undefined,
    });
  }

  async function handleResetFilters() {
    setEntityType('');
    setRelType('');
    setStartDate('');
    setEndDate('');
    setSourceDocument('');
    setNodeSearch('');
    setSelectedNode(null);
    setSelectedEdge(null);
    setEntityHistory(null);
    setComparison(null);
    await loadGraph({});
  }

  async function handleSelectNode(node: GraphNode) {
    setSelectedNode(node);
    setSelectedEdge(null);
    setComparison(null);
    try {
      const detail = await getEntityDetail(node.id);
      setEntityHistory(detail);
    } catch {
      setEntityHistory(null);
    }
  }

  function handleSelectEdge(edge: GraphEdge) {
    setSelectedEdge(edge);
    setSelectedNode(null);
    setEntityHistory(null);
    setComparison(null);
  }

  async function handleFocusNeighborhood(entityId: string) {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchNeighborhood(entityId);
      setNodes(res.nodes);
      setEdges(res.edges);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }

  async function handleComparePeriods() {
    if (!selectedNode || !compareTimeA || !compareTimeB) return;
    setComparing(true);
    try {
      const res = await compareEntityPeriods(
        selectedNode.id,
        compareTimeA,
        compareTimeB,
      );
      setComparison(res);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setComparing(false);
    }
  }

  return (
    <div className="space-y-5">
      <form
        onSubmit={(e) => void handleFilterSubmit(e)}
        className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-4"
      >
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
            <Filter className="h-3.5 w-3.5 text-cyan-400" />
            <span>Temporal Graph Filters</span>
          </div>

          <div className="relative w-full sm:w-64">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-500" />
            <input
              type="text"
              aria-label="Search visible graph nodes"
              value={nodeSearch}
              onChange={(e) => setNodeSearch(e.target.value)}
              placeholder="Filter visible nodes by name..."
              className="w-full rounded-lg border border-slate-700 bg-obsidian-950 py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder-slate-500 outline-none focus:border-cyan-500"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <select
            aria-label="Filter by entity type"
            value={entityType}
            onChange={(e) => setEntityType(e.target.value)}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-500"
          >
            <option value="">All Entity Types</option>
            {ENTITY_TYPES.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by relationship type"
            value={relType}
            onChange={(e) => setRelType(e.target.value)}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-500"
          >
            <option value="">All Relationships</option>
            {REL_TYPES.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>

          <input
            type="date"
            aria-label="Start date UTC"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-500"
          />

          <input
            type="date"
            aria-label="End date UTC"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-slate-100 outline-none focus:border-cyan-500"
          />

          <input
            type="text"
            aria-label="Filter by source document"
            value={sourceDocument}
            onChange={(e) => setSourceDocument(e.target.value)}
            placeholder="Source doc ID (e.g. doc_hr_ledger_2026)"
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-slate-100 placeholder-slate-500 outline-none focus:border-cyan-500"
          />
        </div>

        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <p className="font-mono text-xs text-slate-400">
            Showing {visibleNodes.length} node(s) and {visibleEdges.length} temporal edge(s)
          </p>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => void handleResetFilters()}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-1.5 text-xs text-slate-300 hover:border-slate-500"
            >
              <RefreshCw className="h-3 w-3" />
              Reset
            </button>
            <button
              type="submit"
              className="rounded-lg bg-cyan-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-cyan-500"
            >
              Apply Filters
            </button>
          </div>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-slate-800/80 pt-3 text-[11px] text-slate-400">
          {ENTITY_TYPES.map((t) => {
            const c = getEntityColor(t);
            return (
              <span key={t} className="inline-flex items-center gap-1.5">
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ backgroundColor: c.hex }}
                />
                {t}
              </span>
            );
          })}
          <span className="ml-auto inline-flex items-center gap-3 font-mono text-[10px]">
            <span className="inline-flex items-center gap-1 text-cyan-300">
              <span className="inline-block h-0.5 w-4 bg-cyan-400" /> Active
            </span>
            <span className="inline-flex items-center gap-1 text-slate-400">
              <span className="inline-block h-0.5 w-4 border-t border-dashed border-slate-400" />{' '}
              Historical (valid_to)
            </span>
          </span>
        </div>
      </form>

      {error && (
        <ErrorMessage
          title="Unable to load Neo4j graph"
          message={error}
          onRetry={() => void loadGraph({})}
        />
      )}

      {loading ? (
        <LoadingState message="Loading Neo4j Temporal Knowledge Graph..." />
      ) : visibleNodes.length === 0 ? (
        <EmptyState
          icon={<Network className="h-6 w-6" />}
          title="No graph nodes matched your filters"
          description="Seed Neo4j with synthetic data or process uploaded documents, or clear active graph filters."
        />
      ) : (
        <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
          <div className="xl:col-span-8">
            <GraphCanvas
              nodes={visibleNodes}
              edges={visibleEdges}
              selectedNodeId={selectedNode?.id ?? null}
              selectedEdgeId={selectedEdge?.rel_id ?? null}
              onSelectNode={(n) => void handleSelectNode(n)}
              onSelectEdge={handleSelectEdge}
            />
          </div>

          <aside className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-5 xl:col-span-4">
            {selectedNode ? (
              <div className="space-y-4">
                <div>
                  <span
                    className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium ${
                      getEntityColor(selectedNode.entity_type).bg
                    } ${getEntityColor(selectedNode.entity_type).border} ${
                      getEntityColor(selectedNode.entity_type).text
                    }`}
                  >
                    {selectedNode.entity_type}
                  </span>
                  <h3 className="mt-2 text-base font-semibold text-slate-100">
                    {selectedNode.name}
                  </h3>
                  <p className="font-mono text-xs text-slate-500">
                    {selectedNode.id}
                  </p>
                  {selectedNode.description && (
                    <p className="mt-2 text-xs leading-relaxed text-slate-300">
                      {selectedNode.description}
                    </p>
                  )}
                  <button
                    type="button"
                    onClick={() => void handleFocusNeighborhood(selectedNode.id)}
                    className="mt-3 inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-2.5 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
                  >
                    <Crosshair className="h-3.5 w-3.5" />
                    Focus 1-Hop Neighborhood
                  </button>
                </div>

                <div className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-3">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-violet-300">
                    <GitCompare className="h-3.5 w-3.5" />
                    <span>Compare Two Dates (UTC)</span>
                  </div>
                  <div className="mt-2 grid grid-cols-2 gap-2">
                    <input
                      type="date"
                      aria-label="Comparison date A"
                      value={compareTimeA}
                      onChange={(e) => setCompareTimeA(e.target.value)}
                      className="rounded border border-slate-700 bg-obsidian-900 px-2 py-1 text-[11px] text-slate-100 outline-none focus:border-cyan-500"
                    />
                    <input
                      type="date"
                      aria-label="Comparison date B"
                      value={compareTimeB}
                      onChange={(e) => setCompareTimeB(e.target.value)}
                      className="rounded border border-slate-700 bg-obsidian-900 px-2 py-1 text-[11px] text-slate-100 outline-none focus:border-cyan-500"
                    />
                  </div>
                  <button
                    type="button"
                    disabled={comparing}
                    onClick={() => void handleComparePeriods()}
                    className="mt-2 w-full rounded-lg border border-violet-500/40 bg-violet-500/15 py-1.5 text-xs font-semibold text-violet-200 hover:bg-violet-500/25 disabled:opacity-50"
                  >
                    {comparing ? 'Comparing...' : 'Compare Periods'}
                  </button>

                  {comparison && (
                    <div className="mt-2.5 space-y-1.5 border-t border-slate-800 pt-2 text-[11px] text-slate-300">
                      <p className="font-medium text-slate-100">
                        {comparison.summary}
                      </p>
                      {comparison.changes.map((ch, idx) => (
                        <div
                          key={`${ch.target_id}-${idx}`}
                          className="rounded border border-slate-800 bg-obsidian-900 px-2 py-1"
                        >
                          <span className="font-mono text-[10px] text-violet-300">
                            {ch.change_kind}
                          </span>{' '}
                          · {ch.target_name} ({ch.before_role ?? 'None'} →{' '}
                          {ch.after_role ?? 'Ended'})
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {entityHistory && (
                  <div className="border-t border-slate-800 pt-3">
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                      Historical Relationships ({entityHistory.relationships.length})
                    </h4>
                    <ul className="mt-2 max-h-60 space-y-2 overflow-y-auto pr-1">
                      {entityHistory.relationships.map((rel) => (
                        <li
                          key={rel.rel_id}
                          className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-2.5 text-xs"
                        >
                          <p className="font-medium text-cyan-300">
                            {rel.source_name} [{rel.rel_type}] {rel.target_name}
                          </p>
                          {rel.role && (
                            <p className="text-slate-300">Role: {rel.role}</p>
                          )}
                          <p className="mt-1 font-mono text-[11px] text-slate-400">
                            {formatUtcDate(rel.valid_from)} →{' '}
                            {formatUtcDate(rel.valid_to)}
                          </p>
                          {rel.evidence_passage && (
                            <p className="mt-1 text-[11px] text-slate-400">
                              {rel.evidence_passage}
                            </p>
                          )}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            ) : selectedEdge ? (
              <div className="space-y-3 text-xs">
                <span className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-0.5 font-mono text-cyan-300">
                  {selectedEdge.rel_type}
                </span>
                <h3 className="text-sm font-semibold text-slate-100">
                  {selectedEdge.source} → {selectedEdge.target}
                </h3>
                {selectedEdge.role && (
                  <p className="text-slate-300">
                    <strong>Role:</strong> {selectedEdge.role}
                  </p>
                )}
                <p className="font-mono text-slate-400">
                  <strong>Valid From:</strong> {formatUtcDate(selectedEdge.valid_from)}
                </p>
                <p className="font-mono text-slate-400">
                  <strong>Valid To:</strong> {formatUtcDate(selectedEdge.valid_to)}
                </p>
                <p className="font-mono text-slate-400">
                  <strong>Event Time:</strong> {formatUtcDate(selectedEdge.event_time)}
                </p>
                <p className="font-mono text-slate-500">
                  <strong>Recorded At:</strong> {formatUtcDate(selectedEdge.recorded_at)}
                </p>
                <p className="font-mono text-blue-300">
                  <strong>Source:</strong> {selectedEdge.source_document ?? 'N/A'}
                </p>
                {selectedEdge.evidence_passage && (
                  <blockquote className="rounded-lg border-l-2 border-cyan-500 bg-obsidian-950 p-2.5 text-slate-200">
                    {selectedEdge.evidence_passage}
                  </blockquote>
                )}
              </div>
            ) : (
              <div className="flex h-full min-h-[220px] flex-col items-center justify-center text-center text-xs text-slate-400">
                <Network className="mb-2 h-6 w-6 text-slate-500" />
                <p>
                  Select any node or relationship edge in the canvas to inspect temporal bounds, compare dates, or review source evidence.
                </p>
              </div>
            )}
          </aside>
        </div>
      )}
    </div>
  );
}
