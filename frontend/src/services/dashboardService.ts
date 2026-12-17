import { apiClient } from './api';
import type {
  DashboardActivityResponse,
  DashboardStatsResponse,
} from '../types/dashboard';

export async function fetchDashboardStats(): Promise<DashboardStatsResponse> {
  const response = await apiClient.get<DashboardStatsResponse>('/dashboard/stats');
  return response.data;
}

export async function fetchDashboardActivity(
  limit = 10,
): Promise<DashboardActivityResponse> {
  const response = await apiClient.get<DashboardActivityResponse>(
    '/dashboard/activity',
    { params: { limit } },
  );
  return response.data;
}
