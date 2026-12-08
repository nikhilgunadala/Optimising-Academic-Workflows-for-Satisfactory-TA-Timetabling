import { apiClient } from './client';

export interface GoogleSheetsStatus {
  configured: boolean;
  spreadsheet_id?: string | null;
  worksheet_name?: string | null;
  auth_type?: string | null;
  message: string;
}

export interface GoogleSheetsPreviewResponse {
  total_rows: number;
  valid_count: number;
  rows_to_create: number;
  rows_to_update: number;
  duplicate_registration_numbers: string[];
  validation_errors: Array<{
    row_number: number;
    registration_number: string;
    errors: string[];
  }>;
  warnings: string[];
  sample_rows: Array<{
    row_number: number;
    registration_number: string;
    full_name: string;
    email: string;
    degree_program: string;
    department_code: string;
    enrollment_year: number | string;
    status: string;
  }>;
}

export interface GoogleSheetsSyncResponse {
  success: boolean;
  records_inserted: number;
  records_updated: number;
  total_processed: number;
  errors: any[];
  message: string;
}

export const integrationsApi = {
  getStatus: async (): Promise<GoogleSheetsStatus> => {
    const res = await apiClient.get<GoogleSheetsStatus>('/admin/integrations/google-sheets/status');
    return res.data;
  },

  previewSync: async (spreadsheet_id?: string, worksheet_name?: string): Promise<GoogleSheetsPreviewResponse> => {
    const res = await apiClient.post<GoogleSheetsPreviewResponse>('/admin/integrations/google-sheets/preview', {
      spreadsheet_id: spreadsheet_id || undefined,
      worksheet_name: worksheet_name || undefined,
    });
    return res.data;
  },

  executeSync: async (spreadsheet_id?: string, worksheet_name?: string): Promise<GoogleSheetsSyncResponse> => {
    const res = await apiClient.post<GoogleSheetsSyncResponse>('/admin/integrations/google-sheets/sync', {
      spreadsheet_id: spreadsheet_id || undefined,
      worksheet_name: worksheet_name || undefined,
    });
    return res.data;
  },
};

