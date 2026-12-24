import { apiClient } from './api';
import type {
  EntityDetailResponse,
  EntityListResponse,
  GraphResponse,
} from '../types/graph';

export interface GraphFilterParams {
  entity_type?: string;
  rel_type?: string;
  start_date?: string;
  end_date?: string;
  source_document?: string;
  limit?: number;
}

export async function fetchGraph(
  filters: GraphFilterParams = {},
): Promise<GraphResponse> {
  const cleanedParams = Object.fromEntries(
    Object.entries(filters).filter(
      ([, v]) => v !== undefined && v !== null && v !== '',
    ),
  );
  const response = await apiClient.get<GraphResponse>('/graph', {
    params: cleanedParams,
  });
  return response.data;
}

export async function listEntities(params?: {
  entity_type?: string;
  search?: string;
  limit?: number;
}): Promise<EntityListResponse> {
  const cleaned = params
    ? Object.fromEntries(
        Object.entries(params).filter(
          ([, v]) => v !== undefined && v !== null && v !== '',
        ),
      )
    : {};
  const response = await apiClient.get<EntityListResponse>('/entities', {
    params: cleaned,
  });
  return response.data;
}

export async function getEntityDetail(
  entityId: string,
  atTime?: string,
): Promise<EntityDetailResponse> {
  const response = await apiClient.get<EntityDetailResponse>(
    `/entities/${entityId}`,
    { params: atTime ? { at_time: atTime } : undefined },
  );
  return response.data;
}

export interface NeighborhoodResponse {
  center_entity_id: string;
  at_time?: string | null;
  nodes: GraphResponse['nodes'];
  edges: GraphResponse['edges'];
}

export async function fetchNeighborhood(
  entityId: string,
  atTime?: string,
): Promise<NeighborhoodResponse> {
  const response = await apiClient.get<NeighborhoodResponse>(
    `/graph/neighborhood/${entityId}`,
    { params: atTime ? { at_time: atTime } : undefined },
  );
  return response.data;
}
