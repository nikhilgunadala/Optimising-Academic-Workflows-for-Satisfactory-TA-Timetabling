import React from 'react';
import { useAuth } from '../../auth/AuthContext';
import { useSidebar } from '../../context/SidebarContext';
import { LogOut, PanelLeftClose, PanelLeft } from 'lucide-react';
import { Button } from './Button';
import { Badge } from './Badge';

export const Navbar: React.FC = () => {
  const { userEmail, role, registrationNumber, logout } = useAuth();
  const { isSidebarOpen, toggleSidebar } = useSidebar();

  // Generate initials for avatar
  const initials = registrationNumber
    ? registrationNumber.slice(0, 2).toUpperCase()
    : userEmail
    ? userEmail.slice(0, 2).toUpperCase()
    : 'U';

  return (
    <header className="bg-white/95 backdrop-blur-md border-b border-slate-200/80 sticky top-0 z-30 shadow-xs">
      <div className="px-5 py-2.5 flex items-center justify-between">
        {/* Brand identity + Sidebar Toggle Button */}
        <div className="flex items-center gap-3">
          <button
            type="button"
            onClick={toggleSidebar}
            className="p-2 rounded-xl text-slate-600 hover:text-cyan-600 hover:bg-slate-100 transition-all transform hover:-translate-y-0.5 active:translate-y-0 border border-slate-200 shadow-2xs group"
            title={isSidebarOpen ? 'Collapse sidebar' : 'Open sidebar'}
            aria-label="Toggle navigation sidebar"
          >
            {isSidebarOpen ? (
              <PanelLeftClose className="w-4 h-4 text-slate-600 group-hover:text-cyan-600" />
            ) : (
              <PanelLeft className="w-4 h-4 text-cyan-600" />
            )}
          </button>

          <div className="w-9 h-9 rounded-xl bg-gradient-to-tr from-cyan-500 via-blue-600 to-indigo-600 text-white flex items-center justify-center font-black text-sm shadow-neon-cyan tracking-wider">
            TA
          </div>
          <div>
            <h1 className="text-sm font-bold text-slate-900 tracking-tight leading-none">
              Timetable Allocation System
            </h1>
            <p className="text-[11px] text-slate-500 mt-0.5">M.Tech &amp; Ph.D. Lab Management</p>
          </div>
        </div>

        {/* User context & actions */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2.5 pl-3 pr-2 py-1 bg-slate-50 hover:bg-slate-100/80 transition-colors rounded-xl border border-slate-200/70">
            <div className="w-7 h-7 rounded-lg bg-gradient-to-br from-indigo-500 to-brand-600 text-white text-[11px] font-bold flex items-center justify-center shadow-xs">
              {initials}
            </div>
            <div className="text-left hidden sm:block">
              <div className="text-xs font-semibold text-slate-800 leading-tight">
                {registrationNumber || userEmail?.split('@')[0]}
              </div>
              <div className="text-[10px] text-slate-400 leading-tight">
                {userEmail}
              </div>
            </div>
            <Badge variant={role === 'ADMIN' ? 'purple' : 'info'} size="sm">
              {role === 'ADMIN' ? 'Admin' : 'TA Student'}
            </Badge>
          </div>

          <Button
            variant="ghost"
            size="sm"
            icon={<LogOut className="w-3.5 h-3.5" />}
            onClick={logout}
            className="text-slate-600 hover:text-rose-600 hover:bg-rose-50 rounded-xl px-2.5"
            title="Sign out of system"
          >
            <span className="hidden sm:inline">Logout</span>
          </Button>
        </div>
      </div>
    </header>
  );
};
