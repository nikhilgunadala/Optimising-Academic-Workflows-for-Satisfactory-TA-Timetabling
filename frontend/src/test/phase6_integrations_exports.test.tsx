import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider } from '../auth/AuthContext';
import { ProtectedRoute } from '../auth/ProtectedRoute';
import { DataIntegrationPage } from '../pages/admin/DataIntegrationPage';
import { SchedulingPage } from '../pages/admin/SchedulingPage';
import { TimetableVersionsPage } from '../pages/admin/TimetableVersionsPage';
import { DiagnosticsPage } from '../pages/admin/DiagnosticsPage';
import { StudentTimetablePage } from '../pages/student/StudentTimetablePage';
import { integrationsApi } from '../api/integrations';
import { exportsApi } from '../api/exports';
import { schedulingApi } from '../api/scheduling';
import { studentApi } from '../api/student';

// Mock API layers
vi.mock('../api/integrations', () => ({
  integrationsApi: {
    getStatus: vi.fn(),
    previewSync: vi.fn(),
    executeSync: vi.fn(),
  },
}));

vi.mock('../api/exports', () => ({
  exportsApi: {
    exportTimetablePdf: vi.fn(),
    exportTimetableExcel: vi.fn(),
    exportDiagnosticsPdf: vi.fn(),
    exportDiagnosticsExcel: vi.fn(),
    exportMyTimetablePdf: vi.fn(),
    exportMyTimetableExcel: vi.fn(),
  },
}));

vi.mock('../api/scheduling', () => ({
  schedulingApi: {
    runPreflight: vi.fn(),
    generateSchedule: vi.fn(),
    listTimetableVersions: vi.fn(),
    getTimetableVersion: vi.fn(),
  },
}));

vi.mock('../api/student', () => ({
  studentApi: {
    getOwnTimetable: vi.fn(),
  },
}));

describe('Phase 6 Google Integration & Document Exports UI Tests', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  // ===========================================================================
  // 1. GOOGLE INTEGRATION UI & ACCESS CONTROL
  // ===========================================================================

  it('DataIntegrationPage: Admin accesses page and views connection status and parameters', async () => {
    (integrationsApi.getStatus as any).mockResolvedValueOnce({
      configured: true,
      spreadsheet_id: '1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms',
      worksheet_name: 'Form Responses 1',
      auth_type: 'service_account_file',
      message: 'Google Sheets API integration is configured and ready.',
    });

    render(
      <MemoryRouter>
        <DataIntegrationPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Google Sheets & Forms Synchronization/i)).toBeInTheDocument();
      expect(screen.getByText(/Configured & Ready/i)).toBeInTheDocument();
      expect(screen.getByDisplayValue('1BxiMVs0XRA5nFMdKvBdBZjgmUUqptlbs74OgvE2upms')).toBeInTheDocument();
      expect(screen.getByDisplayValue('Form Responses 1')).toBeInTheDocument();
    });
  });

  it('DataIntegrationPage: Non-admin student is blocked by ProtectedRoute from accessing integration page', async () => {
    // Set localStorage as authenticated STUDENT
    localStorage.setItem('auth_token', 'fake-student-jwt');
    localStorage.setItem('user_role', 'STUDENT');
    localStorage.setItem('user_id', 'stud-1');

    render(
      <AuthProvider>
        <MemoryRouter initialEntries={['/admin/integrations/google-sheets']}>
          <Routes>
            <Route path="/login/admin" element={<div>Admin Login Redirect</div>} />
            <Route path="/student" element={<div>Student Home Redirect</div>} />
            <Route element={<ProtectedRoute allowedRole="ADMIN" />}>
              <Route path="/admin/integrations/google-sheets" element={<DataIntegrationPage />} />
            </Route>
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    );

    // Should be redirected away from admin integration page
    await waitFor(() => {
      expect(screen.queryByText(/Google Sheets & Forms Synchronization/i)).not.toBeInTheDocument();
      expect(screen.getByText(/Redirect/i)).toBeInTheDocument();
    });
  });

  it('DataIntegrationPage: Dry-run preview displays duplicate roll numbers, validation errors, and sample rows', async () => {
    (integrationsApi.getStatus as any).mockResolvedValueOnce({
      configured: true,
      spreadsheet_id: 'sheet-123',
      worksheet_name: 'Responses',
      message: 'Ready',
    });

    (integrationsApi.previewSync as any).mockResolvedValueOnce({
      total_rows: 3,
      valid_count: 1,
      rows_to_create: 1,
      rows_to_update: 0,
      duplicate_registration_numbers: ['MT2026099'],
      validation_errors: [
        {
          row_number: 3,
          registration_number: 'BAD_ROW',
          errors: ['Invalid email format', 'Enrollment year out of range'],
        },
      ],
      warnings: ['Found 1 duplicate registration number'],
      sample_rows: [
        {
          row_number: 2,
          registration_number: 'MT2026001',
          full_name: 'Priya Verma',
          email: 'priya@univ.edu',
          degree_program: 'MTECH',
          department_code: 'CSE',
          enrollment_year: 2026,
          status: 'CREATE',
        },
      ],
    });

    render(
      <MemoryRouter>
        <DataIntegrationPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Dry-Run Preview/i)).toBeInTheDocument();
    });

    // Click Dry-Run Preview button
    fireEvent.click(screen.getByRole('button', { name: /Dry-Run Preview/i }));

    // Preview modal should appear
    await waitFor(() => {
      expect(screen.getByText(/Google Sheet Synchronization Dry-Run Preview/i)).toBeInTheDocument();
      expect(screen.getByText(/Duplicate Registration Numbers Detected/i)).toBeInTheDocument();
      expect(screen.getByText('MT2026099')).toBeInTheDocument();
      expect(screen.getByText(/Validation Errors \(1 rows\)/i)).toBeInTheDocument();
      expect(screen.getByText(/Invalid email format/i)).toBeInTheDocument();
      expect(screen.getByText('Priya Verma')).toBeInTheDocument();
    });
  });

  it('DataIntegrationPage: Sync action handles successful response and records audit log feedback', async () => {
    (integrationsApi.getStatus as any).mockResolvedValueOnce({
      configured: true,
      message: 'Ready',
    });

    (integrationsApi.executeSync as any).mockResolvedValueOnce({
      success: true,
      records_inserted: 5,
      records_updated: 2,
      total_processed: 7,
      errors: [],
      message: 'Successfully synchronized 7 candidate records (5 created, 2 updated).',
    });

    render(
      <MemoryRouter>
        <DataIntegrationPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Sync Google Sheet/i })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Sync Google Sheet/i }));

    await waitFor(() => {
      expect(screen.getByText(/Synchronization Completed Successfully/i)).toBeInTheDocument();
      expect(screen.getByText(/GOOGLE_SHEET_SYNC/i)).toBeInTheDocument();
      expect(screen.getByText('5')).toBeInTheDocument(); // records inserted
      expect(screen.getByText('2')).toBeInTheDocument(); // records updated
    });
  });

  it('DataIntegrationPage: Sync error is displayed safely without crashing', async () => {
    (integrationsApi.getStatus as any).mockResolvedValueOnce({
      configured: true,
      message: 'Ready',
    });

    (integrationsApi.executeSync as any).mockRejectedValueOnce({
      status: 400,
      message: 'Synchronization rejected: duplicate registration numbers found in sheet.',
    });

    render(
      <MemoryRouter>
        <DataIntegrationPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Sync Google Sheet/i })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Sync Google Sheet/i }));

    await waitFor(() => {
      expect(screen.getByText(/Synchronization Error/i)).toBeInTheDocument();
      expect(screen.getByText(/duplicate registration numbers found/i)).toBeInTheDocument();
    });
  });

  // ===========================================================================
  // 2. EXPORT CONTROLS UI TESTS
  // ===========================================================================

  it('SchedulingPage: Official Export Toolbar renders and triggers PDF & Excel downloads', async () => {
    (schedulingApi.runPreflight as any).mockResolvedValueOnce({
      total_sessions: 10,
      valid_sessions: 10,
      invalid_sessions: 0,
      sessions_with_available_candidates: 10,
      category_a_sessions: 0,
      category_b_sessions: 0,
      category_d_sessions: 0,
      category_e_sessions: 0,
      category_f_sessions: 0,
      candidate_pool_summary: {},
      degree_scope_distribution: {},
      session_candidate_summaries: [],
    });

    (schedulingApi.generateSchedule as any).mockResolvedValueOnce({
      version_id: 'ver-uuid-1234',
      version_tag: 'ALLOCATION_2026_FINAL',
      status: 'COMPLETED',
      solver_status: 'OPTIMAL',
      total_execution_time_ms: 500,
      total_sessions: 10,
      assigned_sessions: 10,
      unassigned_sessions: 0,
      model_statistics: {},
      assignments: [],
      conflicts: [],
      pass_results: [],
    });

    render(
      <MemoryRouter>
        <SchedulingPage />
      </MemoryRouter>
    );

    // 1. Run Preflight
    fireEvent.click(screen.getByRole('button', { name: /Run Preflight Analysis/i }));
    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Generate Timetable/i })).toBeInTheDocument();
    });

    // 2. Run Generate
    fireEvent.click(screen.getByRole('button', { name: /Generate Timetable/i }));

    // 3. Verify Export buttons rendered
    await waitFor(() => {
      expect(screen.getByText(/Official Reporting & Document Exports/i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Timetable \(PDF\)/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Timetable \(Excel\)/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Diagnostics \(PDF\)/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Diagnostics \(Excel\)/i })).toBeInTheDocument();
    });

    // 4. Click exports
    fireEvent.click(screen.getByRole('button', { name: /Timetable \(PDF\)/i }));
    expect(exportsApi.exportTimetablePdf).toHaveBeenCalledWith('ver-uuid-1234', 'ALLOCATION_2026_FINAL.pdf');

    fireEvent.click(screen.getByRole('button', { name: /Timetable \(Excel\)/i }));
    expect(exportsApi.exportTimetableExcel).toHaveBeenCalledWith('ver-uuid-1234', 'ALLOCATION_2026_FINAL.xlsx');

    fireEvent.click(screen.getByRole('button', { name: /Diagnostics \(PDF\)/i }));
    expect(exportsApi.exportDiagnosticsPdf).toHaveBeenCalledWith('ver-uuid-1234');

    fireEvent.click(screen.getByRole('button', { name: /Diagnostics \(Excel\)/i }));
    expect(exportsApi.exportDiagnosticsExcel).toHaveBeenCalledWith('ver-uuid-1234');
  });

  it('TimetableVersionsPage: renders PDF and Excel download buttons per version record', async () => {
    (schedulingApi.listTimetableVersions as any).mockResolvedValueOnce([
      {
        id: 'ver-abc-111',
        version_tag: 'v1.0-Published',
        status: 'OPTIMIZED',
        total_sessions: 20,
        assigned_sessions: 19,
        unassigned_sessions: 1,
        execution_time_ms: 350,
        created_at: '2026-03-01T10:00:00Z',
      },
    ]);

    render(
      <MemoryRouter>
        <TimetableVersionsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('v1.0-Published')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /PDF/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Excel/i })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /PDF/i }));
    expect(exportsApi.exportTimetablePdf).toHaveBeenCalledWith('ver-abc-111', 'v1.0-Published.pdf');

    fireEvent.click(screen.getByRole('button', { name: /Excel/i }));
    expect(exportsApi.exportTimetableExcel).toHaveBeenCalledWith('ver-abc-111', 'v1.0-Published.xlsx');
  });

  it('DiagnosticsPage: sends selected version ID when exporting diagnostics PDF and Excel', async () => {
    (schedulingApi.runPreflight as any).mockResolvedValueOnce({
      total_sessions: 5,
      valid_sessions: 5,
      invalid_sessions: 0,
      sessions_with_available_candidates: 5,
      category_a_sessions: 0,
      category_b_sessions: 0,
      category_d_sessions: 0,
      category_e_sessions: 0,
      category_f_sessions: 0,
      candidate_pool_summary: {},
      degree_scope_distribution: {},
      session_candidate_summaries: [],
    });
    (schedulingApi.listTimetableVersions as any).mockResolvedValueOnce([
      {
        id: 'ver-diag-1234',
        version_tag: 'v1.0-Fall2026',
        status: 'OPTIMIZED',
        total_sessions: 5,
        assigned_sessions: 4,
        unassigned_sessions: 1,
        objective_score: 95.0,
        created_at: '2026-11-12T10:00:00Z',
      },
    ]);

    render(
      <MemoryRouter>
        <DiagnosticsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Export PDF/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Export Excel/i })).toBeInTheDocument();
      expect(screen.getByRole('combobox', { name: /Select Timetable Version for Export/i })).toBeInTheDocument();
    });

    // Version is auto-selected as initial entry
    fireEvent.click(screen.getByRole('button', { name: /Export PDF/i }));
    await waitFor(() => {
      expect(exportsApi.exportDiagnosticsPdf).toHaveBeenCalledWith('ver-diag-1234');
    });

    fireEvent.click(screen.getByRole('button', { name: /Export Excel/i }));
    await waitFor(() => {
      expect(exportsApi.exportDiagnosticsExcel).toHaveBeenCalledWith('ver-diag-1234');
    });
  });

  it('DiagnosticsPage: export cannot proceed when no version is selected and buttons are disabled', async () => {
    (schedulingApi.runPreflight as any).mockResolvedValueOnce({
      total_sessions: 2,
      valid_sessions: 2,
      invalid_sessions: 0,
      sessions_with_available_candidates: 2,
      category_a_sessions: 0,
      category_b_sessions: 0,
      category_d_sessions: 0,
      category_e_sessions: 0,
      category_f_sessions: 0,
      candidate_pool_summary: {},
      degree_scope_distribution: {},
      session_candidate_summaries: [],
    });
    (schedulingApi.listTimetableVersions as any).mockResolvedValueOnce([]);

    render(
      <MemoryRouter>
        <DiagnosticsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      const pdfBtn = screen.getByRole('button', { name: /Export PDF/i });
      const excelBtn = screen.getByRole('button', { name: /Export Excel/i });
      expect(pdfBtn).toBeDisabled();
      expect(excelBtn).toBeDisabled();
    });

    expect(exportsApi.exportDiagnosticsPdf).not.toHaveBeenCalled();
    expect(exportsApi.exportDiagnosticsExcel).not.toHaveBeenCalled();
  });

  it('DiagnosticsPage: displays export error alert safely when export fails', async () => {
    (schedulingApi.runPreflight as any).mockResolvedValueOnce({
      total_sessions: 2,
      valid_sessions: 2,
      invalid_sessions: 0,
      sessions_with_available_candidates: 2,
      category_a_sessions: 0,
      category_b_sessions: 0,
      category_d_sessions: 0,
      category_e_sessions: 0,
      category_f_sessions: 0,
      candidate_pool_summary: {},
      degree_scope_distribution: {},
      session_candidate_summaries: [],
    });
    (schedulingApi.listTimetableVersions as any).mockResolvedValueOnce([
      {
        id: 'ver-err-1',
        version_tag: 'v1.0-Err',
        status: 'OPTIMIZED',
        total_sessions: 2,
        assigned_sessions: 1,
        unassigned_sessions: 1,
        objective_score: 50.0,
        created_at: '2026-11-12T10:00:00Z',
      },
    ]);
    (exportsApi.exportDiagnosticsPdf as any).mockRejectedValueOnce(new Error('Network export failure'));

    render(
      <MemoryRouter>
        <DiagnosticsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Export PDF/i })).not.toBeDisabled();
    });

    fireEvent.click(screen.getByRole('button', { name: /Export PDF/i }));

    await waitFor(() => {
      expect(screen.getByText(/Network export failure/i)).toBeInTheDocument();
    });
  });

  it('StudentTimetablePage: renders Download PDF and Download Excel for authenticated student', async () => {
    (studentApi.getOwnTimetable as any).mockResolvedValueOnce([
      {
        assignment_id: 'assign-1',
        session_id: 'sess-1',
        academic_year: 2026,
        semester: 'ODD',
        section_name: 'Sec-A',
        btech_year: 3,
        subject_code: 'CS301',
        subject_name: 'Operating Systems Lab',
        laboratory_room: 'Lab-101',
        faculty_name: 'Dr. Turing',
        day_of_week: 'MONDAY',
        slot_index: 1,
        start_time: '09:00',
        end_time: '11:00',
        guide_matched: true,
        domain_matched: true,
        preference_rank: 1,
        years_handled: 2,
      },
    ]);

    render(
      <MemoryRouter>
        <StudentTimetablePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Download PDF/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Download Excel/i })).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /Download PDF/i }));
    expect(exportsApi.exportMyTimetablePdf).toHaveBeenCalled();

    fireEvent.click(screen.getByRole('button', { name: /Download Excel/i }));
    expect(exportsApi.exportMyTimetableExcel).toHaveBeenCalled();
  });

  it('Export failure does not crash the page', async () => {
    (studentApi.getOwnTimetable as any).mockResolvedValueOnce([]);
    (exportsApi.exportMyTimetablePdf as any).mockRejectedValueOnce(new Error('Network error downloading PDF'));

    render(
      <MemoryRouter>
        <StudentTimetablePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('button', { name: /Download PDF/i })).toBeInTheDocument();
    });

    // Clicking should fail safely without unmounting or crashing the component
    fireEvent.click(screen.getByRole('button', { name: /Download PDF/i }));
    expect(screen.getByText(/My Teaching Assistant Timetable/i)).toBeInTheDocument();
  });
});
