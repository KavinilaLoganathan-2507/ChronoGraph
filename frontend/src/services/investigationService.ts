import { apiClient } from './api';
import type {
  InvestigationListResponse,
  InvestigationQueryRequest,
  InvestigationRecord,
} from '../types/investigation';

export async function runInvestigationQuery(
  payload: InvestigationQueryRequest,
): Promise<InvestigationRecord> {
  const response = await apiClient.post<InvestigationRecord>(
    '/investigations/query',
    payload,
  );
  return response.data;
}

export async function listInvestigations(): Promise<InvestigationListResponse> {
  const response = await apiClient.get<InvestigationListResponse>(
    '/investigations',
  );
  return response.data;
}

export async function getInvestigationDetail(
  investigationId: string,
): Promise<InvestigationRecord> {
  const response = await apiClient.get<InvestigationRecord>(
    `/investigations/${investigationId}`,
  );
  return response.data;
}
