import { Loader2 } from 'lucide-react';

interface LoadingStateProps {
  message?: string;
}

export function LoadingState({ message = 'Loading workspace data...' }: LoadingStateProps) {
  return (
    <div
      className="flex flex-col items-center justify-center rounded-xl border border-slate-800/80 bg-obsidian-900/70 p-10 text-center"
      role="status"
      aria-live="polite"
    >
      <Loader2 className="h-8 w-8 animate-spin text-cyan-400" />
      <p className="mt-3 text-sm font-medium text-slate-300">{message}</p>
    </div>
  );
}
