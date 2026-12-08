import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './auth/AuthContext';
import { SidebarProvider } from './context/SidebarContext';
import { ProtectedRoute } from './auth/ProtectedRoute';

// Layouts
import { AuthLayout } from './layouts/AuthLayout';
import { AdminLayout } from './layouts/AdminLayout';
import { StudentLayout } from './layouts/StudentLayout';

// Public Pages
import { PortalSelectionPage } from './pages/PortalSelectionPage';

// Auth Pages
import { AdminLoginPage } from './pages/auth/AdminLoginPage';
import { StudentLoginPage } from './pages/auth/StudentLoginPage';

// Admin Pages
import { AdminDashboardPage } from './pages/admin/AdminDashboardPage';
import { StudentsManagementPage } from './pages/admin/StudentsManagementPage';
import { FacultyManagementPage } from './pages/admin/FacultyManagementPage';
import { DepartmentsManagementPage } from './pages/admin/DepartmentsManagementPage';
import { SubjectsManagementPage } from './pages/admin/SubjectsManagementPage';
import { LaboratoriesManagementPage } from './pages/admin/LaboratoriesManagementPage';
import { SectionsManagementPage } from './pages/admin/SectionsManagementPage';
import { TimeSlotsPage } from './pages/admin/TimeSlotsPage';
import { ResearchAreasPage } from './pages/admin/ResearchAreasPage';
import { BTechTimetablePage } from './pages/admin/BTechTimetablePage';
import { DataIntegrationPage } from './pages/admin/DataIntegrationPage';
import { SchedulingPage } from './pages/admin/SchedulingPage';
import { TimetableVersionsPage } from './pages/admin/TimetableVersionsPage';
import { DatasetImportPage } from './pages/admin/DatasetImportPage';
import { DiagnosticsPage } from './pages/admin/DiagnosticsPage';
import { AuditLogsPage } from './pages/admin/AuditLogsPage';
import { SettingsPage } from './pages/admin/SettingsPage';

// Student Pages
import { StudentDashboardPage } from './pages/student/StudentDashboardPage';
import { StudentTimetablePage } from './pages/student/StudentTimetablePage';
import { StudentSelfServicePage } from './pages/student/StudentSelfServicePage';

import { NotFoundPage } from './pages/NotFoundPage';

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <SidebarProvider>
        <BrowserRouter>
        <Routes>
          {/* Public Portal Selection */}
          <Route path="/" element={<PortalSelectionPage />} />

          {/* Authentication Routes */}
          <Route path="/login" element={<AuthLayout />}>
            <Route index element={<Navigate to="/login/admin" replace />} />
            <Route path="admin" element={<AdminLoginPage />} />
            <Route path="student" element={<StudentLoginPage />} />
          </Route>

          {/* Admin Protected Routes */}
          <Route element={<ProtectedRoute allowedRole="ADMIN" />}>
            <Route path="/admin" element={<AdminLayout />}>
              <Route index element={<AdminDashboardPage />} />
              <Route path="students" element={<StudentsManagementPage />} />
              <Route path="faculty" element={<FacultyManagementPage />} />
              <Route path="departments" element={<DepartmentsManagementPage />} />
              <Route path="subjects" element={<SubjectsManagementPage />} />
              <Route path="laboratories" element={<LaboratoriesManagementPage />} />
              <Route path="sections" element={<SectionsManagementPage />} />
              <Route path="time-slots" element={<TimeSlotsPage />} />
              <Route path="research-areas" element={<ResearchAreasPage />} />
              <Route path="btech-timetable" element={<BTechTimetablePage />} />
              <Route
                path="integrations/google-sheets"
                element={<DataIntegrationPage />}
              />
              <Route path="scheduling" element={<SchedulingPage />} />
              <Route path="versions" element={<TimetableVersionsPage />} />
              <Route path="dataset-import" element={<DatasetImportPage />} />
              <Route path="diagnostics" element={<DiagnosticsPage />} />
              <Route path="audit-logs" element={<AuditLogsPage />} />
              <Route path="settings" element={<SettingsPage />} />
            </Route>
          </Route>

          {/* Student Protected Routes */}
          <Route element={<ProtectedRoute allowedRole="STUDENT" />}>
            <Route path="/student" element={<StudentLayout />}>
              <Route index element={<StudentDashboardPage />} />
              <Route path="timetable" element={<StudentTimetablePage />} />
              <Route
                path="preference"
                element={<StudentSelfServicePage />}
              />
              <Route
                path="preferences"
                element={<StudentSelfServicePage />}
              />
              <Route
                path="self-service"
                element={<StudentSelfServicePage />}
              />
            </Route>
          </Route>

          {/* Fallback 404 */}
          <Route path="*" element={<NotFoundPage />} />
        </Routes>
      </BrowserRouter>
      </SidebarProvider>
    </AuthProvider>
  );
};

export default App;