import { apiClient } from './client';
import {
  StudentProfileResponse,
  StudentAvailability,
  StudentPreference,
  StudentExperience,
  SchedulingAssignmentResult,
  TimeSlot,
  Subject,
} from '../types';

export const studentApi = {
  getOwnProfile: async (): Promise<StudentProfileResponse> => {
    const response = await apiClient.get<StudentProfileResponse>('/students/me');
    return response.data;
  },

  getOwnTimetable: async (): Promise<SchedulingAssignmentResult[]> => {
    const response = await apiClient.get<SchedulingAssignmentResult[]>('/students/me/timetable');
    return response.data;
  },

  getOwnAssignments: async (): Promise<SchedulingAssignmentResult[]> => {
    const response = await apiClient.get<SchedulingAssignmentResult[]>('/students/me/assignments');
    return response.data;
  },

  getTimeSlots: async (): Promise<TimeSlot[]> => {
    const response = await apiClient.get<TimeSlot[]>('/students/me/time-slots');
    return response.data;
  },

  getSubjects: async (): Promise<Subject[]> => {
    const response = await apiClient.get<Subject[]>('/students/me/subjects');
    return response.data;
  },

  getOwnAvailability: async (): Promise<StudentAvailability[]> => {
    const response = await apiClient.get<StudentAvailability[]>('/students/me/availability');
    return response.data;
  },

  declareOwnAvailability: async (payload: {
    time_slot_id: string;
    is_available?: boolean;
    reason?: string;
  }): Promise<StudentAvailability> => {
    const response = await apiClient.post<StudentAvailability>('/students/me/availability', {
      time_slot_id: payload.time_slot_id,
      is_available: payload.is_available ?? false,
      reason: payload.reason,
    });
    return response.data;
  },

  deleteOwnAvailability: async (timeSlotId: string): Promise<{ message: string }> => {
    const response = await apiClient.delete<{ message: string }>(`/students/me/availability/${timeSlotId}`);
    return response.data;
  },

  getOwnPreferences: async (): Promise<StudentPreference[]> => {
    const response = await apiClient.get<StudentPreference[]>('/students/me/preferences');
    return response.data;
  },

  setOwnPreference: async (payload: {
    subject_id: string;
    preference_rank: number;
  }): Promise<StudentPreference> => {
    const response = await apiClient.post<StudentPreference>('/students/me/preferences', payload);
    return response.data;
  },

  deleteOwnPreference: async (subjectId: string): Promise<{ message: string }> => {
    const response = await apiClient.delete<{ message: string }>(`/students/me/preferences/${subjectId}`);
    return response.data;
  },

  getOwnExperience: async (): Promise<StudentExperience[]> => {
    const response = await apiClient.get<StudentExperience[]>('/students/me/experience');
    return response.data;
  },

  declareOwnExperience: async (payload: {
    subject_id: string;
    years_handled: number;
  }): Promise<StudentExperience> => {
    const response = await apiClient.post<StudentExperience>('/students/me/experience', payload);
    return response.data;
  },

  deleteOwnExperience: async (subjectId: string): Promise<{ message: string }> => {
    const response = await apiClient.delete<{ message: string }>(`/students/me/experience/${subjectId}`);
    return response.data;
  },
};

