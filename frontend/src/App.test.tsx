import { render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import App from './App';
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
      timestamp_utc: '2026-12-16T12:00:00Z',
      components: {
        api: { status: 'healthy', detail: 'FastAPI service is running.' },
        neo4j: {
          status: 'not_configured',
          detail: 'Neo4j connection not configured yet (Phase 2 pending).',
        },
        llm_provider: {
          status: 'not_configured',
          detail: "Provider 'openai' API key not set (Phase 5 pending).",
        },
      },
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
  });
});
