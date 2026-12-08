import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { TimetableVersionsPage } from '../pages/admin/TimetableVersionsPage';
import { schedulingApi } from '../api/scheduling';
import { manualOverrideApi } from '../api/manualOverride';
import { ManualOverrideModal } from '../components/admin/ManualOverrideModal';

vi.mock('../api/scheduling', () => ({
  schedulingApi: {
    listTimetableVersions: vi.fn(),
    getTimetableVersion: vi.fn(),
  },
}));

vi.mock('../api/manualOverride', () => ({
  manualOverrideApi: {
    getSessionCandidates: vi.fn(),
    validateOverride: vi.fn(),
    applyOverride: vi.fn(),
    removeAssignment: vi.fn(),
  },
}));

vi.mock('../api/exports', () => ({
  exportsApi: {
    exportTimetablePdf: vi.fn(),
    exportTimetableExcel: vi.fn(),
  },
}));

describe('Phase 7 Manual Timetable Adjustment & Hard Constraint UI Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  const mockVersionSummary = {
    id: 'ver-111',
    version_tag: 'v1.0-test',
    status: 'OPTIMIZED',
    total_sessions: 2,
    assigned_sessions: 1,
    unassigned_sessions: 1,
    objective_score: 95.0,
    execution_time_ms: 250,
    created_at: new Date().toISOString(),
  };

  const mockVersionDetails = {
    version_id: 'ver-111',
    version_tag: 'v1.0-test',
    status: 'OPTIMIZED',
    solver_status: 'OPTIMAL',
    total_sessions: 2,
    assigned_sessions: 1,
    unassigned_sessions: 1,
    total_execution_time_ms: 250,
    model_statistics: { total_sessions: 2 },
    pass_results: [],
    assignments: [
      {
        assignment_id: 'asgn-1',
        session_id: 'sess-1',
        student_id: 'stud-1',
        student_reg_no: '2026MTECH01',
        student_name: 'Rahul Sharma',
        degree_program: 'MTECH',
        subject_code: 'CS101',
        subject_name: 'C Programming Lab',
        day_of_week: 'MONDAY',
        slot_index: 1,
        laboratory_room: 'Lab-A',
        faculty_name: 'Dr. Suresh',
        is_manual_override: false,
      },
    ],
    conflicts: [
      {
        conflict_id: 'conf-1',
        session_id: 'sess-2',
        subject_code: 'CS201',
        day_of_week: 'TUESDAY',
        slot_index: 2,
        laboratory_room: 'Lab-B',
        conflict_category: 'B',
        diagnostic_message: 'All eligible candidates unavailable at session slot',
      },
    ],
  };

  it('renders TimetableVersionsPage and opens inspection modal with Adjust TA controls', async () => {
    (schedulingApi.listTimetableVersions as any).mockResolvedValue([mockVersionSummary]);
    (schedulingApi.getTimetableVersion as any).mockResolvedValue(mockVersionDetails);

    render(
      <MemoryRouter>
        <TimetableVersionsPage />
      </MemoryRouter>
    );

    // Verify version tag appears
    await waitFor(() => {
      expect(screen.getByText('v1.0-test')).toBeInTheDocument();
    });

    // Click Inspect
    const inspectBtn = screen.getByRole('button', { name: /Inspect/i });
    fireEvent.click(inspectBtn);

    // Verify inspect modal content
    await waitFor(() => {
      expect(screen.getByText(/Staffed Sessions/i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Adjust TA/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /Assign TA/i })).toBeInTheDocument();
    });
  });

  it('ManualOverrideModal: loads candidates, displays badges, and validates hard constraints', async () => {
    const mockCandidates = [
      {
        student_id: 'stud-valid',
        registration_number: '2026MTECH02',
        full_name: 'Priya Patel',
        degree_program: 'MTECH',
        research_area: 'Systems',
        is_eligible: true,
        is_available: true,
        has_overlap: false,
        can_assign: true,
        guide_matched: false,
        domain_matched: false,
        exclusion_reasons: [],
      },
      {
        student_id: 'stud-invalid',
        registration_number: '2026PHD01',
        full_name: 'Amit Verma',
        degree_program: 'PHD',
        research_area: 'AI',
        is_eligible: false,
        is_available: true,
        has_overlap: false,
        can_assign: false,
        guide_matched: false,
        domain_matched: false,
        exclusion_reasons: ['Ph.D. restricted to 2nd-4th Yr labs'],
      },
    ];

    (manualOverrideApi.getSessionCandidates as any).mockResolvedValueOnce({
      session_id: 'sess-1',
      subject_code: 'CS101',
      subject_name: 'C Programming Lab',
      day_of_week: 'MONDAY',
      slot_index: 1,
      canonical_btech_year: 1,
      candidates: mockCandidates,
    });

    (manualOverrideApi.validateOverride as any).mockImplementation((vId: string, sId: string, studId: string) => {
      if (studId === 'stud-invalid') {
        return Promise.resolve({
          valid: false,
          conflict_category: 'A',
          message: 'M.Tech students are strictly restricted to 1st-Year C Programming labs.',
          exclusion_reasons: ['WRONG_DEGREE_OR_YEAR'],
        });
      }
      return Promise.resolve({
        valid: true,
        conflict_category: null,
        message: 'All hard constraints satisfied: Candidate is eligible, available, and non-overlapping.',
        exclusion_reasons: [],
      });
    });

    const onOverrideSuccess = vi.fn();
    const onClose = vi.fn();

    render(
      <MemoryRouter>
        <ManualOverrideModal
          isOpen={true}
          onClose={onClose}
          versionId="ver-111"
          versionTag="v1.0-test"
          sessionId="sess-1"
          subjectCode="CS101"
          subjectName="C Programming Lab"
          dayOfWeek="MONDAY"
          slotIndex={1}
          laboratoryRoom="Lab-A"
          currentStudentName="Rahul Sharma (2026MTECH01)"
          currentStudentId="stud-1"
          onOverrideSuccess={onOverrideSuccess}
        />
      </MemoryRouter>
    );

    // Candidates loaded
    await waitFor(() => {
      expect(screen.getByText('Priya Patel')).toBeInTheDocument();
      expect(screen.getByText('Amit Verma')).toBeInTheDocument();
    });

    // Verify badges
    expect(screen.getByText('Eligible & Available')).toBeInTheDocument();
    expect(screen.getByText('Ineligible')).toBeInTheDocument();

    // Select invalid student -> triggers validateOverride
    fireEvent.click(screen.getByText('Amit Verma'));

    await waitFor(() => {
      expect(screen.getByText(/Violation: Category A/i)).toBeInTheDocument();
    });

    // The Apply TA Override button should be disabled
    const submitBtn = screen.getByRole('button', { name: /Apply TA Override/i });
    expect(submitBtn).toBeDisabled();

    // Now select valid student -> triggers validateOverride
    fireEvent.click(screen.getByText('Priya Patel'));

    await waitFor(() => {
      expect(screen.getByText(/Hard Constraints Verified/i)).toBeInTheDocument();
    });

    // Submit button should now be enabled
    expect(submitBtn).not.toBeDisabled();

    // Submit override
    (manualOverrideApi.applyOverride as any).mockResolvedValueOnce({
      success: true,
      new_version_id: 'ver-111-rev1',
      new_version_tag: 'v1.0-test-rev1',
      source_version_id: 'ver-111',
      session_id: 'sess-1',
      student_id: 'stud-valid',
      is_manual_override: true,
      message: 'Session reassigned successfully',
      total_sessions: 2,
      assigned_sessions: 1,
      unassigned_sessions: 1,
    });

    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(manualOverrideApi.applyOverride).toHaveBeenCalledWith(
        'ver-111',
        'sess-1',
        'stud-valid',
        undefined,
        undefined
      );
      expect(onOverrideSuccess).toHaveBeenCalled();
      expect(onClose).toHaveBeenCalled();
    });
  });

  it('ManualOverrideModal: supports unassigning / removing TA', async () => {
    (manualOverrideApi.getSessionCandidates as any).mockResolvedValueOnce({
      session_id: 'sess-1',
      subject_code: 'CS101',
      subject_name: 'C Programming Lab',
      day_of_week: 'MONDAY',
      slot_index: 1,
      canonical_btech_year: 1,
      candidates: [],
    });

    (manualOverrideApi.removeAssignment as any).mockResolvedValueOnce({
      success: true,
      new_version_id: 'ver-111-rev1',
      new_version_tag: 'v1.0-test-rev1',
      source_version_id: 'ver-111',
      session_id: 'sess-1',
      student_id: null,
      is_manual_override: true,
      message: 'Session unassigned successfully',
      total_sessions: 2,
      assigned_sessions: 0,
      unassigned_sessions: 2,
    });

    const onOverrideSuccess = vi.fn();
    const onClose = vi.fn();

    render(
      <MemoryRouter>
        <ManualOverrideModal
          isOpen={true}
          onClose={onClose}
          versionId="ver-111"
          versionTag="v1.0-test"
          sessionId="sess-1"
          subjectCode="CS101"
          subjectName="C Programming Lab"
          dayOfWeek="MONDAY"
          slotIndex={1}
          laboratoryRoom="Lab-A"
          currentStudentName="Rahul Sharma (2026MTECH01)"
          currentStudentId="stud-1"
          onOverrideSuccess={onOverrideSuccess}
        />
      </MemoryRouter>
    );

    // Switch to Remove TA mode
    const removeTab = screen.getByRole('button', { name: /Unassign \/ Remove TA/i });
    fireEvent.click(removeTab);

    // Confirm notice appears
    expect(screen.getByText(/Unassign Session Notice/i)).toBeInTheDocument();

    const confirmRemovalBtn = screen.getByRole('button', { name: /Confirm TA Removal/i });
    expect(confirmRemovalBtn).not.toBeDisabled();

    fireEvent.click(confirmRemovalBtn);

    await waitFor(() => {
      expect(manualOverrideApi.removeAssignment).toHaveBeenCalledWith(
        'ver-111',
        'sess-1',
        undefined,
        undefined
      );
      expect(onOverrideSuccess).toHaveBeenCalled();
      expect(onClose).toHaveBeenCalled();
    });
  });
});
