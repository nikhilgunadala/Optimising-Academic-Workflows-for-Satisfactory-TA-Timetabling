import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { SchedulingPage } from '../pages/admin/SchedulingPage';
import { schedulingApi } from '../api/scheduling';

vi.mock('../api/scheduling', () => ({
  schedulingApi: {
    runPreflight: vi.fn(),
    generateSchedule: vi.fn(),
    listVersions: vi.fn(),
    getVersion: vi.fn(),
  },
}));

describe('CP-SAT Sequential Lexicographic Scheduling Engine Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('runs preflight diagnostics and renders Category breakdown and generation results with exact locks', async () => {
    // 1. Mock Preflight API response
    (schedulingApi.runPreflight as any).mockResolvedValueOnce({
      total_sessions: 20,
      valid_sessions: 18,
      invalid_sessions: 0,
      sessions_with_available_candidates: 18,
      category_a_sessions: 2,
      category_b_sessions: 1,
      category_d_sessions: 0,
      category_e_sessions: 0,
      category_f_sessions: 0,
      candidate_pool_summary: {},
      degree_scope_distribution: {},
      session_candidate_summaries: [
        {
          session_id: 'sc-1',
          academic_year: 2026,
          subject_code: 'CS101',
          subject_name: 'Programming Lab',
          canonical_btech_year: 1,
          section_btech_year: 1,
          section_name: 'CS-A',
          department_code: 'CSE',
          faculty_employee_id: 'FAC01',
          faculty_name: 'Dr. Ramesh Kumar',
          laboratory_room: 'Lab 1',
          day_of_week: 'MONDAY',
          slot_index: 1,
          time_slot_id: 'slot-1',
          is_active: true,
          total_eligible_count: 5,
          available_eligible_count: 4,
          candidates: [],
        },
      ],
    });

    // 2. Mock Generate API response (7-pass lexicographic optimization)
    (schedulingApi.generateSchedule as any).mockResolvedValueOnce({
      version_id: 'ver-uuid-1',
      version_tag: 'ALLOCATION_2026_TEST',
      status: 'COMPLETED',
      solver_status: 'OPTIMAL',
      total_execution_time_ms: 850,
      total_sessions: 20,
      assigned_sessions: 18,
      unassigned_sessions: 2,
      model_statistics: {
        total_sessions: 20,
        candidate_pairs_count: 40,
        decision_variables_count: 40,
        slack_variables_count: 2,
        hard_constraints_count: 65,
        eligible_students_count: 10,
        unavailable_candidates_count: 2,
        expected_unassigned_from_preflight: 2,
      },
      pass_results: [
        {
          pass_number: 1,
          name: 'Maximize Staffing',
          objective_type: 'MAXIMIZE',
          optimum_value: 18,
          status: 'OPTIMAL',
          solve_time_ms: 120,
          constraint_added: 'Staffing == 18',
        },
        {
          pass_number: 2,
          name: 'Maximize Guide Matches',
          objective_type: 'MAXIMIZE',
          optimum_value: 12,
          status: 'OPTIMAL',
          solve_time_ms: 150,
          constraint_added: 'GuideMatches == 12',
        },
        {
          pass_number: 3,
          name: 'Maximize Domain Matches',
          objective_type: 'MAXIMIZE',
          optimum_value: 15,
          status: 'OPTIMAL',
          solve_time_ms: 140,
          constraint_added: 'DomainMatches == 15',
        },
        {
          pass_number: 4,
          name: 'Maximize Student Preferences',
          objective_type: 'MAXIMIZE',
          optimum_value: 84,
          status: 'OPTIMAL',
          solve_time_ms: 180,
          constraint_added: 'PreferenceScore == 84',
        },
        {
          pass_number: 5,
          name: 'Minimize Non-Experienced Senior Assignments',
          objective_type: 'MINIMIZE',
          optimum_value: 0,
          status: 'OPTIMAL',
          solve_time_ms: 110,
          constraint_added: 'ExperiencePenalty == 0',
        },
        {
          pass_number: 6,
          name: 'Minimize Workload Spread Variance',
          objective_type: 'MINIMIZE',
          optimum_value: 2,
          status: 'OPTIMAL',
          solve_time_ms: 160,
          constraint_added: 'WorkloadSpread == 2',
        },
        {
          pass_number: 7,
          name: 'Deterministic Tie Break',
          objective_type: 'MINIMIZE',
          optimum_value: 0,
          status: 'OPTIMAL',
          solve_time_ms: 80,
          constraint_added: 'Exact Tie Break',
        },
      ],
      assignments: [
        {
          assignment_id: 'asgn-1',
          session_id: 'sess-1',
          student_id: 'stud-1',
          student_reg_no: '2024MT0101',
          student_name: 'Aarav Sharma',
          degree_program: 'MTECH',
          subject_code: 'CS101',
          subject_name: 'Programming Lab',
          day_of_week: 'MONDAY',
          slot_index: 1,
          laboratory_room: 'Lab 1',
          faculty_name: 'Dr. Ramesh Kumar',
          is_manual_override: false,
          guide_matched: true,
          domain_matched: true,
        },
      ],
      conflicts: [
        {
          conflict_id: 'conf-1',
          session_id: 'sess-unstaff-1',
          day_of_week: 'FRIDAY',
          slot_index: 4,
          subject_code: 'CS401',
          laboratory_room: 'Lab 3',
          conflict_category: 'C',
          diagnostic_message: 'No eligible Ph.D. students available for Year 4 B.Tech lab at Friday Slot 4',
        },
      ],
    });

    render(
      <MemoryRouter>
        <SchedulingPage />
      </MemoryRouter>
    );

    // Initial page load check
    expect(
      screen.getByText('CP-SAT Sequential Lexicographic Scheduling Engine')
    ).toBeInTheDocument();

    // Click "Run Preflight Analysis"
    const preflightBtn = screen.getByRole('button', { name: /run preflight analysis/i });
    fireEvent.click(preflightBtn);

    // Verify Preflight API was called with default STRICT policy
    await waitFor(() => {
      expect(schedulingApi.runPreflight).toHaveBeenCalledWith('STRICT');
    });

    // Check that preflight summary and categories are rendered
    await waitFor(() => {
      expect(screen.getByText('Pre-Flight Feasibility Summary')).toBeInTheDocument();
      expect(screen.getByText(/Category A \(No TAs\)/i)).toBeInTheDocument();
      expect(screen.getByText(/Category B \(Unavailable\)/i)).toBeInTheDocument();
      expect(screen.getByText(/Category D \(Reserved\)/i)).toBeInTheDocument();
      expect(screen.getByText(/Category F \(Invalid\)/i)).toBeInTheDocument();
    });

    // Now Trigger Step 2: Generate Timetable
    const generateBtn = screen.getByRole('button', { name: /generate timetable/i });
    fireEvent.click(generateBtn);

    await waitFor(() => {
      expect(schedulingApi.generateSchedule).toHaveBeenCalled();
    });

    // Verify generation results display exact locks and counts
    await waitFor(() => {
      expect(screen.getByText(/Optimization Succeeded:/i)).toBeInTheDocument();
      expect(screen.getByText('Staffing == 18')).toBeInTheDocument();
      expect(screen.getByText('GuideMatches == 12')).toBeInTheDocument();
      expect(screen.getByText('DomainMatches == 15')).toBeInTheDocument();
      expect(screen.getByText('PreferenceScore == 84')).toBeInTheDocument();
      expect(screen.getByText('ExperiencePenalty == 0')).toBeInTheDocument();
      expect(screen.getByText('WorkloadSpread == 2')).toBeInTheDocument();
      expect(screen.getByText('Exact Tie Break')).toBeInTheDocument();
      // Check assigned and unassigned breakdown
      expect(screen.getByText(/Aarav Sharma/i)).toBeInTheDocument();
      expect(screen.getByText('CS401')).toBeInTheDocument();
      expect(screen.getByText(/No eligible Ph\.D\. students available/i)).toBeInTheDocument();
    });
  });
});
