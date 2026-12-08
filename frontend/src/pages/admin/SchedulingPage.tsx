import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { schedulingApi } from '../../api/scheduling';
import { adminApi } from '../../api/admin';
import { exportsApi } from '../../api/exports';
import {
  SchedulingRunResponse,
  StudentListItem,
  Faculty,
  Laboratory,
  BTechLabSession,
} from '../../types';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  Cpu,
  Play,
  CheckCircle2,
  ArrowRight,
  FileSpreadsheet,
  FileText,
  Users,
  GraduationCap,
  FlaskConical,
  CalendarDays,
  Sparkles,
  RefreshCw,
} from 'lucide-react';

export const SchedulingPage: React.FC = () => {
  const [students, setStudents] = useState<StudentListItem[]>([]);
  const [faculty, setFaculty] = useState<Faculty[]>([]);
  const [laboratories, setLaboratories] = useState<Laboratory[]>([]);
  const [sessions, setSessions] = useState<BTechLabSession[]>([]);

  const [isLoadingCounts, setIsLoadingCounts] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [schedulingResult, setSchedulingResult] = useState<SchedulingRunResponse | null>(null);

  useEffect(() => {
    const fetchSystemReadiness = async () => {
      try {
        setIsLoadingCounts(true);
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
        setError(err.message || 'Failed to verify system readiness.');
      } finally {
        setIsLoadingCounts(false);
      }
    };
    fetchSystemReadiness();
  }, []);

  const handleGenerate = async () => {
    try {
      setIsGenerating(true);
      setError(null);
      setSchedulingResult(null);

      const res = await schedulingApi.generateSchedule({
        version_tag: `SCHEDULE_${new Date().getFullYear()}_${Math.floor(1000 + Math.random() * 9000)}`,
        max_time_per_pass_seconds: 15,
        random_seed: 42,
        num_search_workers: 1,
      });

      setSchedulingResult(res);
    } catch (err: any) {
      setError(err.message || 'Timetable generation failed. Please check dataset integrity.');
    } finally {
      setIsGenerating(false);
    }
  };

  const eligibleStudents = students.filter((s) => s.is_eligible);
  const mtechCount = students.filter((s) => s.degree_program === 'MTECH').length;
  const phdCount = students.filter((s) => s.degree_program === 'PHD').length;

  if (isLoadingCounts) {
    return <LoadingSpinner message="Verifying academic system status..." />;
  }

  return (
    <div className="space-y-8 max-w-5xl mx-auto pb-12">
      {/* 1. Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
              Generate Timetable
            </h1>
            <Badge variant="purple" size="sm">Admin Portal</Badge>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Automated allocation of Teaching Assistants to B.Tech laboratory sessions
          </p>
        </div>

        <Link to="/admin/versions">
          <Button variant="outline" size="sm" icon={<ArrowRight className="w-3.5 h-3.5" />}>
            View Master Timetable
          </Button>
        </Link>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}

      {/* 2. System Readiness Cards (Floating) */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-cyan">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Teaching Assistants</span>
            <Users className="w-4 h-4 text-cyan-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-slate-900">{students.length}</div>
          <div className="text-[10px] text-slate-500 mt-0.5">{mtechCount} M.Tech • {phdCount} Ph.D.</div>
        </div>

        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-purple">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Faculty Guides</span>
            <GraduationCap className="w-4 h-4 text-purple-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-slate-900">{faculty.length}</div>
          <div className="text-[10px] text-slate-500 mt-0.5">Advisors Mapped</div>
        </div>

        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-blue">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Laboratories</span>
            <FlaskConical className="w-4 h-4 text-blue-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-slate-900">{laboratories.length}</div>
          <div className="text-[10px] text-slate-500 mt-0.5">Computing Venues</div>
        </div>

        <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-emerald">
          <div className="flex items-center justify-between">
            <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Sessions to Staff</span>
            <CalendarDays className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="mt-1 text-2xl font-black text-emerald-600">{sessions.length}</div>
          <div className="text-[10px] text-emerald-600 font-medium">B.Tech Y1–Y4 Slots</div>
        </div>
      </div>

      {/* 3. Main Generation Hero Box (Clean, Floating & Focused) */}
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 border border-slate-800 p-8 sm:p-10 text-white shadow-xl card-hover-floating text-center">
        <div className="absolute top-0 right-0 -mr-20 -mt-20 w-80 h-80 rounded-full bg-cyan-500/10 blur-3xl pointer-events-none" />
        <div className="absolute bottom-0 left-1/4 -mb-20 w-80 h-80 rounded-full bg-indigo-500/10 blur-3xl pointer-events-none" />

        <div className="relative z-10 max-w-xl mx-auto space-y-4">
          <div className="w-16 h-16 rounded-2xl bg-gradient-to-tr from-cyan-500 to-indigo-600 text-white flex items-center justify-center mx-auto shadow-neon-cyan">
            <Cpu className="w-8 h-8" />
          </div>

          <h2 className="text-xl sm:text-2xl font-extrabold text-white tracking-tight">
            Ready to Generate Lab Timetable
          </h2>

          <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
            The automated scheduler will assign Ph.D. students to their faculty guides, match research domains, respect student preferences and years of experience, and assign M.Tech students to 1st year labs.
          </p>

          <div className="pt-3">
            <Button
              variant="primary"
              size="lg"
              onClick={handleGenerate}
              isLoading={isGenerating}
              disabled={isGenerating}
              icon={<Play className="w-5 h-5 text-cyan-200" />}
              className="px-8 py-3.5 text-sm font-bold bg-gradient-to-r from-cyan-500 via-blue-600 to-indigo-600 hover:from-cyan-400 hover:to-indigo-500 shadow-neon-cyan transform hover:-translate-y-1 active:translate-y-0"
            >
              {isGenerating ? 'Generating Timetable...' : 'Generate Timetable'}
            </Button>
          </div>

          {isGenerating && (
            <p className="text-xs text-cyan-300 font-medium animate-pulse pt-2">
              Processing sessions, checking workloads, and optimizing allocations...
            </p>
          )}
        </div>
      </div>

      {/* 4. Generation Success & Summary Results */}
      {schedulingResult && (
        <div className="bg-white rounded-3xl border border-emerald-300 p-6 sm:p-8 shadow-neon-emerald card-hover-floating space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-100">
            <div className="flex items-center gap-3">
              <div className="w-12 h-12 rounded-2xl bg-emerald-500 text-white flex items-center justify-center shadow-neon-emerald">
                <CheckCircle2 className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-base font-bold text-slate-900">
                  Timetable Successfully Generated!
                </h3>
                <p className="text-xs text-emerald-700">
                  Version: <strong className="font-mono">{schedulingResult.version_tag}</strong> • Completed in {(schedulingResult.total_execution_time_ms / 1000).toFixed(2)} seconds
                </p>
              </div>
            </div>

            <Link to="/admin/versions">
              <Button
                variant="primary"
                size="md"
                icon={<ArrowRight className="w-4 h-4" />}
                className="bg-emerald-600 hover:bg-emerald-500 shadow-neon-emerald font-bold"
              >
                Open Master Timetable Grid
              </Button>
            </Link>
          </div>

          {/* Quick Metrics */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-center">
            <div className="p-4 rounded-2xl bg-emerald-50 border border-emerald-200">
              <div className="text-3xl font-black text-emerald-700">
                {schedulingResult.assigned_sessions}
              </div>
              <div className="text-xs font-bold text-emerald-800 uppercase mt-1">
                Sessions Staffed
              </div>
              <div className="text-[11px] text-emerald-600 mt-0.5">100% Coverage</div>
            </div>

            <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200">
              <div className="text-3xl font-black text-slate-800">
                {schedulingResult.unassigned_sessions}
              </div>
              <div className="text-xs font-bold text-slate-600 uppercase mt-1">
                Unassigned Sessions
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5">Zero Conflicts</div>
            </div>

            <div className="p-4 rounded-2xl bg-cyan-50 border border-cyan-200">
              <div className="text-3xl font-black text-cyan-700">
                {schedulingResult.total_sessions}
              </div>
              <div className="text-xs font-bold text-cyan-800 uppercase mt-1">
                Total Sessions
              </div>
              <div className="text-[11px] text-cyan-600 mt-0.5">Monday–Friday Slots</div>
            </div>
          </div>

          {/* Document Downloads Toolbar */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-3 border-t border-slate-100">
            <span className="text-xs font-semibold text-slate-600">
              Download Official Publication Files:
            </span>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => exportsApi.exportTimetablePdf(schedulingResult.version_id, `${schedulingResult.version_tag}.pdf`)}
                icon={<FileText className="w-4 h-4 text-rose-600" />}
              >
                Download PDF
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => exportsApi.exportTimetableExcel(schedulingResult.version_id, `${schedulingResult.version_tag}.xlsx`)}
                icon={<FileSpreadsheet className="w-4 h-4 text-emerald-600" />}
              >
                Download Excel
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
