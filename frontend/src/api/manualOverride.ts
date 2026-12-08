import { apiClient } from './client';
import {
  OverrideValidationResponse,
  ApplyOverrideResponse,
  SessionCandidateListResponse,
} from '../types';

export const manualOverrideApi = {
  validateOverride: async (
    versionId: string,
    sessionId: string,
    proposedStudentId: string | null
  ): Promise<OverrideValidationResponse> => {
    const res = await apiClient.post<OverrideValidationResponse>(
      `/admin/timetable-versions/${versionId}/assignments/validate`,
      {
        session_id: sessionId,
        proposed_student_id: proposedStudentId,
      }
    );
    return res.data;
  },

  applyOverride: async (
    versionId: string,
    sessionId: string,
    proposedStudentId: string | null,
    reason?: string,
    revisionTag?: string
  ): Promise<ApplyOverrideResponse> => {
    const res = await apiClient.post<ApplyOverrideResponse>(
      `/admin/timetable-versions/${versionId}/assignments/override`,
      {
        session_id: sessionId,
        proposed_student_id: proposedStudentId,
        reason: reason || undefined,
        revision_tag: revisionTag || undefined,
      }
    );
    return res.data;
  },

  removeAssignment: async (
    versionId: string,
    sessionId: string,
    reason?: string,
    revisionTag?: string
  ): Promise<ApplyOverrideResponse> => {
    const res = await apiClient.post<ApplyOverrideResponse>(
      `/admin/timetable-versions/${versionId}/assignments/remove`,
      {
        session_id: sessionId,
        reason: reason || undefined,
        revision_tag: revisionTag || undefined,
      }
    );
    return res.data;
  },

  getSessionCandidates: async (
    versionId: string,
    sessionId: string
  ): Promise<SessionCandidateListResponse> => {
    const res = await apiClient.get<SessionCandidateListResponse>(
      `/admin/timetable-versions/${versionId}/sessions/${sessionId}/candidates`
    );
    return res.data;
  },
};

