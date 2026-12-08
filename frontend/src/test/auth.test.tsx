import React from 'react';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider, useAuth } from '../auth/AuthContext';
import { ProtectedRoute } from '../auth/ProtectedRoute';
import { AdminLoginPage } from '../pages/auth/AdminLoginPage';
import { StudentLoginPage } from '../pages/auth/StudentLoginPage';
import { authApi } from '../api/auth';

// Mock authApi
vi.mock('../api/auth', () => ({
  authApi: {
    requestAdminOtp: vi.fn(),
    verifyAdminOtp: vi.fn(),
    studentLogin: vi.fn(),
    getCurrentUser: vi.fn(),
  },
}));

const MockAdminDashboard = () => {
  const { logout, userEmail } = useAuth();
  return (
    <div>
      <h1>Admin Dashboard</h1>
      <p>Logged in as: {userEmail}</p>
      <button onClick={logout}>Sign Out</button>
    </div>
  );
};

const MockStudentDashboard = () => {
  const { logout, registrationNumber } = useAuth();
  return (
    <div>
      <h1>Student Dashboard</h1>
      <p>Reg No: {registrationNumber}</p>
      <button onClick={logout}>Sign Out</button>
    </div>
  );
};

describe('Authentication & Route Guard Tests', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it('Admin login flow: sends OTP and verifies token successfully', async () => {
    (authApi.requestAdminOtp as any).mockResolvedValueOnce({
      message: 'OTP sent successfully',
      debug_otp: '123456',
    });

    (authApi.verifyAdminOtp as any).mockResolvedValueOnce({
      access_token: 'fake-admin-jwt-token',
      token_type: 'bearer',
      role: 'ADMIN',
      user_id: 'admin-uuid-1',
      email: 'admin@institute.edu',
    });

    render(
      <MemoryRouter initialEntries={['/login/admin']}>
        <AuthProvider>
          <Routes>
            <Route path="/login/admin" element={<AdminLoginPage />} />
            <Route element={<ProtectedRoute allowedRole="ADMIN" />}>
              <Route path="/admin" element={<MockAdminDashboard />} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    // Step 1: Admin Email entry
    const emailInput = screen.getByLabelText(/admin email address/i);
    fireEvent.change(emailInput, { target: { value: 'admin@institute.edu' } });

    const requestOtpBtn = screen.getByRole('button', { name: /request login passcode/i });
    fireEvent.click(requestOtpBtn);

    // Should call authApi.requestAdminOtp
    await waitFor(() => {
      expect(authApi.requestAdminOtp).toHaveBeenCalledWith('admin@institute.edu');
    });

    // Step 2: OTP input should appear
    await waitFor(() => {
      expect(screen.getByLabelText(/6-digit one-time passcode/i)).toBeInTheDocument();
    });

    const otpInput = screen.getByLabelText(/6-digit one-time passcode/i);
    fireEvent.change(otpInput, { target: { value: '123456' } });

    const verifyBtn = screen.getByRole('button', { name: /verify & enter/i });
    fireEvent.click(verifyBtn);

    // Should call authApi.verifyAdminOtp
    await waitFor(() => {
      expect(authApi.verifyAdminOtp).toHaveBeenCalledWith('admin@institute.edu', '123456');
    });

    // Should redirect to /admin and store token
    await waitFor(() => {
      expect(screen.getByText('Admin Dashboard')).toBeInTheDocument();
      expect(screen.getByText(/admin@institute\.edu/i)).toBeInTheDocument();
      expect(localStorage.getItem('auth_token')).toBe('fake-admin-jwt-token');
      expect(localStorage.getItem('auth_role')).toBe('ADMIN');
    });
  });

  it('Student login flow: logs in with registration number and password', async () => {
    (authApi.studentLogin as any).mockResolvedValueOnce({
      access_token: 'fake-student-jwt-token',
      token_type: 'bearer',
      role: 'STUDENT',
      user_id: 'student-user-uuid',
      email: 'student@institute.edu',
      student_id: 'student-uuid-42',
      registration_number: '2024MT0101',
    });

    render(
      <MemoryRouter initialEntries={['/login/student']}>
        <AuthProvider>
          <Routes>
            <Route path="/login/student" element={<StudentLoginPage />} />
            <Route element={<ProtectedRoute allowedRole="STUDENT" />}>
              <Route path="/student" element={<MockStudentDashboard />} />
            </Route>
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    const regNoInput = screen.getByLabelText(/registration number/i);
    const passwordInput = screen.getByLabelText(/account password/i);

    fireEvent.change(regNoInput, { target: { value: '2024MT0101' } });
    fireEvent.change(passwordInput, { target: { value: 'Secret123!' } });

    const signInBtn = screen.getByRole('button', { name: /sign in to student portal/i });
    fireEvent.click(signInBtn);

    await waitFor(() => {
      expect(authApi.studentLogin).toHaveBeenCalledWith('2024MT0101', 'Secret123!');
    });

    await waitFor(() => {
      expect(screen.getByText('Student Dashboard')).toBeInTheDocument();
      expect(screen.getByText(/2024MT0101/i)).toBeInTheDocument();
      expect(localStorage.getItem('auth_token')).toBe('fake-student-jwt-token');
      expect(localStorage.getItem('auth_role')).toBe('STUDENT');
      expect(localStorage.getItem('auth_reg_no')).toBe('2024MT0101');
    });
  });

  it('ProtectedRoute redirects unauthenticated users to login', async () => {
    render(
      <MemoryRouter initialEntries={['/admin']}>
        <AuthProvider>
          <Routes>
            <Route element={<ProtectedRoute allowedRole="ADMIN" />}>
              <Route path="/admin" element={<MockAdminDashboard />} />
            </Route>
            <Route path="/login/admin" element={<div>Admin Login Redirect Page</div>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Admin Login Redirect Page')).toBeInTheDocument();
      expect(screen.queryByText('Admin Dashboard')).not.toBeInTheDocument();
    });
  });

  it('Role Guard: Student cannot access Admin routes', async () => {
    // Seed localStorage as a logged-in student
    localStorage.setItem('auth_token', 'fake-student-token');
    localStorage.setItem('auth_role', 'STUDENT');
    localStorage.setItem('auth_user_id', 'student-user-uuid');
    localStorage.setItem('auth_student_id', 'student-uuid-42');
    localStorage.setItem('auth_reg_no', '2024MT0101');

    (authApi.getCurrentUser as any).mockResolvedValueOnce({
      id: 'student-user-uuid',
      email: 'student@institute.edu',
      role: 'STUDENT',
      is_active: true,
      created_at: '2026-01-01',
    });

    render(
      <MemoryRouter initialEntries={['/admin']}>
        <AuthProvider>
          <Routes>
            <Route element={<ProtectedRoute allowedRole="ADMIN" />}>
              <Route path="/admin" element={<MockAdminDashboard />} />
            </Route>
            <Route path="/student" element={<MockStudentDashboard />} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    // ProtectedRoute redirects student trying to visit admin route to /student
    await waitFor(() => {
      expect(screen.getByText('Student Dashboard')).toBeInTheDocument();
      expect(screen.queryByText('Admin Dashboard')).not.toBeInTheDocument();
    });
  });

  it('Logout clears auth state and localStorage', async () => {
    localStorage.setItem('auth_token', 'fake-admin-token');
    localStorage.setItem('auth_role', 'ADMIN');
    localStorage.setItem('auth_email', 'admin@institute.edu');

    (authApi.getCurrentUser as any).mockResolvedValueOnce({
      id: 'admin-uuid-1',
      email: 'admin@institute.edu',
      role: 'ADMIN',
      is_active: true,
      created_at: '2026-01-01',
    });

    render(
      <MemoryRouter initialEntries={['/admin']}>
        <AuthProvider>
          <Routes>
            <Route element={<ProtectedRoute allowedRole="ADMIN" />}>
              <Route path="/admin" element={<MockAdminDashboard />} />
            </Route>
            <Route path="/login/admin" element={<div>Admin Login Redirect Page</div>} />
          </Routes>
        </AuthProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Admin Dashboard')).toBeInTheDocument();
    });

    const logoutBtn = screen.getByRole('button', { name: /sign out/i });
    fireEvent.click(logoutBtn);

    await waitFor(() => {
      expect(localStorage.getItem('auth_token')).toBeNull();
      expect(localStorage.getItem('auth_role')).toBeNull();
      expect(screen.getByText('Admin Login Redirect Page')).toBeInTheDocument();
    });
  });
});
