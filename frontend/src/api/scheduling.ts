import { apiClient } from './client';
import {
  PreflightReport,
  SchedulingRunResponse,
  TimetableVersionSummary,
  CurricularYearPolicy,
} from '../types';

export const schedulingApi = {
  runPreflight: async (policy: CurricularYearPolicy = 'STRICT'): Promise<PreflightReport> => {
    const response = await apiClient.get<PreflightReport>('/admin/scheduling/preflight', {
      params: { policy },
    });
    return response.data;
  },

  generateSchedule: async (payload?: {
    version_tag?: string;
    max_time_per_pass_seconds?: number;
    random_seed?: number;
    num_search_workers?: number;
  }): Promise<SchedulingRunResponse> => {
    const response = await apiClient.post<SchedulingRunResponse>('/admin/scheduling/generate', payload || {});
    return response.data;
  },

  listTimetableVersions: async (): Promise<TimetableVersionSummary[]> => {
    const response = await apiClient.get<TimetableVersionSummary[]>('/admin/scheduling/versions');
    return response.data;
  },

  getTimetableVersion: async (versionId: string): Promise<SchedulingRunResponse> => {
    const response = await apiClient.get<SchedulingRunResponse>(`/admin/scheduling/versions/${versionId}`);
    return response.data;
  },
};

