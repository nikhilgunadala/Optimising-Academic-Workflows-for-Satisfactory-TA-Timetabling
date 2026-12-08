import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Users,
  GraduationCap,
  Cpu,
  CalendarCheck,
  ChevronDown,
  ChevronRight,
  Database,
  FileSpreadsheet,
  FlaskConical,
  Sliders,
  PanelLeftClose,
} from 'lucide-react';
import { useAuth } from '../../auth/AuthContext';
import { useSidebar } from '../../context/SidebarContext';

export const Sidebar: React.FC = () => {
  const { role } = useAuth();
  const { isSidebarOpen, closeSidebar } = useSidebar();
  const [isToolsOpen, setIsToolsOpen] = useState(false);

  // Core high-frequency admin actions
  const primaryAdminNav = [
    { label: 'Dashboard', to: '/admin', icon: LayoutDashboard, end: true },
    { label: 'Students', to: '/admin/students', icon: Users },
    { label: 'Faculty', to: '/admin/faculty', icon: GraduationCap },
    { label: 'Laboratories', to: '/admin/laboratories', icon: FlaskConical },
    { label: 'Generate Timetable', to: '/admin/scheduling', icon: Cpu },
    { label: 'Master Timetable', to: '/admin/versions', icon: CalendarCheck },
    { label: 'Dataset Import', to: '/admin/dataset-import', icon: FileSpreadsheet },
  ];

  // Secondary academic configuration & system maintenance tools
  const secondaryAdminNav = [
    { label: 'Departments', to: '/admin/departments' },
    { label: 'Subjects & Curriculum', to: '/admin/subjects' },
    { label: 'B.Tech Sections', to: '/admin/sections' },
    { label: 'Time Slots', to: '/admin/time-slots' },
    { label: 'Research Areas', to: '/admin/research-areas' },
    { label: 'Google Sheets Sync', to: '/admin/integrations/google-sheets' },
    { label: 'Audit Security Logs', to: '/admin/audit-logs' },
    { label: 'System Settings', to: '/admin/settings' },
  ];

  const studentNavItems = [
    { label: 'My Dashboard', to: '/student', icon: LayoutDashboard, end: true },
    { label: 'My Timetable', to: '/student/timetable', icon: CalendarCheck },
    { label: 'Preference', to: '/student/preference', icon: Sliders },
  ];

  return (
    <aside
      className={`bg-slate-900 text-slate-300 min-h-[calc(100vh-57px)] flex flex-col shrink-0 border-r border-slate-800 shadow-xl select-none transition-all duration-300 ease-in-out ${
        isSidebarOpen
          ? 'w-64 opacity-100 translate-x-0'
          : 'w-0 opacity-0 -translate-x-full border-r-0 pointer-events-none overflow-hidden'
      }`}
    >
      <div className="p-4 flex-1 overflow-y-auto space-y-6 w-64">
        {/* Top Header with Close Sidebar Button */}
        <div className="flex items-center justify-between px-2 pb-2 border-b border-slate-800/80">
          <span className="text-[10px] font-black uppercase tracking-wider text-slate-400">
            {role === 'ADMIN' ? 'Admin Portal' : 'Student Portal'}
          </span>
          <button
            type="button"
            onClick={closeSidebar}
            className="p-1 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition-all transform hover:scale-105"
            title="Close sidebar"
            aria-label="Close sidebar"
          >
            <PanelLeftClose className="w-4 h-4" />
          </button>
        </div>

        {role === 'ADMIN' ? (
          <>
            {/* Primary Navigation Section */}
            <div>
              <p className="px-3 text-[10px] font-black uppercase tracking-wider text-slate-400 mb-2">
                Core Operations
              </p>
              <nav className="space-y-1">
                {primaryAdminNav.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.end}
                      className={({ isActive }) =>
                        `flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium transition-all duration-200 transform hover:-translate-y-0.5 active:translate-y-0 ${
                          isActive
                            ? 'bg-gradient-to-r from-cyan-600/90 via-blue-600/90 to-indigo-600/90 text-white shadow-neon-blue font-semibold border-l-2 border-cyan-400'
                            : 'text-slate-400 hover:text-white hover:bg-slate-800/80 hover:border-l-2 hover:border-slate-600'
                        }`
                      }
                    >
                      <Icon className="w-4 h-4 shrink-0" />
                      <span>{item.label}</span>
                    </NavLink>
                  );
                })}
              </nav>
            </div>

            {/* Collapsible Secondary Tools Section */}
            <div className="pt-2 border-t border-slate-800/80">
              <button
                type="button"
                onClick={() => setIsToolsOpen(!isToolsOpen)}
                className="w-full flex items-center justify-between px-3 py-2 text-[10px] font-bold uppercase tracking-wider text-slate-400 hover:text-slate-200 transition-colors rounded-lg hover:bg-slate-800/50"
              >
                <div className="flex items-center gap-2">
                  <Database className="w-3.5 h-3.5 text-slate-400" />
                  <span>Academic Catalog &amp; Tools</span>
                </div>
                {isToolsOpen ? (
                  <ChevronDown className="w-3.5 h-3.5 text-slate-400" />
                ) : (
                  <ChevronRight className="w-3.5 h-3.5 text-slate-400" />
                )}
              </button>

              {isToolsOpen && (
                <div className="mt-1 pl-4 space-y-0.5 border-l border-slate-800 ml-3">
                  {secondaryAdminNav.map((item) => (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      className={({ isActive }) =>
                        `block px-3 py-1.5 rounded-lg text-xs transition-all duration-150 transform hover:-translate-x-0.5 ${
                          isActive
                            ? 'bg-slate-800 text-cyan-400 font-semibold'
                            : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
                        }`
                      }
                    >
                      {item.label}
                    </NavLink>
                  ))}
                </div>
              )}
            </div>
          </>
        ) : (
          /* Student Navigation */
          <div>
            <p className="px-3 text-[10px] font-black uppercase tracking-wider text-slate-400 mb-2">
              Student Assistant Portal
            </p>
            <nav className="space-y-1">
              {studentNavItems.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium transition-all duration-200 transform hover:-translate-y-0.5 active:translate-y-0 ${
                        isActive
                          ? 'bg-gradient-to-r from-brand-600 to-indigo-600 text-white shadow-md shadow-brand-600/30 font-semibold'
                          : 'text-slate-400 hover:text-white hover:bg-slate-800/80'
                      }`
                    }
                  >
                    <Icon className="w-4 h-4 shrink-0" />
                    <span>{item.label}</span>
                  </NavLink>
                );
              })}
            </nav>
          </div>
        )}
      </div>
    </aside>
  );
};
