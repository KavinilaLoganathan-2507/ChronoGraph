import { apiClient } from './api';
import type { TimelineResponse } from '../types/graph';

export interface TimelineFilterParams {
  entity_id?: string;
  start_date?: string;
  end_date?: string;
  limit?: number;
}

export async function fetchTimeline(
  filters: TimelineFilterParams = {},
): Promise<TimelineResponse> {
  const cleaned = Object.fromEntries(
    Object.entries(filters).filter(
      ([, v]) => v !== undefined && v !== null && v !== '',
    ),
  );
  const response = await apiClient.get<TimelineResponse>('/timeline', {
    params: cleaned,
  });
  return response.data;
}
