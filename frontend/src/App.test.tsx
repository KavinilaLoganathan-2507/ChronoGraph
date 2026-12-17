import { render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import App from './App';
import * as dashboardService from './services/dashboardService';
import * as healthService from './services/healthService';

describe('ChronoGraph App Shell', () => {
  it('renders navigation shell and live backend health status', async () => {
    vi.spyOn(healthService, 'fetchHealth').mockResolvedValue({
      status: 'ok',
      service: 'ChronoGraph',
      title: 'Temporal GraphRAG for Enterprise Forensics',
      version: '0.1.0',
      environment: 'development',
      auth_mode: 'local_mvp_no_auth',
      timestamp_utc: '2026-12-17T12:00:00Z',
      components: {
        api: { status: 'healthy', detail: 'FastAPI service is running.' },
        neo4j: {
          status: 'healthy',
          detail: 'Connected to Neo4j at bolt://localhost:7687 (db=neo4j).',
        },
        llm_provider: {
          status: 'not_configured',
          detail: "Provider 'openai' API key not set (Phase 5 pending).",
        },
      },
    });

    vi.spyOn(dashboardService, 'fetchDashboardStats').mockResolvedValue({
      documents_processed: 4,
      entities_extracted: 25,
      relationships_created: 32,
      events_identified: 8,
      investigations_count: 0,
      neo4j_status: 'healthy',
      neo4j_detail: 'Connected to Neo4j',
    });

    vi.spyOn(dashboardService, 'fetchDashboardActivity').mockResolvedValue({
      items: [],
      total: 0,
    });

    render(<App />);

    expect(screen.getByText('ChronoGraph')).toBeInTheDocument();
    expect(screen.getByText('Documents')).toBeInTheDocument();
    expect(screen.getByText('Knowledge Graph')).toBeInTheDocument();
    expect(screen.getByText('Investigations')).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText('API Online (development)')).toBeInTheDocument();
    });

    expect(screen.getByText('FastAPI Core')).toBeInTheDocument();
    expect(screen.getByText('Neo4j Graph DB')).toBeInTheDocument();
    expect(screen.getByText('25')).toBeInTheDocument();
  });
});
