import { apiClient } from './client';

export const downloadBlob = (data: BlobPart, filename: string, mimeType: string) => {
  const blob = new Blob([data], { type: mimeType });
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.setAttribute('download', filename);
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.URL.revokeObjectURL(url);
};

export const exportsApi = {
  exportTimetablePdf: async (versionId: string, customFilename?: string): Promise<void> => {
    const res = await apiClient.get(`/exports/timetables/${versionId}/pdf`, {
      responseType: 'blob',
    });
    const filename = customFilename || `timetable_${versionId.slice(0, 8)}.pdf`;
    downloadBlob(res.data, filename, 'application/pdf');
  },

  exportTimetableExcel: async (versionId: string, customFilename?: string): Promise<void> => {
    const res = await apiClient.get(`/exports/timetables/${versionId}/excel`, {
      responseType: 'blob',
    });
    const filename = customFilename || `timetable_${versionId.slice(0, 8)}.xlsx`;
    downloadBlob(res.data, filename, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
  },

  exportDiagnosticsPdf: async (versionId: string): Promise<void> => {
    if (!versionId) {
      throw new Error('A timetable version ID is required to export diagnostics.');
    }
    const res = await apiClient.get('/exports/diagnostics/pdf', {
      params: { version_id: versionId },
      responseType: 'blob',
    });
    downloadBlob(res.data, `timetable_diagnostics_${versionId.slice(0, 8)}.pdf`, 'application/pdf');
  },

  exportDiagnosticsExcel: async (versionId: string): Promise<void> => {
    if (!versionId) {
      throw new Error('A timetable version ID is required to export diagnostics.');
    }
    const res = await apiClient.get('/exports/diagnostics/excel', {
      params: { version_id: versionId },
      responseType: 'blob',
    });
    downloadBlob(res.data, `timetable_diagnostics_${versionId.slice(0, 8)}.xlsx`, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
  },

  exportMyTimetablePdf: async (versionId?: string): Promise<void> => {
    const params = versionId ? { version_id: versionId } : {};
    const res = await apiClient.get('/exports/my-timetable/pdf', {
      params,
      responseType: 'blob',
    });
    downloadBlob(res.data, 'my_timetable.pdf', 'application/pdf');
  },

  exportMyTimetableExcel: async (versionId?: string): Promise<void> => {
    const params = versionId ? { version_id: versionId } : {};
    const res = await apiClient.get('/exports/my-timetable/excel', {
      params,
      responseType: 'blob',
    });
    downloadBlob(res.data, 'my_timetable.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
  },
};

