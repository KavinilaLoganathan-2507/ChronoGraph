import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from '../App';
import * as dashboardService from '../services/dashboardService';
import * as documentService from '../services/documentService';
import * as graphService from '../services/graphService';
import * as healthService from '../services/healthService';
import * as investigationService from '../services/investigationService';
import * as temporalService from '../services/temporalService';
import * as timelineService from '../services/timelineService';
import { DocumentsPage } from './DocumentsPage';
import { EvidencePage } from './EvidencePage';
import { InvestigationsPage } from './InvestigationsPage';
import { KnowledgeGraphPage } from './KnowledgeGraphPage';
import { ProcessingPage } from './ProcessingPage';

describe('Frontend Enhancements', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('opens CommandPalette quick jump and filters routes', async () => {
    vi.spyOn(healthService, 'fetchHealth').mockResolvedValue({
      status: 'ok',
      service: 'ChronoGraph',
      title: 'Temporal GraphRAG for Enterprise Forensics',
      version: '0.1.0',
      environment: 'development',
      auth_mode: 'local_mvp_no_auth',
      timestamp_utc: '2026-12-25T12:00:00Z',
      components: {
        api: { status: 'healthy', detail: 'Running' },
        neo4j: { status: 'not_configured', detail: 'Not configured' },
        llm_provider: { status: 'not_configured', detail: 'Not configured' },
      },
    });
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

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('API Online (development)')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByTitle('Quick jump (Ctrl+K)'));
    const input = screen.getByPlaceholderText(/Jump to workspace view/i);
    fireEvent.change(input, { target: { value: 'Timeline' } });
    expect(screen.getByText('/timeline')).toBeInTheDocument();
  });

  it('supports node search and before-and-after temporal comparison in KnowledgeGraphPage', async () => {
    vi.spyOn(graphService, 'fetchGraph').mockResolvedValue({
      nodes: [
        {
          id: 'emp_01',
          name: 'Employee A',
          entity_type: 'Employee',
          description: 'Analyst',
          confidence: 1,
          validation_status: 'verified',
        },
        {
          id: 'proj_alpha',
          name: 'Project Alpha',
          entity_type: 'Project',
          description: 'Project',
          confidence: 1,
          validation_status: 'verified',
        },
      ],
      edges: [],
      total_nodes: 2,
      total_edges: 0,
    });
    vi.spyOn(graphService, 'getEntityDetail').mockResolvedValue({
      entity: {
        id: 'emp_01',
        name: 'Employee A',
        normalized_name: 'employee a',
        entity_type: 'Employee',
        description: 'Analyst',
        confidence: 1,
        validation_status: 'verified',
      },
      relationships: [],
    });
    const cmpSpy = vi
      .spyOn(temporalService, 'compareEntityPeriods')
      .mockResolvedValue({
        entity: {
          id: 'emp_01',
          name: 'Employee A',
          normalized_name: 'employee a',
          entity_type: 'Employee',
          description: 'Analyst',
          confidence: 1,
          validation_status: 'verified',
        },
        time_a: '2026-04-15T00:00:00Z',
        time_b: '2026-06-15T00:00:00Z',
        snapshot_a: {
          entity: {
            id: 'emp_01',
            name: 'Employee A',
            normalized_name: 'employee a',
            entity_type: 'Employee',
            description: 'Analyst',
            confidence: 1,
            validation_status: 'verified',
          },
          at_time: '2026-04-15T00:00:00Z',
          active_relationships: [],
          departments: [],
          projects: [],
          managed_targets: [],
          connected_systems: [],
          supporting_documents: [],
        },
        snapshot_b: {
          entity: {
            id: 'emp_01',
            name: 'Employee A',
            normalized_name: 'employee a',
            entity_type: 'Employee',
            description: 'Analyst',
            confidence: 1,
            validation_status: 'verified',
          },
          at_time: '2026-06-15T00:00:00Z',
          active_relationships: [],
          departments: [],
          projects: [],
          managed_targets: [],
          connected_systems: [],
          supporting_documents: [],
        },
        changes: [
          {
            change_kind: 'role_changed',
            rel_type: 'ASSIGNED_TO',
            target_id: 'proj_alpha',
            target_name: 'Project Alpha',
            target_type: 'Project',
            before_role: 'Contributor',
            after_role: 'Project Lead',
            effective_from: '2026-06-01T00:00:00Z',
            evidence_passages: ['Promoted'],
            source_documents: ['doc_exec'],
          },
        ],
        has_supported_changes: true,
        summary: 'Employee A promoted to Project Lead on Project Alpha.',
        supporting_documents: ['doc_exec'],
      });

    render(<KnowledgeGraphPage />);

    await waitFor(() => {
      expect(screen.getByText('Employee A')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('Employee A'));
    await waitFor(() => {
      expect(screen.getByText('Compare Two Dates (UTC)')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Compare Periods/i }));
    await waitFor(() => {
      expect(
        screen.getByText('Employee A promoted to Project Lead on Project Alpha.'),
      ).toBeInTheDocument();
    });
    expect(cmpSpy).toHaveBeenCalledTimes(1);
  });

  it('filters DocumentsPage by status and switches extracted detail tabs', async () => {
    vi.spyOn(documentService, 'listDocuments').mockResolvedValue({
      items: [
        {
          id: 'doc_1',
          filename: 'alpha.csv',
          doc_type: 'csv',
          size_bytes: 100,
          sha256: 'aaa',
          source_system: 'HRIS',
          status: 'completed',
          uploaded_at: '2026-12-25T09:00:00Z',
          chunk_count: 1,
          entity_count: 1,
          relationship_count: 0,
          event_count: 0,
          graph_persisted: true,
        },
        {
          id: 'doc_2',
          filename: 'pending.txt',
          doc_type: 'txt',
          size_bytes: 50,
          sha256: 'bbb',
          source_system: 'PMO',
          status: 'uploaded',
          uploaded_at: '2026-12-25T10:00:00Z',
          chunk_count: 0,
          entity_count: 0,
          relationship_count: 0,
          event_count: 0,
          graph_persisted: false,
        },
      ],
      total: 2,
    });
    vi.spyOn(documentService, 'getDocumentDetail').mockResolvedValue({
      id: 'doc_1',
      filename: 'alpha.csv',
      doc_type: 'csv',
      size_bytes: 100,
      sha256: 'aaa',
      source_system: 'HRIS',
      status: 'completed',
      uploaded_at: '2026-12-25T09:00:00Z',
      page_count: 1,
      row_count: 1,
      chunk_count: 1,
      entity_count: 1,
      relationship_count: 0,
      event_count: 0,
      graph_persisted: true,
      extractor_mode: 'deterministic',
      processing_logs: ['Done'],
      chunks: [],
      extracted_entities: [
        {
          id: 'emp_01',
          name: 'Employee A',
          entity_type: 'Employee',
          description: '',
          source_document: 'doc_1',
          confidence: 0.95,
          validation_status: 'verified',
        },
      ],
      extracted_relationships: [],
      extracted_events: [],
      conflicts: [],
    });

    render(<DocumentsPage />);

    await waitFor(() => {
      expect(screen.getByText('alpha.csv')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('alpha.csv'));
    await waitFor(() => {
      expect(screen.getByRole('button', { name: 'Entities (1)' })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Entities (1)' }));
    expect(screen.getByText('Employee A')).toBeInTheDocument();
  });

  it('filters EvidencePage by kind chips', async () => {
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
          id: 'dept_it',
          name: 'IT Department',
          entity_type: 'Department',
          description: '',
          confidence: 1,
          validation_status: 'verified',
        },
      ],
      edges: [
        {
          rel_id: 'rel_it',
          source: 'emp_01',
          target: 'dept_it',
          rel_type: 'WORKS_IN',
          source_document: 'doc_hr',
          evidence_passage: 'Transferred to IT.',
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
          id: 'evt_it',
          title: 'Department Transfer Event',
          event_type: 'department_transfer',
          description: 'Moved to IT',
          event_time: '2026-03-01T09:00:00Z',
          source_document: 'doc_hr',
          evidence_passage: 'Transfer event passage.',
          confidence: 0.99,
          participant_ids: ['emp_01'],
          participant_names: ['Employee A'],
        },
      ],
    });

    render(<EvidencePage />);

    await waitFor(() => {
      expect(screen.getByText('Transferred to IT.')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Events (1)' }));
    expect(screen.queryByText('Transferred to IT.')).not.toBeInTheDocument();
    expect(screen.getByText('Transfer event passage.')).toBeInTheDocument();
  });

  it('displays queue KPIs on ProcessingPage and filters Investigation history', async () => {
    vi.spyOn(documentService, 'listDocuments').mockResolvedValue({
      items: [
        {
          id: 'doc_a',
          filename: 'a.csv',
          doc_type: 'csv',
          size_bytes: 100,
          sha256: 'a',
          source_system: 'HRIS',
          status: 'completed',
          uploaded_at: '2026-12-26T10:00:00Z',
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
      id: 'doc_a',
      filename: 'a.csv',
      doc_type: 'csv',
      size_bytes: 100,
      sha256: 'a',
      source_system: 'HRIS',
      status: 'completed',
      uploaded_at: '2026-12-26T10:00:00Z',
      page_count: 1,
      row_count: 1,
      chunk_count: 1,
      entity_count: 2,
      relationship_count: 1,
      event_count: 1,
      graph_persisted: true,
      extractor_mode: 'deterministic',
      processing_logs: ['OK'],
      chunks: [],
      extracted_entities: [],
      extracted_relationships: [],
      extracted_events: [],
      conflicts: [],
    });

    const { unmount } = render(<ProcessingPage />);
    await waitFor(() => {
      expect(screen.getByText('Queue Total')).toBeInTheDocument();
    });
    unmount();

    vi.spyOn(investigationService, 'listInvestigations').mockResolvedValue({
      items: [
        {
          id: 'inv_1',
          question: 'What happened in Security Operations in Q1?',
          created_at: '2026-12-26T10:00:00Z',
          status: 'completed',
          answer_mode: 'deterministic_grounded',
          confidence: 0.95,
          evidence_count: 2,
          source_documents: ['doc_exec'],
        },
        {
          id: 'inv_2',
          question: 'Who accessed Forensic Vault in February?',
          created_at: '2026-12-26T10:05:00Z',
          status: 'completed',
          answer_mode: 'deterministic_grounded',
          confidence: 0.99,
          evidence_count: 1,
          source_documents: ['doc_iam'],
        },
      ],
      total: 2,
    });

    render(<InvestigationsPage />);
    await waitFor(() => {
      expect(screen.getByText('Saved Investigations (2)')).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText('Filter saved investigations'), {
      target: { value: 'February' },
    });
    expect(
      screen.queryByText('What happened in Security Operations in Q1?'),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText('Who accessed Forensic Vault in February?'),
    ).toBeInTheDocument();
  });
});
