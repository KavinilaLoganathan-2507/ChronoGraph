import { apiClient } from './api';
import type {
  EntityStateSnapshot,
  PeriodComparisonResponse,
} from '../types/temporal';

export async function getEntityStateAtTime(
  entityId: string,
  atTime: string,
): Promise<EntityStateSnapshot> {
  const response = await apiClient.get<EntityStateSnapshot>(
    `/temporal/entity/${entityId}/state`,
    { params: { at_time: atTime } },
  );
  return response.data;
}

export async function compareEntityPeriods(
  entityId: string,
  timeA: string,
  timeB: string,
): Promise<PeriodComparisonResponse> {
  const response = await apiClient.get<PeriodComparisonResponse>(
    `/temporal/entity/${entityId}/compare`,
    { params: { time_a: timeA, time_b: timeB } },
  );
  return response.data;
}
