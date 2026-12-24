import { lazy, Suspense } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { LoadingState } from './components/common/LoadingState';
import { MainLayout } from './layouts/MainLayout';
import { DashboardPage } from './pages/DashboardPage';

const DocumentsPage = lazy(() =>
  import('./pages/DocumentsPage').then((m) => ({ default: m.DocumentsPage })),
);
const ProcessingPage = lazy(() =>
  import('./pages/ProcessingPage').then((m) => ({ default: m.ProcessingPage })),
);
const KnowledgeGraphPage = lazy(() =>
  import('./pages/KnowledgeGraphPage').then((m) => ({
    default: m.KnowledgeGraphPage,
  })),
);
const InvestigationsPage = lazy(() =>
  import('./pages/InvestigationsPage').then((m) => ({
    default: m.InvestigationsPage,
  })),
);
const TimelinePage = lazy(() =>
  import('./pages/TimelinePage').then((m) => ({ default: m.TimelinePage })),
);
const EvidencePage = lazy(() =>
  import('./pages/EvidencePage').then((m) => ({ default: m.EvidencePage })),
);
const SettingsPage = lazy(() =>
  import('./pages/SettingsPage').then((m) => ({ default: m.SettingsPage })),
);

function LazyRoute({ children }: { children: JSX.Element }) {
  return (
    <Suspense fallback={<LoadingState message="Loading forensic module..." />}>
      {children}
    </Suspense>
  );
}

export function App() {
  return (
    <BrowserRouter
      future={{ v7_startTransition: true, v7_relativeSplatPath: true }}
    >
      <Routes>
        <Route element={<MainLayout />}>
          <Route path="/" element={<DashboardPage />} />
          <Route
            path="/documents"
            element={
              <LazyRoute>
                <DocumentsPage />
              </LazyRoute>
            }
          />
          <Route
            path="/processing"
            element={
              <LazyRoute>
                <ProcessingPage />
              </LazyRoute>
            }
          />
          <Route
            path="/graph"
            element={
              <LazyRoute>
                <KnowledgeGraphPage />
              </LazyRoute>
            }
          />
          <Route
            path="/investigations"
            element={
              <LazyRoute>
                <InvestigationsPage />
              </LazyRoute>
            }
          />
          <Route
            path="/timeline"
            element={
              <LazyRoute>
                <TimelinePage />
              </LazyRoute>
            }
          />
          <Route
            path="/evidence"
            element={
              <LazyRoute>
                <EvidencePage />
              </LazyRoute>
            }
          />
          <Route
            path="/settings"
            element={
              <LazyRoute>
                <SettingsPage />
              </LazyRoute>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
