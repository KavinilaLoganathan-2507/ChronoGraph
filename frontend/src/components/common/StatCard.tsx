import type { ReactNode } from 'react';

interface StatCardProps {
  label: string;
  value: string | number;
  helperText?: string;
  icon: ReactNode;
  accent?: 'blue' | 'cyan' | 'violet' | 'emerald';
}

const accentStyles: Record<NonNullable<StatCardProps['accent']>, string> = {
  blue: 'text-blue-400 bg-blue-500/10 border-blue-500/25',
  cyan: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/25',
  violet: 'text-violet-400 bg-violet-500/10 border-violet-500/25',
  emerald: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/25',
};

export function StatCard({
  label,
  value,
  helperText,
  icon,
  accent = 'cyan',
}: StatCardProps) {
  return (
    <div className="forensic-card group rounded-xl border border-slate-800/90 bg-obsidian-900/85 p-5 transition hover:border-slate-700/90 hover:bg-obsidian-900">
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            {label}
          </p>
          <p className="mt-2 font-mono text-2xl font-semibold tabular-nums tracking-tight text-slate-50">
            {value}
          </p>
          {helperText && (
            <p className="mt-1.5 text-xs text-slate-400">{helperText}</p>
          )}
        </div>
        <div
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border transition group-hover:scale-105 ${accentStyles[accent]}`}
        >
          {icon}
        </div>
      </div>
    </div>
  );
}
