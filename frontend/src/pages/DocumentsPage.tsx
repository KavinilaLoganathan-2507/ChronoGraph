import { Eye, Play, RefreshCw, Trash2 } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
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

export function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentSummary[]>([]);
  const [selectedDoc, setSelectedDoc] = useState<DocumentRecord | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [actionDocId, setActionDocId] = useState<string | null>(null);
  const [banner, setBanner] = useState<string | null>(null);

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
        const busy = actionDocId === row.id;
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

      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
          Uploaded Records ({documents.length})
        </h2>
        <button
          type="button"
          onClick={() => void loadDocuments()}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-obsidian-900 px-3 py-1.5 text-xs text-slate-300 hover:border-slate-700"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh
        </button>
      </div>

      {loading ? (
        <LoadingState message="Loading uploaded enterprise documents..." />
      ) : documents.length === 0 ? (
        <EmptyState
          title="No documents uploaded yet"
          description="Upload a PDF, CSV, JSON, or TXT enterprise record above to extract entities, temporal relationships, and forensic events."
        />
      ) : (
        <DataTable
          columns={columns}
          rows={documents}
          rowKey={(row) => row.id}
          selectedKey={selectedDoc?.id}
          onRowClick={(row) => void handleInspect(row.id)}
        />
      )}

      {selectedDoc && (
        <div className="space-y-4">
          <ProcessingStatus document={selectedDoc} />

          {selectedDoc.chunks.length > 0 && (
            <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-5">
              <h3 className="text-sm font-semibold text-slate-100">
                Extracted Text Chunks ({selectedDoc.chunk_count})
              </h3>
              <div className="mt-3 grid grid-cols-1 gap-3 md:grid-cols-2">
                {selectedDoc.chunks.slice(0, 6).map((chunk) => (
                  <div
                    key={chunk.chunk_id}
                    className="rounded-lg border border-slate-800 bg-obsidian-950/70 p-3 text-xs text-slate-300"
                  >
                    <p className="font-mono text-[11px] text-cyan-400">
                      {chunk.chunk_id} [{chunk.char_start}..{chunk.char_end}]
                    </p>
                    <p className="mt-1.5 whitespace-pre-line">{chunk.preview}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
