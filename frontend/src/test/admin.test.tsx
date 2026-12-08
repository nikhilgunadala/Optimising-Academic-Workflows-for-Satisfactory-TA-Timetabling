import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { DepartmentsManagementPage } from '../pages/admin/DepartmentsManagementPage';
import { StudentsManagementPage } from '../pages/admin/StudentsManagementPage';
import { BTechTimetablePage } from '../pages/admin/BTechTimetablePage';
import { adminApi } from '../api/admin';

vi.mock('../api/admin', () => ({
  adminApi: {
    listDepartments: vi.fn(),
    createDepartment: vi.fn(),
    updateDepartment: vi.fn(),
    deleteDepartment: vi.fn(),
    listStudents: vi.fn(),
    createStudent: vi.fn(),
    updateStudent: vi.fn(),
    listBTechSessions: vi.fn(),
    listFaculty: vi.fn(),
  },
}));

describe('Admin Management & Safe 409 Conflict Handling Tests', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('Departments: lists departments and gracefully handles 409 conflict when deleting referenced entity', async () => {
    (adminApi.listDepartments as any).mockResolvedValue([
      {
        id: 'dept-1',
        code: 'CSE',
        name: 'Computer Science and Engineering',
        created_at: '2026-01-01',
      },
    ]);

    // Mock 409 conflict on delete
    (adminApi.deleteDepartment as any).mockRejectedValueOnce({
      status: 409,
      message: 'Cannot delete Department CSE because it has 42 associated students and subjects.',
    });

    render(
      <MemoryRouter>
        <DepartmentsManagementPage />
      </MemoryRouter>
    );

    // Verify department rendered
    await waitFor(() => {
      expect(screen.getByText('Computer Science and Engineering')).toBeInTheDocument();
      expect(screen.getByText('CSE')).toBeInTheDocument();
    });

    // Click delete button
    const deleteBtn = screen.getByRole('button', { name: /delete/i });
    fireEvent.click(deleteBtn);

    // Confirmation modal should open
    await waitFor(() => {
      expect(screen.getByText('Delete Department')).toBeInTheDocument();
    });

    const confirmDeleteBtn = screen.getByRole('button', { name: /confirm deletion/i });
    fireEvent.click(confirmDeleteBtn);

    // Modal closes and error alert displays the 409 conflict message cleanly
    await waitFor(() => {
      expect(
        screen.getByText(/Cannot delete Department CSE because it has 42 associated students and subjects\./i)
      ).toBeInTheDocument();
    });
  });

  it('Students: filters students by degree and eligibility', async () => {
    (adminApi.listStudents as any).mockResolvedValue([
      {
        id: 's-1',
        registration_number: '2024MT01',
        full_name: 'MTech Eligible',
        email: 'm1@inst.edu',
        degree_program: 'MTECH',
        curriculum_year: 1,
        is_eligible: true,
        is_active: true,
        department_code: 'CSE',
      },
      {
        id: 's-2',
        registration_number: '2023PH02',
        full_name: 'PhD Ineligible',
        email: 'p2@inst.edu',
        degree_program: 'PHD',
        curriculum_year: 2,
        is_eligible: false,
        is_active: true,
        department_code: 'CSE',
      },
    ]);
    (adminApi.listDepartments as any).mockResolvedValue([]);
    (adminApi.listFaculty as any).mockResolvedValue([]);

    render(
      <MemoryRouter>
        <StudentsManagementPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('MTech Eligible')).toBeInTheDocument();
      expect(screen.getByText('PhD Ineligible')).toBeInTheDocument();
    });

    // Test Degree Filter
    const degreeSelect = screen.getByLabelText(/degree filter/i);
    fireEvent.change(degreeSelect, { target: { value: 'MTECH' } });

    await waitFor(() => {
      expect(screen.getByText('MTech Eligible')).toBeInTheDocument();
      expect(screen.queryByText('PhD Ineligible')).not.toBeInTheDocument();
    });

    // Reset degree filter, test eligibility filter
    fireEvent.change(degreeSelect, { target: { value: 'ALL' } });
    const eligSelect = screen.getByLabelText(/eligibility filter/i);
    fireEvent.change(eligSelect, { target: { value: 'INELIGIBLE' } });

    await waitFor(() => {
      expect(screen.queryByText('MTech Eligible')).not.toBeInTheDocument();
      expect(screen.getByText('PhD Ineligible')).toBeInTheDocument();
    });
  });

  it('B.Tech Timetable: confirms immutable read-only view with zero edit/delete controls', async () => {
    (adminApi.listBTechSessions as any).mockResolvedValue([
      {
        id: 'btech-1',
        day_of_week: 'MONDAY',
        slot_number: 1,
        start_time: '09:00:00',
        end_time: '11:00:00',
        subject_code: 'CS101',
        subject_name: 'Data Structures Lab',
        laboratory_name: 'Software Lab 1',
        section_name: 'CS-A',
        curriculum_year: 1,
        faculty_name: 'Prof. Sharma',
        source_type: 'INGESTED',
      },
    ]);

    render(
      <MemoryRouter>
        <BTechTimetablePage />
      </MemoryRouter>
    );

    // Verify header and immutability notice
    await waitFor(() => {
      expect(screen.getByText('Fixed B.Tech Laboratory Timetable')).toBeInTheDocument();
      expect(screen.getByText('Upstream Timetable Immutability')).toBeInTheDocument();
      expect(screen.getByText(/strictly fixed and immutable/i)).toBeInTheDocument();
      expect(screen.getByText(/Manual editing or slot shifting controls are strictly disabled/i)).toBeInTheDocument();
    });

    // Confirm that there are no "Edit", "Delete", "Add Session", or "Create" buttons
    expect(screen.queryByRole('button', { name: /create/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /add session/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /edit/i })).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /delete/i })).not.toBeInTheDocument();
  });
});
