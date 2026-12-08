import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { adminApi } from '../../api/admin';
import {
  StudentListItem,
  Faculty,
  Laboratory,
  BTechLabSession,
} from '../../types';
import { Button } from '../../components/common/Button';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  Users,
  GraduationCap,
  FlaskConical,
  CalendarDays,
  Zap,
  Sparkles,
  FileSpreadsheet,
  ChevronRight,
  ArrowRight,
  Database,
  CalendarCheck,
  CheckCircle2,
} from 'lucide-react';

export const AdminDashboardPage: React.FC = () => {
  const [students, setStudents] = useState<StudentListItem[]>([]);
  const [faculty, setFaculty] = useState<Faculty[]>([]);
  const [laboratories, setLaboratories] = useState<Laboratory[]>([]);
  const [sessions, setSessions] = useState<BTechLabSession[]>([]);

  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchDashboardStats = async () => {
      try {
        setIsLoading(true);
        const [stus, facs, labs, sess] = await Promise.all([
          adminApi.listStudents(),
          adminApi.listFaculty(),
          adminApi.listLaboratories(),
          adminApi.listBTechSessions(),
        ]);
        setStudents(stus);
        setFaculty(facs);
        setLaboratories(labs);
        setSessions(sess);
      } catch (err: any) {
        setError(err.message || 'Failed to load administrative dashboard.');
      } finally {
        setIsLoading(false);
      }
    };
    fetchDashboardStats();
  }, []);

  if (isLoading) {
    return <LoadingSpinner message="Loading academic system metrics..." />;
  }

  const eligibleStudentsCount = students.filter((s) => s.is_eligible).length;
  const mtechCount = students.filter((s) => s.degree_program === 'MTECH').length;
  const phdCount = students.filter((s) => s.degree_program === 'PHD').length;
  const operationalLabsCount = laboratories.filter((l) => l.is_operational).length;

  return (
    <div className="space-y-8 max-w-7xl mx-auto pb-12">
      {/* 1. HERO BANNER: Clean, Spacious & Floating */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-8 sm:p-10 text-white shadow-xl transition-all duration-300">
        {/* Subtle Ambient Glow */}
        <div className="absolute top-0 right-0 -mr-20 -mt-20 w-80 h-80 rounded-full bg-cyan-500/10 blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 left-1/3 -mb-20 w-80 h-80 rounded-full bg-indigo-500/10 blur-3xl pointer-events-none" />

        <div className="relative z-10 flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-white">
              Academic Lab Administration
            </h1>
            <p className="text-xs sm:text-sm text-slate-300 max-w-2xl leading-relaxed">
              Overview of Teaching Assistants, Faculty Guides, Laboratories, and Timetable Allocations.
            </p>
          </div>

          {/* Floating Action Buttons */}
          <div className="flex flex-wrap items-center gap-3">
            <Link to="/admin/scheduling">
              <button
                type="button"
                className="group px-5 py-2.5 rounded-2xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-white font-semibold text-xs tracking-wide shadow-neon-cyan hover:shadow-cyan-500/40 transition-all duration-300 transform hover:-translate-y-1 active:translate-y-0 flex items-center gap-2.5 cursor-pointer"
              >
                <Zap className="w-4 h-4 text-cyan-100 group-hover:rotate-12 transition-transform duration-300" />
                <span>Generate Timetable</span>
              </button>
            </Link>

            <Link to="/admin/dataset-import">
              <button
                type="button"
                className="px-5 py-2.5 rounded-2xl bg-slate-800/90 hover:bg-slate-700/90 border border-emerald-500/40 hover:border-emerald-400 text-emerald-300 font-semibold text-xs tracking-wide shadow-sm hover:shadow-emerald-500/20 transition-all duration-300 transform hover:-translate-y-1 active:translate-y-0 flex items-center gap-2.5 cursor-pointer"
              >
                <FileSpreadsheet className="w-4 h-4 text-emerald-400" />
                <span>Upload Dataset</span>
              </button>
            </Link>
          </div>
        </div>
      </div>

      {error && <Alert type="error">{error}</Alert>}

      {/* 2. FOUR PRIMARY METRIC CARDS (Spacious, Floating, Hover Glow) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {/* Card 1: Students */}
        <Link to="/admin/students" className="group">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 card-hover-floating card-hover-glow-cyan h-full flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4">
                <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Teaching Assistants</span>
                <div className="w-10 h-10 rounded-2xl bg-cyan-50 border border-cyan-100 flex items-center justify-center text-cyan-600 group-hover:scale-110 transition-transform duration-300">
                  <Users className="w-5 h-5" />
                </div>
              </div>
              <div className="text-3xl font-black text-slate-900 tracking-tight">{students.length}</div>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-[11px]">
              <span className="text-slate-500 font-medium">{mtechCount} M.Tech • {phdCount} Ph.D.</span>
              <span className="inline-flex items-center gap-1 font-semibold text-emerald-600">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                {eligibleStudentsCount} Active
              </span>
            </div>
          </div>
        </Link>

        {/* Card 2: Faculty */}
        <Link to="/admin/faculty" className="group">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 card-hover-floating card-hover-glow-purple h-full flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4">
                <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Faculty Members</span>
                <div className="w-10 h-10 rounded-2xl bg-purple-50 border border-purple-100 flex items-center justify-center text-purple-600 group-hover:scale-110 transition-transform duration-300">
                  <GraduationCap className="w-5 h-5" />
                </div>
              </div>
              <div className="text-3xl font-black text-slate-900 tracking-tight">{faculty.length}</div>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-[11px]">
              <span className="text-slate-500 font-medium">Research Advisors</span>
              <span className="text-purple-600 font-semibold flex items-center gap-1">
                Domain Leads &rarr;
              </span>
            </div>
          </div>
        </Link>

        {/* Card 3: Laboratories */}
        <Link to="/admin/laboratories" className="group">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 card-hover-floating card-hover-glow-blue h-full flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4">
                <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Laboratories</span>
                <div className="w-10 h-10 rounded-2xl bg-blue-50 border border-blue-100 flex items-center justify-center text-blue-600 group-hover:scale-110 transition-transform duration-300">
                  <FlaskConical className="w-5 h-5" />
                </div>
              </div>
              <div className="text-3xl font-black text-slate-900 tracking-tight">{laboratories.length}</div>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-[11px]">
              <span className="text-slate-500 font-medium">Computing Block</span>
              <span className="inline-flex items-center gap-1 font-semibold text-emerald-600">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
                {operationalLabsCount} Operational
              </span>
            </div>
          </div>
        </Link>

        {/* Card 4: B.Tech Lab Sessions */}
        <Link to="/admin/versions" className="group">
          <div className="bg-white rounded-2xl border border-slate-200 p-6 card-hover-floating card-hover-glow-emerald h-full flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between mb-4">
                <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">Laboratory Sessions</span>
                <div className="w-10 h-10 rounded-2xl bg-emerald-50 border border-emerald-100 flex items-center justify-center text-emerald-600 group-hover:scale-110 transition-transform duration-300">
                  <CalendarDays className="w-5 h-5" />
                </div>
              </div>
              <div className="text-3xl font-black text-slate-900 tracking-tight">{sessions.length}</div>
            </div>
            <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-[11px]">
              <span className="text-slate-500 font-medium">Weekly Lab Timetable</span>
              <span className="inline-flex items-center gap-1 font-semibold text-emerald-600">
                <CheckCircle2 className="w-3.5 h-3.5" />
                100% Scheduled
              </span>
            </div>
          </div>
        </Link>
      </div>

      {/* 3. QUICK MODULE SHORTCUTS (Hover Lift Cards) */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-bold uppercase tracking-wider text-slate-600 flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-cyan-600" />
            Quick Management Hub
          </h2>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <Link
            to="/admin/students"
            className="p-5 rounded-2xl bg-white border border-slate-200 card-hover-floating hover:border-cyan-400 group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="font-bold text-slate-900 text-sm group-hover:text-cyan-600 transition-colors">
                Manage Students
              </span>
              <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 group-hover:text-cyan-600 transition-all" />
            </div>
            <p className="text-xs text-slate-500 leading-relaxed">
              Add, edit, block, unblock students, and check teaching eligibility status.
            </p>
          </Link>

          <Link
            to="/admin/faculty"
            className="p-5 rounded-2xl bg-white border border-slate-200 card-hover-floating hover:border-purple-400 group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="font-bold text-slate-900 text-sm group-hover:text-purple-600 transition-colors">
                Manage Faculty
              </span>
              <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 group-hover:text-purple-600 transition-all" />
            </div>
            <p className="text-xs text-slate-500 leading-relaxed">
              Manage instructors, doctoral guides, and research domain alignments.
            </p>
          </Link>

          <Link
            to="/admin/versions"
            className="p-5 rounded-2xl bg-white border border-slate-200 card-hover-floating hover:border-blue-400 group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="font-bold text-slate-900 text-sm group-hover:text-blue-600 transition-colors">
                Master Timetable
              </span>
              <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 group-hover:text-blue-600 transition-all" />
            </div>
            <p className="text-xs text-slate-500 leading-relaxed">
              Explore weekly grid with Days on left side and Time Slots across top.
            </p>
          </Link>

          <Link
            to="/admin/dataset-import"
            className="p-5 rounded-2xl bg-white border border-slate-200 card-hover-floating hover:border-emerald-400 group"
          >
            <div className="flex items-center justify-between mb-2">
              <span className="font-bold text-slate-900 text-sm group-hover:text-emerald-600 transition-colors">
                Dataset Ingestion
              </span>
              <ChevronRight className="w-4 h-4 text-slate-400 group-hover:translate-x-1 group-hover:text-emerald-600 transition-all" />
            </div>
            <p className="text-xs text-slate-500 leading-relaxed">
              Download the 320-student dataset or upload an updated Excel workbook.
            </p>
          </Link>
        </div>
      </div>
    </div>
  );
};
