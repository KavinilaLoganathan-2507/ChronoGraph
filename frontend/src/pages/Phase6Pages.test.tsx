import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as documentService from '../services/documentService';
import * as graphService from '../services/graphService';
import * as investigationService from '../services/investigationService';
import * as timelineService from '../services/timelineService';
import { DocumentsPage } from './DocumentsPage';
import { InvestigationsPage } from './InvestigationsPage';
import { KnowledgeGraphPage } from './KnowledgeGraphPage';
import { TimelinePage } from './TimelinePage';

describe('Phase 6 Interactive Frontend Modules', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('supports document upload, listing, processing, and error display', async () => {
    vi.spyOn(documentService, 'listDocuments').mockResolvedValue({
      items: [
        {
          id: 'doc_123',
          filename: 'hr_transfers.csv',
          doc_type: 'csv',
          size_bytes: 512,
          sha256: 'abcdef',
          source_system: 'HRIS',
          status: 'uploaded',
          uploaded_at: '2026-08-15T10:00:00Z',
          chunk_count: 0,
          entity_count: 0,
          relationship_count: 0,
          event_count: 0,
          graph_persisted: false,
        },
      ],
      total: 1,
    });

    vi.spyOn(documentService, 'uploadDocument').mockResolvedValue({
      document: {
        id: 'doc_456',
        filename: 'memo.txt',
        doc_type: 'txt',
        size_bytes: 128,
        sha256: '123456',
        source_system: 'manual_upload',
        status: 'uploaded',
        uploaded_at: '2026-08-15T10:05:00Z',
        chunk_count: 0,
        entity_count: 0,
        relationship_count: 0,
        event_count: 0,
        graph_persisted: false,
      },
      message: "Document 'memo.txt' uploaded and validated.",
    });

    vi.spyOn(documentService, 'getDocumentDetail').mockResolvedValue({
      id: 'doc_456',
      filename: 'memo.txt',
      doc_type: 'txt',
      size_bytes: 128,
      sha256: '123456',
      source_system: 'manual_upload',
      status: 'completed',
      uploaded_at: '2026-08-15T10:05:00Z',
      page_count: 1,
      row_count: 2,
      chunk_count: 1,
      entity_count: 2,
      relationship_count: 1,
      event_count: 1,
      graph_persisted: true,
      extractor_mode: 'deterministic',
      processing_logs: ['Parsed TXT'],
      chunks: [
        {
          chunk_id: 'c0',
          index: 0,
          char_start: 0,
          char_end: 50,
          preview: 'Employee A transferred to IT Department.',
        },
      ],
      extracted_entities: [],
      extracted_relationships: [],
      extracted_events: [],
      conflicts: [],
    });

    vi.spyOn(documentService, 'processDocument').mockResolvedValue({
      document: {
        id: 'doc_123',
        filename: 'hr_transfers.csv',
        doc_type: 'csv',
        size_bytes: 512,
        sha256: 'abcdef',
        source_system: 'HRIS',
        status: 'completed',
        uploaded_at: '2026-08-15T10:00:00Z',
        page_count: 1,
        row_count: 3,
        chunk_count: 1,
        entity_count: 3,
        relationship_count: 2,
        event_count: 2,
        graph_persisted: true,
        extractor_mode: 'deterministic',
        processing_logs: ['Completed Neo4j graph write'],
        chunks: [],
        extracted_entities: [],
        extracted_relationships: [],
        extracted_events: [],
        conflicts: [],
      },
      message: "Document 'hr_transfers.csv' processed successfully.",
    });

    render(<DocumentsPage />);

    await waitFor(() => {
      expect(screen.getByText('hr_transfers.csv')).toBeInTheDocument();
    });

    // Reject invalid extension on client dropzone
    const input = screen.getByLabelText('Upload enterprise document');
    const badFile = new File(['bad'], 'script.exe', {
      type: 'application/octet-stream',
    });
    fireEvent.change(input, { target: { files: [badFile] } });
    expect(
      screen.getByText(/Unsupported file type '.exe'/i),
    ).toBeInTheDocument();

    // Upload valid TXT
    const goodFile = new File(['Employee A moved to IT'], 'memo.txt', {
      type: 'text/plain',
    });
    fireEvent.change(input, { target: { files: [goodFile] } });
    await waitFor(() => {
      expect(
        screen.getByText("Document 'memo.txt' uploaded and validated."),
      ).toBeInTheDocument();
    });

    // Trigger Process button
    fireEvent.click(screen.getByRole('button', { name: /^Process$/i }));
    await waitFor(() => {
      expect(
        screen.getByText("Document 'hr_transfers.csv' processed successfully."),
      ).toBeInTheDocument();
    });
  });

  it('renders Knowledge Graph Explorer with React Flow and surfaces API errors', async () => {
    const graphSpy = vi
      .spyOn(graphService, 'fetchGraph')
      .mockRejectedValueOnce(new Error('Neo4j unreachable'))
      .mockResolvedValueOnce({
        nodes: [
          {
            id: 'emp_01',
            name: 'Employee A',
            entity_type: 'Employee',
            description: 'Analyst',
            source_document: 'doc_hr',
            confidence: 1,
            validation_status: 'verified',
          },
          {
            id: 'proj_alpha',
            name: 'Project Alpha',
            entity_type: 'Project',
            description: 'Ledger project',
            source_document: 'doc_pmo',
            confidence: 1,
            validation_status: 'verified',
          },
        ],
        edges: [
          {
            rel_id: 'rel_1',
            source: 'emp_01',
            target: 'proj_alpha',
            rel_type: 'MANAGES',
            role: 'Project Lead',
            valid_from: '2026-06-01T00:00:00Z',
            valid_to: null,
            source_document: 'doc_pmo',
            evidence_passage: 'Promoted to Project Lead',
            confidence: 0.99,
          },
        ],
        total_nodes: 2,
        total_edges: 1,
      });

    render(<KnowledgeGraphPage />);

    await waitFor(() => {
      expect(screen.getByText('Unable to load Neo4j graph')).toBeInTheDocument();
    });

    // Retry loads graph nodes
    fireEvent.click(screen.getByRole('button', { name: /Retry/i }));
    await waitFor(() => {
      expect(
        screen.getByText('Showing 2 node(s) and 1 temporal edge(s)'),
      ).toBeInTheDocument();
    });
    expect(graphSpy).toHaveBeenCalledTimes(2);
    expect(screen.getByText('Employee A')).toBeInTheDocument();
    expect(screen.getByText('Project Alpha')).toBeInTheDocument();
  });

  it('submits investigation questions and displays grounded evidence and follow-ups', async () => {
    vi.spyOn(investigationService, 'listInvestigations').mockResolvedValue({
      items: [],
      total: 0,
    });

    const querySpy = vi
      .spyOn(investigationService, 'runInvestigationQuery')
      .mockResolvedValue({
        id: 'inv_abc123',
        question: "Compare Employee A's responsibilities in April and June.",
        created_at: '2026-12-20T12:00:00Z',
        status: 'completed',
        answer_mode: 'deterministic_grounded',
        llm_provider: 'deterministic',
        llm_model: 'deterministic-graphrag-v1',
        answer:
          'Employee A transitioned from Contributor to Project Lead on Project Alpha on 2026-06-01.',
        confidence: 0.98,
        limitations: [],
        understanding: {
          question: "Compare Employee A's responsibilities in April and June.",
          intent_type: 'comparison',
          identified_entities: [
            {
              id: 'emp_01',
              name: 'Employee A',
              normalized_name: 'employee a',
              entity_type: 'Employee',
              description: '',
              confidence: 1,
              validation_status: 'verified',
            },
          ],
          temporal_intent: {
            mode: 'comparison',
            extracted_expressions: ['April', 'June'],
          },
          needs_clarification: false,
        },
        relevant_relationships: [],
        relevant_events: [],
        changes_detected: [
          {
            change_kind: 'role_changed',
            rel_type: 'ASSIGNED_TO',
            target_id: 'proj_alpha',
            target_name: 'Project Alpha',
            target_type: 'Project',
            before_role: 'Contributor',
            after_role: 'Project Lead',
            effective_from: '2026-06-01T00:00:00Z',
            evidence_passages: ['Promoted to Project Lead'],
            source_documents: ['doc_exec'],
          },
        ],
        evidence: [
          {
            evidence_id: 'rel_lead',
            kind: 'relationship',
            title: 'Employee A [MANAGES] Project Alpha',
            source_document: 'doc_exec',
            evidence_passage: 'Promoted to Project Lead on June 1, 2026.',
            valid_from: '2026-06-01T00:00:00Z',
            confidence: 0.99,
          },
        ],
        source_documents: ['doc_exec'],
        follow_up_questions: ['Show the full timeline for Employee A.'],
        retrieval_summary: 'intent=comparison; retrieved 1 evidence item.',
      });

    render(<InvestigationsPage />);

    // Click example question chip and submit
    fireEvent.click(
      screen.getByRole('button', {
        name: "Compare Employee A's responsibilities in April and June.",
      }),
    );
    fireEvent.click(screen.getByRole('button', { name: /Run Investigation/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/Employee A transitioned from Contributor to Project Lead/i),
      ).toBeInTheDocument();
    });
    expect(querySpy).toHaveBeenCalledTimes(1);
    expect(
      screen.getByText('Promoted to Project Lead on June 1, 2026.'),
    ).toBeInTheDocument();
    expect(
      screen.getByRole('button', {
        name: 'Show the full timeline for Employee A.',
      }),
    ).toBeInTheDocument();
  });

  it('renders Timeline Explorer events and updates selected event inspector', async () => {
    vi.spyOn(graphService, 'listEntities').mockResolvedValue({
      items: [],
      total: 0,
      limit: 200,
      offset: 0,
    });
    vi.spyOn(timelineService, 'fetchTimeline').mockResolvedValue({
      total: 2,
      events: [
        {
          id: 'evt_1',
          title: 'Employee A Transferred to IT',
          event_type: 'department_transfer',
          description: 'Moved from Finance to IT',
          event_time: '2026-03-01T09:00:00Z',
          source_document: 'doc_hr',
          evidence_passage: 'Transfer effective 2026-03-01.',
          confidence: 0.99,
          participant_ids: ['emp_01'],
          participant_names: ['Employee A'],
        },
        {
          id: 'evt_2',
          title: 'Employee A Became Project Lead',
          event_type: 'role_change',
          description: 'Promoted to lead Project Alpha',
          event_time: '2026-06-01T10:00:00Z',
          source_document: 'doc_exec',
          evidence_passage: 'Leadership handover June 1.',
          confidence: 0.99,
          participant_ids: ['emp_01'],
          participant_names: ['Employee A'],
        },
      ],
    });

    render(<TimelinePage />);

    await waitFor(() => {
      expect(screen.getByText('2 chronological event(s)')).toBeInTheDocument();
    });

    fireEvent.click(
      screen.getByRole('button', { name: /Employee A Became Project Lead/i }),
    );
    expect(screen.getByText('Leadership handover June 1.')).toBeInTheDocument();
  });
});
