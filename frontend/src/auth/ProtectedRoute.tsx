import React from 'react';
import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from './AuthContext';
import { UserRole } from '../types';

interface ProtectedRouteProps {
  allowedRole: UserRole;
}

export const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ allowedRole }) => {
  const { isAuthenticated, role, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="flex items-center justify-center min-h-screen bg-slate-50">
        <div className="flex flex-col items-center gap-3">
          <div className="w-10 h-10 border-4 border-brand-500 border-t-transparent rounded-full animate-spin" />
          <p className="text-sm font-medium text-slate-600">Verifying session...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    const loginTarget = allowedRole === 'ADMIN' ? '/login/admin' : '/login/student';
    return <Navigate to={loginTarget} replace />;
  }

  if (role !== allowedRole) {
    const homeTarget = role === 'ADMIN' ? '/admin' : '/student';
    return <Navigate to={homeTarget} replace />;
  }

  return <Outlet />;
};

