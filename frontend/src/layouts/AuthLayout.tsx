import React from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';

export const AuthLayout: React.FC = () => {
  const location = useLocation();

  const isAdmin = location.pathname.includes('/admin');
  const isStudent = location.pathname.includes('/student');

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-brand-950 flex flex-col justify-center py-12 sm:px-6 lg:px-8">
      <div className="sm:mx-auto sm:w-full sm:max-w-md text-center">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-brand-500 text-white font-black text-xl shadow-lg mb-3">
          TA
        </div>

        <h2 className="text-2xl font-bold tracking-tight text-white">
          Timetable Allocation System
        </h2>

        <p className="mt-1 text-xs text-slate-400">
          Automated M.Tech & Ph.D. Laboratory Assistantship Management
        </p>
      </div>

      <div className="mt-8 sm:mx-auto sm:w-full sm:max-w-md">
        <div className="bg-white py-8 px-6 shadow-2xl rounded-2xl sm:px-10 border border-slate-200/80">
          {/* Portal Navigation */}
          {(isAdmin || isStudent) && (
            <div className="grid grid-cols-2 p-1 bg-slate-100 rounded-lg mb-6">
              <Link
                to="/login/admin"
                className={`py-2 text-center text-xs font-semibold rounded-md transition-colors ${
                  isAdmin
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-500 hover:text-slate-800'
                }`}
              >
                Admin Portal
              </Link>

              <Link
                to="/login/student"
                className={`py-2 text-center text-xs font-semibold rounded-md transition-colors ${
                  isStudent
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-500 hover:text-slate-800'
                }`}
              >
                Student Portal
              </Link>
            </div>
          )}

          <Outlet />
        </div>

        <p className="mt-6 text-center text-xs text-slate-400">
          Automated M.Tech &amp; Ph.D. Lab Timetable Allocation System
        </p>
      </div>
    </div>
  );
};