import {
  Activity,
  Clock,
  Cpu,
  FileSearch,
  FileText,
  LayoutDashboard,
  Network,
  Search,
  Settings,
  ShieldCheck,
  X,
} from 'lucide-react';
import { NavLink } from 'react-router-dom';
import { NAV_ITEMS, type NavItem } from '../../types/navigation';

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
}

interface NavGroup {
  label: string;
  paths: string[];
}

const NAV_GROUPS: NavGroup[] = [
  { label: 'Overview', paths: ['/'] },
  { label: 'Ingestion', paths: ['/documents', '/processing'] },
  {
    label: 'Forensic Workspace',
    paths: ['/graph', '/investigations', '/timeline', '/evidence'],
  },
  { label: 'System', paths: ['/settings'] },
];

function renderNavIcon(iconName: NavItem['iconName']) {
  const iconClass = 'h-4 w-4 shrink-0';
  switch (iconName) {
    case 'dashboard':
      return <LayoutDashboard className={iconClass} />;
    case 'documents':
      return <FileText className={iconClass} />;
    case 'processing':
      return <Cpu className={iconClass} />;
    case 'graph':
      return <Network className={iconClass} />;
    case 'investigations':
      return <Search className={iconClass} />;
    case 'timeline':
      return <Clock className={iconClass} />;
    case 'evidence':
      return <FileSearch className={iconClass} />;
    case 'settings':
      return <Settings className={iconClass} />;
  }
}

export function Sidebar({ isOpen, onClose }: SidebarProps) {
  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-30 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-800/90 bg-obsidian-900/95 backdrop-blur-md transition-transform duration-200 lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
        aria-label="Primary navigation"
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-800/90 px-5">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 via-cyan-500 to-violet-600 shadow-md shadow-cyan-500/20">
              <Activity className="h-4 w-4 text-white" />
            </div>
            <div>
              <span className="block text-sm font-semibold tracking-wide text-slate-50">
                ChronoGraph
              </span>
              <span className="block text-[10px] font-semibold uppercase tracking-widest text-cyan-400">
                Enterprise Forensics
              </span>
            </div>
          </div>

          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-200 lg:hidden"
            aria-label="Close navigation menu"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-4">
          {NAV_GROUPS.map((group) => {
            const items = NAV_ITEMS.filter((item) =>
              group.paths.includes(item.path),
            );
            return (
              <div key={group.label}>
                <p className="mb-1.5 px-3 text-[10px] font-semibold uppercase tracking-widest text-slate-500">
                  {group.label}
                </p>
                <div className="space-y-1">
                  {items.map((item) => (
                    <NavLink
                      key={item.path}
                      to={item.path}
                      end={item.path === '/'}
                      onClick={onClose}
                      className={({ isActive }) =>
                        `flex items-center gap-3 rounded-lg border px-3 py-2 text-sm font-medium transition ${
                          isActive
                            ? 'border-cyan-500/35 bg-cyan-500/10 text-cyan-200 shadow-sm shadow-cyan-500/5'
                            : 'border-transparent text-slate-400 hover:bg-obsidian-800/80 hover:text-slate-100'
                        }`
                      }
                    >
                      {renderNavIcon(item.iconName)}
                      <span>{item.label}</span>
                    </NavLink>
                  ))}
                </div>
              </div>
            );
          })}
        </nav>

        <div className="border-t border-slate-800/90 p-4">
          <div className="forensic-card rounded-xl border border-slate-800 bg-obsidian-950/80 p-3">
            <div className="flex items-center gap-2 text-xs font-semibold text-slate-200">
              <ShieldCheck className="h-3.5 w-3.5 text-cyan-400" />
              <span>Local MVP Mode</span>
            </div>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
              Authentication disabled for local development. All timestamps standardized in UTC.
            </p>
          </div>
        </div>
      </aside>
    </>
  );
}
