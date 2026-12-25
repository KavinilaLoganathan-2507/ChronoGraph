import { useCallback, useEffect, useState } from 'react';
import { Outlet, useLocation } from 'react-router-dom';
import { CommandPalette } from '../components/layout/CommandPalette';
import { Navbar } from '../components/layout/Navbar';
import { Sidebar } from '../components/layout/Sidebar';
import { extractApiErrorMessage } from '../services/api';
import { fetchHealth } from '../services/healthService';
import type { HealthResponse } from '../types/health';
import { NAV_ITEMS } from '../types/navigation';

export interface LayoutOutletContext {
  health: HealthResponse | null;
  healthLoading: boolean;
  healthError: string | null;
  refreshHealth: () => Promise<void>;
}

export function MainLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [quickJumpOpen, setQuickJumpOpen] = useState(false);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(true);
  const [healthError, setHealthError] = useState<string | null>(null);
  const location = useLocation();

  const refreshHealth = useCallback(async () => {
    setHealthLoading(true);
    setHealthError(null);
    try {
      const data = await fetchHealth();
      setHealth(data);
    } catch (err) {
      setHealth(null);
      setHealthError(extractApiErrorMessage(err));
    } finally {
      setHealthLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshHealth();
  }, [refreshHealth]);

  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setQuickJumpOpen((prev) => !prev);
      }
    }
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, []);

  const currentNav =
    NAV_ITEMS.find((item) => item.path === location.pathname) ?? NAV_ITEMS[0];

  const outletContext: LayoutOutletContext = {
    health,
    healthLoading,
    healthError,
    refreshHealth,
  };

  return (
    <div className="flex min-h-screen bg-obsidian-950 text-slate-100">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Navbar
          title={currentNav.label}
          subtitle={currentNav.description}
          health={health}
          healthLoading={healthLoading}
          onRefreshHealth={() => void refreshHealth()}
          onOpenSidebar={() => setSidebarOpen(true)}
          onOpenQuickJump={() => setQuickJumpOpen(true)}
        />

        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <div className="mx-auto max-w-7xl">
            <Outlet context={outletContext} />
          </div>
        </main>
      </div>

      <CommandPalette
        isOpen={quickJumpOpen}
        onClose={() => setQuickJumpOpen(false)}
      />
    </div>
  );
}
