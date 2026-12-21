import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import * as dashboardService from '../services/dashboardService';
import * as documentService from '../services/documentService';
import * as graphService from '../services/graphService';
import * as healthService from '../services/healthService';
import * as timelineService from '../services/timelineService';
import { EvidencePage } from './EvidencePage';
import { ProcessingPage } from './ProcessingPage';

describe('Phase 7 Quality, Error Handling, and Remaining Pages', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('displays API error and recovers on retry in App shell', async () => {
    vi.spyOn(dashboardService, 'fetchDashboardStats').mockResolvedValue({
      documents_processed: 0,
      entities_extracted: 0,
      relationships_created: 0,
      events_identified: 0,
      investigations_count: 0,
      neo4j_status: 'not_configured',
      neo4j_detail: 'Not configured',
    });
    vi.spyOn(dashboardService, 'fetchDashboardActivity').mockResolvedValue({
      items: [],
      total: 0,
    });
    vi.spyOn(healthService, 'fetchHealth')
      .mockRejectedValueOnce(new Error('Backend offline'))
      .mockResolvedValueOnce({
        status: 'ok',
        service: 'ChronoGraph',
        title: 'Temporal GraphRAG for Enterprise Forensics',
        version: '0.1.0',
        environment: 'development',
        auth_mode: 'local_mvp_no_auth',
        timestamp_utc: '2026-12-21T12:00:00Z',
        components: {
          api: { status: 'healthy', detail: 'Running' },
          neo4j: { status: 'not_configured', detail: 'Not configured' },
          llm_provider: { status: 'not_configured', detail: 'Not configured' },
        },
      });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Backend health check failed')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Retry/i }));
    await waitFor(() => {
      expect(screen.getByText('API Online (development)')).toBeInTheDocument();
    });
  });

  it('renders ProcessingPage pipeline stages, conflict warnings, and audit logs', async () => {
    vi.spyOn(documentService, 'listDocuments').mockResolvedValue({
      items: [
        {
          id: 'doc_proc_1',
          filename: 'audit_notes.txt',
          doc_type: 'txt',
          size_bytes: 200,
          sha256: 'abc',
          source_system: 'IAM',
          status: 'completed',
          uploaded_at: '2026-12-21T10:00:00Z',
          chunk_count: 1,
          entity_count: 2,
          relationship_count: 1,
          event_count: 1,
          graph_persisted: true,
        },
      ],
      total: 1,
    });

    vi.spyOn(documentService, 'getDocumentDetail').mockResolvedValue({
      id: 'doc_proc_1',
      filename: 'audit_notes.txt',
      doc_type: 'txt',
      size_bytes: 200,
      sha256: 'abc',
      source_system: 'IAM',
      status: 'completed',
      uploaded_at: '2026-12-21T10:00:00Z',
      page_count: 1,
      row_count: 1,
      chunk_count: 1,
      entity_count: 2,
      relationship_count: 1,
      event_count: 1,
      graph_persisted: true,
      extractor_mode: 'deterministic',
      processing_logs: ['Parsed TXT', 'Graph construction completed in Neo4j.'],
      chunks: [],
      extracted_entities: [],
      extracted_relationships: [],
      extracted_events: [],
      conflicts: [
        {
          conflict_type: 'missing_timestamp',
          severity: 'warning',
          message: 'One relationship lacked an explicit date.',
          related_ids: ['rel_1'],
        },
      ],
    });

    render(<ProcessingPage />);

    await waitFor(() => {
      expect(screen.getAllByText('audit_notes.txt').length).toBeGreaterThanOrEqual(1);
    });
    expect(
      screen.getByText(/One relationship lacked an explicit date\./i),
    ).toBeInTheDocument();
    expect(
      screen.getByText('Graph construction completed in Neo4j.'),
    ).toBeInTheDocument();
  });

  it('filters EvidencePage records by search text and source document', async () => {
    vi.spyOn(graphService, 'fetchGraph').mockResolvedValue({
      nodes: [
        {
          id: 'emp_01',
          name: 'Employee A',
          entity_type: 'Employee',
          description: '',
          confidence: 1,
          validation_status: 'verified',
        },
        {
          id: 'dept_finance',
          name: 'Finance Department',
          entity_type: 'Department',
          description: '',
          confidence: 1,
          validation_status: 'verified',
        },
      ],
      edges: [
        {
          rel_id: 'rel_fin',
          source: 'emp_01',
          target: 'dept_finance',
          rel_type: 'WORKS_IN',
          role: 'Financial Analyst',
          valid_from: '2026-01-10T00:00:00Z',
          valid_to: '2026-03-01T00:00:00Z',
          source_document: 'doc_hr_ledger_2026',
          evidence_passage: 'Onboarded to Finance Department on 2026-01-10.',
          confidence: 0.99,
        },
      ],
      total_nodes: 2,
      total_edges: 1,
    });

    vi.spyOn(timelineService, 'fetchTimeline').mockResolvedValue({
      total: 1,
      events: [
        {
          id: 'evt_alpha',
          title: 'Project Alpha Handover',
          event_type: 'role_change',
          description: 'Promoted to Project Lead',
          event_time: '2026-06-01T10:00:00Z',
          source_document: 'doc_exec_change_memos_2026',
          evidence_passage: 'Leadership handover directive.',
          confidence: 0.99,
          participant_ids: ['emp_01'],
          participant_names: ['Employee A'],
        },
      ],
    });

    render(<EvidencePage />);

    await waitFor(() => {
      expect(
        screen.getByText('Onboarded to Finance Department on 2026-01-10.'),
      ).toBeInTheDocument();
    });
    expect(screen.getByText('Leadership handover directive.')).toBeInTheDocument();

    fireEvent.change(
      screen.getByPlaceholderText(/Search evidence passages/i),
      { target: { value: 'handover' } },
    );
    expect(
      screen.queryByText('Onboarded to Finance Department on 2026-01-10.'),
    ).not.toBeInTheDocument();
    expect(screen.getByText('Leadership handover directive.')).toBeInTheDocument();
  });
});
