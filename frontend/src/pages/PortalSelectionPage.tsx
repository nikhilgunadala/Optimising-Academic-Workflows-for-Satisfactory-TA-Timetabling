import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ShieldCheck, GraduationCap, ArrowRight } from 'lucide-react';

export const PortalSelectionPage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-brand-950 flex flex-col">
      <div className="flex-1 flex items-center justify-center px-6 py-12">
        <div className="w-full max-w-5xl">
          <div className="text-center mb-10">
            <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-brand-500 text-white font-black text-2xl shadow-xl mb-5">
              TA
            </div>

            <h1 className="text-3xl sm:text-4xl font-bold tracking-tight text-white">
              Timetable Allocation System
            </h1>

            <p className="mt-3 text-sm sm:text-base text-slate-400 max-w-2xl mx-auto">
              Automated M.Tech & Ph.D. Laboratory Assistantship Management
            </p>

            <p className="mt-2 text-xs text-slate-500">
              Select your portal to continue
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <button
              type="button"
              onClick={() => navigate('/login/student')}
              className="group text-left bg-white rounded-2xl p-7 shadow-2xl border border-slate-200 hover:border-brand-400 hover:shadow-brand-950/30 transition-all duration-200 hover:-translate-y-1"
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center justify-center w-14 h-14 rounded-xl bg-brand-50 text-brand-600 group-hover:bg-brand-100 transition-colors">
                  <GraduationCap className="w-7 h-7" />
                </div>

                <ArrowRight className="w-5 h-5 text-slate-300 group-hover:text-brand-600 group-hover:translate-x-1 transition-all" />
              </div>

              <h2 className="mt-6 text-xl font-bold text-slate-900">
                Student Portal
              </h2>

              <p className="mt-2 text-sm leading-6 text-slate-500">
                Access your timetable, profile information, self-service
                features, and laboratory assistantship details.
              </p>

              <div className="mt-5 text-xs font-semibold text-brand-600">
                Student Login / Registration
              </div>
            </button>

            <button
              type="button"
              onClick={() => navigate('/login/admin')}
              className="group text-left bg-white rounded-2xl p-7 shadow-2xl border border-slate-200 hover:border-brand-400 hover:shadow-brand-950/30 transition-all duration-200 hover:-translate-y-1"
            >
              <div className="flex items-start justify-between">
                <div className="flex items-center justify-center w-14 h-14 rounded-xl bg-slate-100 text-slate-700 group-hover:bg-slate-200 transition-colors">
                  <ShieldCheck className="w-7 h-7" />
                </div>

                <ArrowRight className="w-5 h-5 text-slate-300 group-hover:text-brand-600 group-hover:translate-x-1 transition-all" />
              </div>

              <h2 className="mt-6 text-xl font-bold text-slate-900">
                Admin Portal
              </h2>

              <p className="mt-2 text-sm leading-6 text-slate-500">
                Manage students, faculty, laboratories, schedules, timetable
                generation, integrations, diagnostics, and system settings.
              </p>

              <div className="mt-5 text-xs font-semibold text-brand-600">
                Admin Login / Registration
              </div>
            </button>
          </div>

          <div className="mt-10 text-center">
            <p className="text-xs text-slate-500">
              Automated M.Tech &amp; Ph.D. Lab Timetable Allocation System
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default PortalSelectionPage;