import { apiClient } from './client';
import {
  Department,
  Subject,
  Laboratory,
  BTechSection,
  TimeSlot,
  Faculty,
  StudentListItem,
  BTechLabSession,
  AuditLog,
  SystemSetting,
  DegreeProgram,
} from '../types';

export const adminApi = {
  // Students
  listStudents: async (params?: { degree_program?: DegreeProgram; is_eligible?: boolean }): Promise<StudentListItem[]> => {
    const response = await apiClient.get<StudentListItem[]>('/admin/students', { params });
    return response.data;
  },

  getStudentById: async (id: string): Promise<StudentListItem> => {
    const response = await apiClient.get<StudentListItem>(`/admin/students/${id}`);
    return response.data;
  },

  createStudent: async (payload: {
    email: string;
    registration_number: string;
    full_name: string;
    department_id: string;
    degree_program: DegreeProgram;
    enrollment_year: number;
    guide_faculty_id?: string | null;
    research_area?: string | null;
    initial_password?: string;
    is_eligible?: boolean;
  }): Promise<StudentListItem> => {
    const response = await apiClient.post<StudentListItem>('/admin/students', payload);
    return response.data;
  },

  updateStudent: async (id: string, payload: {
    full_name?: string;
    department_id?: string;
    degree_program?: DegreeProgram;
    enrollment_year?: number;
    guide_faculty_id?: string | null;
    research_area?: string | null;
    is_eligible?: boolean;
    is_active?: boolean;
  }): Promise<StudentListItem> => {
    const response = await apiClient.patch<StudentListItem>(`/admin/students/${id}`, payload);
    return response.data;
  },

  deactivateStudent: async (id: string, hardDelete: boolean = false): Promise<{ message: string }> => {
    const response = await apiClient.delete<{ message: string }>(`/admin/students/${id}`, {
      params: { hard_delete: hardDelete },
    });
    return response.data;
  },

  // Faculty
  listFaculty: async (): Promise<Faculty[]> => {
    const response = await apiClient.get<Faculty[]>('/admin/faculty');
    return response.data;
  },

  getFacultyById: async (id: string): Promise<Faculty> => {
    const response = await apiClient.get<Faculty>(`/admin/faculty/${id}`);
    return response.data;
  },

  createFaculty: async (payload: {
    employee_id: string;
    full_name: string;
    email: string;
    department_id: string;
    designation?: string | null;
    research_areas: string[];
  }): Promise<Faculty> => {
    const response = await apiClient.post<Faculty>('/admin/faculty', payload);
    return response.data;
  },

  updateFaculty: async (id: string, payload: {
    full_name?: string;
    email?: string;
    department_id?: string;
    designation?: string | null;
    is_active?: boolean;
    research_areas?: string[];
  }): Promise<Faculty> => {
    const response = await apiClient.patch<Faculty>(`/admin/faculty/${id}`, payload);
    return response.data;
  },

  deactivateFaculty: async (id: string, hardDelete: boolean = false): Promise<{ message: string }> => {
    const response = await apiClient.delete<{ message: string }>(`/admin/faculty/${id}`, {
      params: { hard_delete: hardDelete },
    });
    return response.data;
  },

  // Departments
  listDepartments: async (): Promise<Department[]> => {
    const response = await apiClient.get<Department[]>('/admin/departments');
    return response.data;
  },

  getDepartmentById: async (id: string): Promise<Department> => {
    const response = await apiClient.get<Department>(`/admin/departments/${id}`);
    return response.data;
  },

  createDepartment: async (payload: { code: string; name: string }): Promise<Department> => {
    const response = await apiClient.post<Department>('/admin/departments', payload);
    return response.data;
  },

  updateDepartment: async (id: string, payload: { code?: string; name?: string }): Promise<Department> => {
    const response = await apiClient.patch<Department>(`/admin/departments/${id}`, payload);
    return response.data;
  },

  deleteDepartment: async (id: string): Promise<{ message: string }> => {
    const response = await apiClient.delete<{ message: string }>(`/admin/departments/${id}`);
    return response.data;
  },

  // Subjects
  listSubjects: async (): Promise<Subject[]> => {
    const response = await apiClient.get<Subject[]>('/admin/subjects');
    return response.data;
  },

  getSubjectById: async (id: string): Promise<Subject> => {
    const response = await apiClient.get<Subject>(`/admin/subjects/${id}`);
    return response.data;
  },

  createSubject: async (payload: {
    code: string;
    name: string;
    department_id: string;
    btech_year: number;
    is_c_programming: boolean;
  }): Promise<Subject> => {
    const response = await apiClient.post<Subject>('/admin/subjects', payload);
    return response.data;
  },

  updateSubject: async (id: string, payload: {
    name?: string;
    department_id?: string;
    btech_year?: number;
    is_c_programming?: boolean;
  }): Promise<Subject> => {
    const response = await apiClient.patch<Subject>(`/admin/subjects/${id}`, payload);
    return response.data;
  },

  deleteSubject: async (id: string): Promise<{ message: string }> => {
    const response = await apiClient.delete<{ message: string }>(`/admin/subjects/${id}`);
    return response.data;
  },

  // Laboratories
  listLaboratories: async (): Promise<Laboratory[]> => {
    const response = await apiClient.get<Laboratory[]>('/admin/laboratories');
    return response.data;
  },

  getLaboratoryById: async (id: string): Promise<Laboratory> => {
    const response = await apiClient.get<Laboratory>(`/admin/laboratories/${id}`);
    return response.data;
  },

  createLaboratory: async (payload: {
    room_number: string;
    building: string;
    workstation_capacity: number;
  }): Promise<Laboratory> => {
    const response = await apiClient.post<Laboratory>('/admin/laboratories', payload);
    return response.data;
  },

  updateLaboratory: async (id: string, payload: {
    room_number?: string;
    building?: string;
    workstation_capacity?: number;
    is_operational?: boolean;
  }): Promise<Laboratory> => {
    const response = await apiClient.patch<Laboratory>(`/admin/laboratories/${id}`, payload);
    return response.data;
  },

  deleteLaboratory: async (id: string): Promise<{ message: string }> => {
    const response = await apiClient.delete<{ message: string }>(`/admin/laboratories/${id}`);
    return response.data;
  },

  // Sections
  listSections: async (): Promise<BTechSection[]> => {
    const response = await apiClient.get<BTechSection[]>('/admin/sections');
    return response.data;
  },

  getSectionById: async (id: string): Promise<BTechSection> => {
    const response = await apiClient.get<BTechSection>(`/admin/sections/${id}`);
    return response.data;
  },

  createSection: async (payload: {
    academic_year: number;
    department_id: string;
    btech_year: number;
    section_name: string;
  }): Promise<BTechSection> => {
    const response = await apiClient.post<BTechSection>('/admin/sections', payload);
    return response.data;
  },

  updateSection: async (id: string, payload: {
    academic_year?: number;
    department_id?: string;
    btech_year?: number;
    section_name?: string;
  }): Promise<BTechSection> => {
    const response = await apiClient.patch<BTechSection>(`/admin/sections/${id}`, payload);
    return response.data;
  },

  deleteSection: async (id: string): Promise<{ message: string }> => {
    const response = await apiClient.delete<{ message: string }>(`/admin/sections/${id}`);
    return response.data;
  },

  // Time Slots (Read-only)
  listTimeSlots: async (): Promise<TimeSlot[]> => {
    const response = await apiClient.get<TimeSlot[]>('/admin/time-slots');
    return response.data;
  },

  getTimeSlotById: async (id: string): Promise<TimeSlot> => {
    const response = await apiClient.get<TimeSlot>(`/admin/time-slots/${id}`);
    return response.data;
  },

  // Research Areas (Read-only reference data)
  listResearchAreas: async (): Promise<string[]> => {
    const response = await apiClient.get<string[]>('/admin/research-areas');
    return response.data;
  },

  // BTech Sessions (Fixed Upstream, Read-only)
  listBTechSessions: async (): Promise<BTechLabSession[]> => {
    const response = await apiClient.get<BTechLabSession[]>('/admin/btech-sessions');
    return response.data;
  },

  // Audit Logs
  getAuditLogs: async (params?: { entity_name?: string; action?: string; limit?: number; offset?: number }): Promise<AuditLog[]> => {
    const response = await apiClient.get<AuditLog[]>('/admin/audit-logs', { params });
    return response.data;
  },

  // System Settings
  getSystemSettings: async (): Promise<SystemSetting[]> => {
    const response = await apiClient.get<SystemSetting[]>('/admin/settings');
    return response.data;
  },

  updateSystemSetting: async (key: string, payload: { value: any; description?: string }): Promise<SystemSetting> => {
    const response = await apiClient.put<SystemSetting>(`/admin/settings/${key}`, payload);
    return response.data;
  },

  // Dataset Import & Template Export
  uploadDatasetExcel: async (file: File): Promise<{
    success: boolean;
    message: string;
    data: {
      departments_created: number;
      laboratories_imported: number;
      faculty_imported: number;
      subjects_imported: number;
      sections_imported: number;
      students_imported: number;
      sessions_imported: number;
      warnings: string[];
      errors: string[];
    };
  }> => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await apiClient.post('/admin/dataset/import', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  downloadDatasetTemplate: async (): Promise<void> => {
    const response = await apiClient.get('/admin/dataset/template', {
      responseType: 'blob',
    });
    const blob = new Blob([response.data], {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    });
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', 'university_dataset_complete.xlsx');
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};

