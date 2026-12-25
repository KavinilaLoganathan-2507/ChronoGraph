import { Eye, Play, RefreshCw, Search, Trash2 } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { DataTable, type DataTableColumn } from '../components/common/DataTable';
import { EmptyState } from '../components/common/EmptyState';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { LoadingState } from '../components/common/LoadingState';
import {
  ProcessingStatus,
  StatusBadge,
} from '../components/documents/ProcessingStatus';
import { UploadDropzone } from '../components/documents/UploadDropzone';
import { extractApiErrorMessage } from '../services/api';
import {
  deleteDocument,
  getDocumentDetail,
  listDocuments,
  processDocument,
  uploadDocument,
} from '../services/documentService';
import type { DocumentRecord, DocumentSummary } from '../types/document';
import { formatBytes, formatUtcDate } from '../utils/formatters';

type DetailTab = 'chunks' | 'entities' | 'relationships' | 'events';

export function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<DocumentRecord | null>(null);
  const [detailTab, setDetailTab] = useState<DetailTab>('chunks');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [actionDocId, setActionDocId] = useState<string | null>(null);
  const [batchProcessing, setBatchProcessing] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('');

  const loadDocuments = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await listDocuments();
      setDocuments(res.items);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDocuments();
  }, [loadDocuments]);

  const filteredDocuments = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return documents.filter((doc) => {
      if (statusFilter && doc.status !== statusFilter) return false;
      if (!q) return true;
      return (
        doc.filename.toLowerCase().includes(q) ||
        doc.source_system.toLowerCase().includes(q) ||
        doc.id.toLowerCase().includes(q)
      );
    });
  }, [documents, searchQuery, statusFilter]);

  const pendingDocs = useMemo(
    () => documents.filter((d) => d.status === 'uploaded'),
    [documents],
  );

  async function handleUpload(file: File, sourceSystem: string) {
    setUploading(true);
    setUploadProgress(0);
    setError(null);
    setBanner(null);
    try {
      const res = await uploadDocument(file, sourceSystem, setUploadProgress);
      setBanner(res.message);
      await loadDocuments();
      const detail = await getDocumentDetail(res.document.id);
      setSelectedDoc(detail);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  }

  async function handleProcess(docId: string) {
    setActionDocId(docId);
    setError(null);
    setBanner(null);
    try {
      const res = await processDocument(docId, false);
      setBanner(res.message);
      setSelectedDoc(res.document);
      await loadDocuments();
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setActionDocId(null);
    }
  }

  async function handleProcessAllPending() {
    if (pendingDocs.length === 0) return;
    setBatchProcessing(true);
    setError(null);
    setBanner(null);
    let completed = 0;
    try {
      for (const doc of pendingDocs) {
        const res = await processDocument(doc.id, false);
        setSelectedDoc(res.document);
        if (res.document.status === 'completed') completed += 1;
      }
      setBanner(
        `Processed ${pendingDocs.length} pending document(s) (${completed} succeeded).`,
      );
      await loadDocuments();
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setBatchProcessing(false);
    }
  }

  async function handleInspect(docId: string) {
    setActionDocId(docId);
    setError(null);
    try {
      const detail = await getDocumentDetail(docId);
      setSelectedDoc(detail);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setActionDocId(null);
    }
  }

  async function handleDelete(docId: string) {
    setActionDocId(docId);
    setError(null);
    setBanner(null);
    try {
      const res = await deleteDocument(docId);
      setBanner(res.message);
      if (selectedDoc?.id === docId) setSelectedDoc(null);
      await loadDocuments();
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setActionDocId(null);
    }
  }

  const columns: DataTableColumn<DocumentSummary>[] = [
    {
      key: 'filename',
      header: 'Document',
      render: (row) => (
        <div>
          <p className="font-medium text-slate-100">{row.filename}</p>
          <p className="font-mono text-[11px] text-slate-500">
            {row.id} · {row.doc_type.toUpperCase()} · {formatBytes(row.size_bytes)}
          </p>
        </div>
      ),
    },
    {
      key: 'source',
      header: 'Source',
      render: (row) => (
        <span className="font-mono text-xs text-slate-300">
          {row.source_system}
        </span>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} />,
    },
    {
      key: 'counts',
      header: 'Extracted',
      render: (row) => (
        <span className="font-mono text-xs text-slate-300">
          {row.entity_count}E / {row.relationship_count}R / {row.event_count}Ev
        </span>
      ),
    },
    {
      key: 'uploaded_at',
      header: 'Uploaded (UTC)',
      render: (row) => (
        <span className="font-mono text-xs text-slate-400">
          {formatUtcDate(row.uploaded_at)}
        </span>
      ),
    },
    {
      key: 'actions',
      header: 'Actions',
      render: (row) => {
        const busy = actionDocId === row.id || batchProcessing;
        return (
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              disabled={busy}
              onClick={(e) => {
                e.stopPropagation();
                void handleProcess(row.id);
              }}
              className="inline-flex items-center gap-1 rounded-md border border-cyan-500/40 bg-cyan-500/10 px-2.5 py-1 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20 disabled:opacity-50"
            >
              <Play className="h-3 w-3" />
              Process
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={(e) => {
                e.stopPropagation();
                void handleInspect(row.id);
              }}
              className="inline-flex items-center gap-1 rounded-md border border-slate-700 bg-obsidian-950 px-2 py-1 text-xs text-slate-300 hover:border-slate-500"
              title="Inspect document details"
            >
              <Eye className="h-3 w-3" />
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={(e) => {
                e.stopPropagation();
                void handleDelete(row.id);
              }}
              className="inline-flex items-center gap-1 rounded-md border border-rose-500/30 bg-rose-500/10 px-2 py-1 text-xs text-rose-300 hover:bg-rose-500/20"
              title="Delete document"
            >
              <Trash2 className="h-3 w-3" />
            </button>
          </div>
        );
      },
    },
  ];

  return (
    <div className="space-y-6">
      <UploadDropzone
        onUpload={handleUpload}
        uploading={uploading}
        progress={uploadProgress}
      />

      {banner && (
        <div className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-4 py-3 text-xs font-medium text-cyan-200">
          {banner}
        </div>
      )}

      {error && (
        <ErrorMessage
          title="Document operation error"
          message={error}
          onRetry={() => void loadDocuments()}
        />
      )}

      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
          Uploaded Records ({filteredDocuments.length} of {documents.length})
        </h2>

        <div className="flex flex-wrap items-center gap-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-500" />
            <input
              type="text"
              aria-label="Search uploaded documents"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Filter filename or source..."
              className="rounded-lg border border-slate-700 bg-obsidian-950 py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder-slate-500 outline-none focus:border-cyan-500"
            />
          </div>

          <select
            aria-label="Filter by processing status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-2.5 py-1.5 text-xs text-slate-100 outline-none focus:border-cyan-500"
          >
            <option value="">All Statuses</option>
            <option value="uploaded">uploaded</option>
            <option value="completed">completed</option>
            <option value="failed">failed</option>
          </select>

          {pendingDocs.length > 0 && (
            <button
              type="button"
              disabled={batchProcessing}
              onClick={() => void handleProcessAllPending()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-violet-500/40 bg-violet-500/15 px-3 py-1.5 text-xs font-medium text-violet-200 hover:bg-violet-500/25 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" />
              {batchProcessing
                ? 'Processing...'
                : `Process Pending (${pendingDocs.length})`}
            </button>
          )}

          <button
            type="button"
            onClick={() => void loadDocuments()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-obsidian-900 px-3 py-1.5 text-xs text-slate-300 hover:border-slate-700"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        </div>
      </div>

      {loading ? (
        <LoadingState message="Loading uploaded enterprise documents..." />
      ) : filteredDocuments.length === 0 ? (
        <EmptyState
          title="No documents uploaded yet"
          description="Upload a PDF, CSV, JSON, or TXT enterprise record above to extract entities, temporal relationships, and forensic events."
        />
      ) : (
        <DataTable
          columns={columns}
          rows={filteredDocuments}
          rowKey={(row) => row.id}
          selectedKey={selectedDoc?.id}
          onRowClick={(row) => void handleInspect(row.id)}
        />
      )}

      {selectedDoc && (
        <div className="space-y-4">
          <ProcessingStatus document={selectedDoc} />

          <div className="forensic-card rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-5">
            <div className="flex flex-wrap items-center gap-2 border-b border-slate-800 pb-3">
              {(
                [
                  ['chunks', `Chunks (${selectedDoc.chunks.length})`],
                  ['entities', `Entities (${selectedDoc.extracted_entities.length})`],
                  [
                    'relationships',
                    `Relationships (${selectedDoc.extracted_relationships.length})`,
                  ],
                  ['events', `Events (${selectedDoc.extracted_events.length})`],
                ] as [DetailTab, string][]
              ).map(([tabKey, label]) => (
                <button
                  key={tabKey}
                  type="button"
                  onClick={() => setDetailTab(tabKey)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                    detailTab === tabKey
                      ? 'border border-cyan-500/40 bg-cyan-500/15 text-cyan-200'
                      : 'border border-transparent text-slate-400 hover:bg-obsidian-800 hover:text-slate-200'
                  }`}
                >
                  {label}
                </button>
              ))}
            </div>

            {detailTab === 'chunks' && (
              <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
                {selectedDoc.chunks.length === 0 ? (
                  <p className="text-xs text-slate-500">
                    Process this document to inspect extracted text chunks.
                  </p>
                ) : (
                  selectedDoc.chunks.slice(0, 6).map((chunk) => (
                    <div
                      key={chunk.chunk_id}
                      className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-3 text-xs text-slate-300"
                    >
                      <p className="font-mono text-[11px] text-cyan-400">
                        {chunk.chunk_id} [{chunk.char_start}..{chunk.char_end}]
                      </p>
                      <p className="mt-1.5 whitespace-pre-line">{chunk.preview}</p>
                    </div>
                  ))
                )}
              </div>
            )}

            {detailTab === 'entities' && (
              <div className="mt-4 flex flex-wrap gap-2">
                {selectedDoc.extracted_entities.length === 0 ? (
                  <p className="text-xs text-slate-500">No extracted entities yet.</p>
                ) : (
                  selectedDoc.extracted_entities.map((ent, idx) => (
                    <span
                      key={`${ent.id ?? ent.name}-${idx}`}
                      className="rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-1.5 text-xs text-slate-200"
                    >
                      <strong className="text-cyan-300">{ent.name}</strong> ·{' '}
                      {ent.entity_type}
                    </span>
                  ))
                )}
              </div>
            )}

            {detailTab === 'relationships' && (
              <ul className="mt-4 space-y-2 text-xs">
                {selectedDoc.extracted_relationships.length === 0 ? (
                  <li className="text-slate-500">No extracted relationships yet.</li>
                ) : (
                  selectedDoc.extracted_relationships.map((rel, idx) => (
                    <li
                      key={`${rel.rel_id ?? idx}`}
                      className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-3"
                    >
                      <p className="font-medium text-cyan-300">
                        {rel.source_name} [{rel.rel_type}] {rel.target_name}
                        {rel.role ? ` (${rel.role})` : ''}
                      </p>
                      <p className="mt-1 font-mono text-[11px] text-slate-400">
                        {formatUtcDate(rel.valid_from)} → {formatUtcDate(rel.valid_to)}
                      </p>
                    </li>
                  ))
                )}
              </ul>
            )}

            {detailTab === 'events' && (
              <ul className="mt-4 space-y-2 text-xs">
                {selectedDoc.extracted_events.length === 0 ? (
                  <li className="text-slate-500">No extracted events yet.</li>
                ) : (
                  selectedDoc.extracted_events.map((evt, idx) => (
                    <li
                      key={`${evt.id ?? idx}`}
                      className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-3"
                    >
                      <p className="font-medium text-slate-100">{evt.title}</p>
                      <p className="mt-1 font-mono text-[11px] text-cyan-400">
                        {formatUtcDate(evt.event_time)}
                      </p>
                    </li>
                  ))
                )}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
