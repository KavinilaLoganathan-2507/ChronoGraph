import type { ReactNode } from 'react';

interface StatCardProps {
  label: string;
  value: string | number;
  helperText?: string;
  icon: ReactNode;
  accent?: 'blue' | 'cyan' | 'violet' | 'emerald';
}

const accentStyles: Record<NonNullable<StatCardProps['accent']>, string> = {
  blue: 'text-blue-400 bg-blue-500/10 border-blue-500/20',
  cyan: 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20',
  violet: 'text-violet-400 bg-violet-500/10 border-violet-500/20',
  emerald: 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20',
};

export function StatCard({
  label,
  value,
  helperText,
  icon,
  accent = 'cyan',
}: StatCardProps) {
  return (
    <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/80 p-5 transition hover:border-slate-700">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-400">
            {label}
          </p>
          <p className="mt-2 text-2xl font-semibold tracking-tight text-slate-100">
            {value}
          </p>
          {helperText && (
            <p className="mt-1 text-xs text-slate-400">{helperText}</p>
          )}
        </div>
        <div
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border ${accentStyles[accent]}`}
        >
          {icon}
        </div>
      </div>
    </div>
  );
}
