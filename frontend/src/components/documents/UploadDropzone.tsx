import { FileUp, UploadCloud } from 'lucide-react';
import { useRef, useState, type ChangeEvent, type DragEvent } from 'react';

interface UploadDropzoneProps {
  onUpload: (file: File, sourceSystem: string) => Promise<void>;
  uploading: boolean;
  progress: number;
  maxSizeMb?: number;
}

const ACCEPTED_EXTENSIONS = ['pdf', 'csv', 'json', 'txt'];

export function UploadDropzone({
  onUpload,
  uploading,
  progress,
  maxSizeMb = 25,
}: UploadDropzoneProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [sourceSystem, setSourceSystem] = useState('manual_upload');
  const [localError, setLocalError] = useState<string | null>(null);

  async function handleFileSelection(file: File | undefined) {
    if (!file) return;
    setLocalError(null);

    const ext = file.name.split('.').pop()?.toLowerCase() ?? '';
    if (!ACCEPTED_EXTENSIONS.includes(ext)) {
      setLocalError(
        `Unsupported file type '.${ext}'. Supported formats: PDF, CSV, JSON, TXT.`,
      );
      return;
    }
    if (file.size === 0) {
      setLocalError('Selected file is empty.');
      return;
    }
    if (file.size > maxSizeMb * 1024 * 1024) {
      setLocalError(`File exceeds ${maxSizeMb} MB upload limit.`);
      return;
    }

    await onUpload(file, sourceSystem.trim() || 'manual_upload');
  }

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragActive(false);
    if (uploading) return;
    void handleFileSelection(e.dataTransfer.files?.[0]);
  }

  function handleChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = '';
    void handleFileSelection(file);
  }

  return (
    <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-5">
      <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-sm font-semibold text-slate-100">
            Ingest Enterprise Record
          </h2>
          <p className="text-xs text-slate-400">
            Supported: PDF, CSV, JSON, TXT (up to {maxSizeMb} MB). Stored privately for local forensic indexing.
          </p>
        </div>

        <label className="flex items-center gap-2 text-xs text-slate-300">
          <span className="text-slate-400">Source System:</span>
          <input
            type="text"
            value={sourceSystem}
            onChange={(e) => setSourceSystem(e.target.value)}
            placeholder="manual_upload"
            disabled={uploading}
            className="rounded-lg border border-slate-700 bg-obsidian-950 px-2.5 py-1.5 text-xs text-slate-100 outline-none focus:border-cyan-500"
          />
        </label>
      </div>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={handleDrop}
        className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-8 text-center transition ${
          dragActive
            ? 'border-cyan-400 bg-cyan-500/10'
            : 'border-slate-700/80 bg-obsidian-950/60 hover:border-slate-600'
        }`}
      >
        <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-slate-700 bg-obsidian-800 text-cyan-400">
          <UploadCloud className="h-5 w-5" />
        </div>
        <p className="mt-3 text-sm font-medium text-slate-200">
          Drag and drop an enterprise record here, or browse
        </p>
        <p className="mt-1 text-xs text-slate-400">
          HR ledgers, project rosters, IAM logs, or forensic memos
        </p>

        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.csv,.json,.txt"
          onChange={handleChange}
          className="hidden"
          aria-label="Upload enterprise document"
        />

        <button
          type="button"
          disabled={uploading}
          onClick={() => inputRef.current?.click()}
          className="mt-4 inline-flex items-center gap-2 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-4 py-2 text-xs font-semibold text-cyan-200 transition hover:bg-cyan-500/25 disabled:opacity-50"
        >
          <FileUp className="h-3.5 w-3.5" />
          {uploading ? `Uploading (${progress}%)...` : 'Select File'}
        </button>

        {uploading && (
          <div className="mt-4 w-full max-w-xs overflow-hidden rounded-full bg-slate-800">
            <div
              className="h-1.5 bg-gradient-to-r from-blue-500 to-cyan-400 transition-all"
              style={{ width: `${Math.max(progress, 10)}%` }}
            />
          </div>
        )}
      </div>

      {localError && (
        <p className="mt-3 text-xs font-medium text-rose-400" role="alert">
          {localError}
        </p>
      )}
    </div>
  );
}
