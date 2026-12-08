import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { StudentDashboardPage } from '../pages/student/StudentDashboardPage';
import { StudentTimetablePage } from '../pages/student/StudentTimetablePage';
import { StudentSelfServicePage } from '../pages/student/StudentSelfServicePage';
import { studentApi } from '../api/student';
import { adminApi } from '../api/admin';

// Mock studentApi and adminApi
vi.mock('../api/student', () => ({
  studentApi: {
    getOwnProfile: vi.fn(),
    getOwnTimetable: vi.fn(),
    getOwnAvailability: vi.fn(),
    declareOwnAvailability: vi.fn(),
    deleteOwnAvailability: vi.fn(),
    getOwnPreferences: vi.fn(),
    setOwnPreference: vi.fn(),
    deleteOwnPreference: vi.fn(),
    getOwnExperience: vi.fn(),
    declareOwnExperience: vi.fn(),
    deleteOwnExperience: vi.fn(),
  },
}));

vi.mock('../api/admin', () => ({
  adminApi: {
    listTimeSlots: vi.fn(),
    listSubjects: vi.fn(),
  },
}));

describe('Student Portal & Self-Service Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('Eligible student: renders profile and eligible banner', async () => {
    (studentApi.getOwnProfile as any).mockResolvedValueOnce({
      id: 'stud-1',
      registration_number: '2024MT0101',
      full_name: 'Aarav Sharma',
      email: 'aarav@institute.edu',
      degree_program: 'MTECH',
      enrollment_year: 2024,
      is_eligible: true,
      department_id: 'dept-1',
      department_code: 'CSE',
      department_name: 'Computer Science and Engineering',
      guide_faculty_name: 'Dr. Ramesh Kumar',
      research_area: 'AI Systems',
      created_at: '2026-01-01',
    });

    (studentApi.getOwnTimetable as any).mockResolvedValueOnce([]);

    render(
      <MemoryRouter>
        <StudentDashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Aarav Sharma')).toBeInTheDocument();
      expect(screen.getByText('2024MT0101')).toBeInTheDocument();
      expect(screen.getByText(/Eligible for Teaching Assistantship/i)).toBeInTheDocument();
      expect(screen.getByText('CSE')).toBeInTheDocument();
    });
  });

  it('Ineligible student: can authenticate, access profile, and see clear eligibility notice', async () => {
    // Ineligible student must NOT be blocked from logging in or viewing their profile
    (studentApi.getOwnProfile as any).mockResolvedValueOnce({
      id: 'stud-2',
      registration_number: '2024PH0202',
      full_name: 'Priya Patel',
      email: 'priya@institute.edu',
      degree_program: 'PHD',
      enrollment_year: 2023,
      is_eligible: false,
      department_id: 'dept-1',
      department_code: 'CSE',
      department_name: 'Computer Science and Engineering',
      guide_faculty_name: 'Dr. Sunita Rao',
      research_area: 'Cloud Networks',
      created_at: '2026-01-01',
    });

    (studentApi.getOwnTimetable as any).mockResolvedValueOnce([]);

    render(
      <MemoryRouter>
        <StudentDashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Priya Patel')).toBeInTheDocument();
      expect(screen.getByText('2024PH0202')).toBeInTheDocument();
      // Verifies the explicit warning banner explaining ineligibility
      expect(screen.getByText(/Scheduling Eligibility Notice/i)).toBeInTheDocument();
      expect(screen.getByText(/Ineligible for TA Allocation/i)).toBeInTheDocument();
      // Verifies notice informs student they still have full self-service access
      expect(
        screen.getByText(/You have full access to view this portal and submit preferences/i)
      ).toBeInTheDocument();
    });
  });

  it('Student Timetable: renders assigned lab sessions', async () => {
    (studentApi.getOwnTimetable as any).mockResolvedValueOnce([
      {
        assignment_id: 'assign-1',
        session_id: 'session-101',
        student_id: 'stud-1',
        student_reg_no: '2024MT0101',
        student_name: 'Aarav Sharma',
        degree_program: 'MTECH',
        day_of_week: 'MONDAY',
        slot_index: 1,
        subject_code: 'CS101',
        subject_name: 'Programming Fundamentals Lab',
        laboratory_room: 'Computer Lab 1',
        faculty_name: 'Dr. Ramesh Kumar',
        is_manual_override: false,
        guide_matched: true,
        domain_matched: true,
      },
    ]);

    render(
      <MemoryRouter>
        <StudentTimetablePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/CS101/i)).toBeInTheDocument();
      expect(screen.getByText(/Programming Fundamentals Lab/i)).toBeInTheDocument();
      expect(screen.getByText(/Computer Lab 1/i)).toBeInTheDocument();
    });
  });

  it('Student Self-Service: adds availability blockout exception', async () => {
    (studentApi.getOwnAvailability as any).mockResolvedValue([]);
    (studentApi.getOwnPreferences as any).mockResolvedValue([]);
    (studentApi.getOwnExperience as any).mockResolvedValue([]);
    (adminApi.listTimeSlots as any).mockResolvedValue([
      {
        id: 'slot-1',
        day_of_week: 'MONDAY',
        slot_index: 1,
        start_time: '09:00:00',
        end_time: '11:00:00',
      },
    ]);
    (adminApi.listSubjects as any).mockResolvedValue([
      {
        id: 'sub-1',
        code: 'CS101',
        name: 'Programming Lab',
        canonical_btech_year: 1,
        department_id: 'dept-1',
      },
    ]);

    (studentApi.declareOwnAvailability as any).mockResolvedValueOnce({
      id: 'avail-1',
      student_id: 'stud-1',
      time_slot_id: 'slot-1',
      is_available: false,
      reason: 'Course exam conflict',
    });

    render(
      <MemoryRouter>
        <StudentSelfServicePage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText(/Student Self-Service Portal/i)).toBeInTheDocument();
    });

    const reasonInput = screen.getByPlaceholderText(/e\.g\. Course conflict, Research group meeting/i);
    fireEvent.change(reasonInput, { target: { value: 'Course exam conflict' } });

    const declareBtn = screen.getByRole('button', { name: /declare unavailable/i });
    fireEvent.click(declareBtn);

    await waitFor(() => {
      expect(studentApi.declareOwnAvailability).toHaveBeenCalledWith({
        time_slot_id: 'slot-1',
        is_available: false,
        reason: 'Course exam conflict',
      });
    });
  });
});
