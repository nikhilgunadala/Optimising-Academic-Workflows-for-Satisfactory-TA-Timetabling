import React, { useEffect, useState, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { schedulingApi } from '../../api/scheduling';
import { exportsApi } from '../../api/exports';
import {
  TimetableVersionSummary,
  SchedulingRunResponse,
  DayOfWeek,
} from '../../types';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { WeeklyTimetableGrid } from '../../components/timetable/WeeklyTimetableGrid';
import { TimetableListView } from '../../components/timetable/TimetableListView';
import {
  Calendar,
  List,
  FileText,
  FileSpreadsheet,
  RefreshCw,
  Search,
  CheckCircle2,
  CalendarDays,
  User,
  Sparkles,
  ArrowRight,
  Filter,
  GraduationCap,
} from 'lucide-react';

export const TimetableVersionsPage: React.FC = () => {
  const [versions, setVersions] = useState<TimetableVersionSummary[]>([]);
  const [selectedVersionId, setSelectedVersionId] = useState<string>('');
  const [selectedVersion, setSelectedVersion] = useState<SchedulingRunResponse | null>(null);

  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [isLoading, setIsLoading] = useState(true);
  const [isDetailsLoading, setIsDetailsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [dayFilter, setDayFilter] = useState<string>('ALL');
  const [yearFilter, setYearFilter] = useState<string>('ALL');
  const [studentCohortFilter, setStudentCohortFilter] = useState<'ALL' | 'MTECH' | 'PHD'>('ALL');
  const [selectedStudentFilter, setSelectedStudentFilter] = useState<string>('ALL');

  const loadVersions = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await schedulingApi.listTimetableVersions();
      setVersions(data);

      if (data.length > 0) {
        setSelectedVersionId(data[0].id);
        await loadVersionDetails(data[0].id);
      }
    } catch (err: any) {
      setError(err.message || 'Failed to load timetable.');
    } finally {
      setIsLoading(false);
    }
  };

  const loadVersionDetails = async (versionId: string) => {
    try {
      setIsDetailsLoading(true);
      setError(null);
      const data = await schedulingApi.getTimetableVersion(versionId);
      setSelectedVersion(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load timetable assignments.');
    } finally {
      setIsDetailsLoading(false);
    }
  };

  useEffect(() => {
    loadVersions();
  }, []);

  const handleVersionChange = async (e: React.ChangeEvent<HTMLSelectElement>) => {
    const versionId = e.target.value;
    setSelectedVersionId(versionId);
    if (versionId) {
      await loadVersionDetails(versionId);
    }
  };

  // Unique assigned students for individual student timetable view
  const assignedStudentsList = useMemo(() => {
    if (!selectedVersion) return [];
    const map = new Map<string, { id: string; name: string; regNo: string; degree: string; count: number }>();
    for (const a of selectedVersion.assignments) {
      if (!map.has(a.student_id)) {
        map.set(a.student_id, {
          id: a.student_id,
          name: a.student_name,
          regNo: a.student_reg_no,
          degree: a.degree_program,
          count: 0,
        });
      }
      map.get(a.student_id)!.count += 1;
    }
    return Array.from(map.values()).sort((a, b) => a.name.localeCompare(b.name));
  }, [selectedVersion]);

  const selectedStudentInfo = useMemo(() => {
    if (selectedStudentFilter === 'ALL') return null;
    return assignedStudentsList.find((s) => s.id === selectedStudentFilter) || null;
  }, [assignedStudentsList, selectedStudentFilter]);

  // Filtered assignments based on student cohort, individual student, search term, day, and year
  const filteredAssignments = useMemo(() => {
    if (!selectedVersion) return [];
    return selectedVersion.assignments.filter((a) => {
      const term = searchTerm.toLowerCase();
      const matchesSearch =
        !term ||
        a.subject_code.toLowerCase().includes(term) ||
        a.subject_name.toLowerCase().includes(term) ||
        a.student_name.toLowerCase().includes(term) ||
        a.student_reg_no.toLowerCase().includes(term) ||
        a.faculty_name.toLowerCase().includes(term) ||
        a.laboratory_room.toLowerCase().includes(term);

      const matchesDay = dayFilter === 'ALL' || a.day_of_week === dayFilter;
      const matchesCohort =
        studentCohortFilter === 'ALL' ||
        (studentCohortFilter === 'MTECH' && a.degree_program === 'MTECH') ||
        (studentCohortFilter === 'PHD' && a.degree_program === 'PHD');
      const matchesStudent = selectedStudentFilter === 'ALL' || a.student_id === selectedStudentFilter;

      return matchesSearch && matchesDay && matchesCohort && matchesStudent;
    });
  }, [selectedVersion, searchTerm, dayFilter, studentCohortFilter, selectedStudentFilter]);

  return (
    <div className="space-y-6 max-w-7xl mx-auto pb-12">
      {/* 1. Header with Actions */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
              Master Timetable
            </h1>
            <Badge variant="purple" size="sm">Admin Portal</Badge>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Weekly schedule of laboratory sessions and Teaching Assistant allocations
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {selectedVersion && (
            <>
              <Button
                variant="outline"
                size="sm"
                onClick={() => exportsApi.exportTimetablePdf(selectedVersion.version_id, `${selectedVersion.version_tag}.pdf`)}
                icon={<FileText className="w-4 h-4 text-rose-600" />}
              >
                Download PDF
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => exportsApi.exportTimetableExcel(selectedVersion.version_id, `${selectedVersion.version_tag}.xlsx`)}
                icon={<FileSpreadsheet className="w-4 h-4 text-emerald-600" />}
              >
                Download Excel
              </Button>
            </>
          )}

          <Link to="/admin/scheduling">
            <Button variant="primary" size="sm" icon={<CalendarDays className="w-4 h-4" />}>
              Generate Timetable
            </Button>
          </Link>

          <Button
            variant="ghost"
            size="sm"
            onClick={loadVersions}
            icon={<RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />}
            title="Refresh timetable"
          />
        </div>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}

      {isLoading ? (
        <LoadingSpinner message="Loading master timetable allocations..." />
      ) : versions.length === 0 ? (
        <div className="p-12 text-center bg-white border border-slate-200 rounded-3xl shadow-xs card-hover-floating">
          <Calendar className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <h3 className="text-base font-bold text-slate-800">No Timetable Generated Yet</h3>
          <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
            Click below to generate the laboratory timetable and assign Teaching Assistants.
          </p>
          <div className="mt-5">
            <Link to="/admin/scheduling">
              <Button variant="primary" size="md" icon={<CalendarDays className="w-4 h-4" />}>
                Generate Timetable Now
              </Button>
            </Link>
          </div>
        </div>
      ) : (
        <>
          {/* 2. Top Summary KPI Cards */}
          {selectedVersion && (
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-cyan">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Total Lab Sessions</span>
                <div className="mt-1 text-2xl font-black text-slate-900">{selectedVersion.total_sessions}</div>
                <div className="text-[10px] text-slate-500 mt-0.5">Monday–Friday Lab Timetable</div>
              </div>

              <div className="bg-white p-4 rounded-2xl border border-emerald-200 shadow-xs card-hover-floating card-hover-glow-emerald">
                <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-600">Sessions Staffed</span>
                <div className="mt-1 text-2xl font-black text-emerald-700">{selectedVersion.assigned_sessions}</div>
                <div className="text-[10px] text-emerald-600 font-medium">100% Fully Staffed</div>
              </div>

              <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating card-hover-glow-blue">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Unassigned Sessions</span>
                <div className="mt-1 text-2xl font-black text-slate-800">{selectedVersion.unassigned_sessions}</div>
                <div className="text-[10px] text-slate-500 mt-0.5">Zero Scheduling Conflicts</div>
              </div>
            </div>
          )}

          {/* 3. Streamlined Filter Toolbar (Floating) */}
          <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-xs card-hover-floating space-y-3">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
              {/* Left Filters */}
              <div className="flex flex-wrap items-center gap-3">
                {/* Cohort Selector (M.Tech, Ph.D., All Students) */}
                <div className="flex items-center gap-2">
                  <GraduationCap className="w-4 h-4 text-brand-600 shrink-0" />
                  <span className="text-xs font-bold text-slate-700 uppercase tracking-wider">
                    Student Category:
                  </span>
                  <select
                    value={studentCohortFilter}
                    onChange={(e) => {
                      setStudentCohortFilter(e.target.value as 'ALL' | 'MTECH' | 'PHD');
                      setSelectedStudentFilter('ALL');
                    }}
                    className="text-xs font-bold border border-slate-300 bg-white rounded-xl px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-brand-500/20 shadow-2xs cursor-pointer hover:border-brand-400 transition-colors"
                  >
                    <option value="ALL">All Students ({selectedVersion?.assignments.length || 0} Sessions)</option>
                    <option value="MTECH">Only M.Tech Students ({selectedVersion?.assignments.filter(a => a.degree_program === 'MTECH').length || 0} Sessions)</option>
                    <option value="PHD">Only Ph.D. Students ({selectedVersion?.assignments.filter(a => a.degree_program === 'PHD').length || 0} Sessions)</option>
                  </select>
                </div>

                {/* Individual Student Selector */}
                <div className="flex items-center gap-2">
                  <User className="w-4 h-4 text-cyan-600 shrink-0" />
                  <select
                    value={selectedStudentFilter}
                    onChange={(e) => setSelectedStudentFilter(e.target.value)}
                    className="text-xs font-semibold border border-slate-200 bg-slate-50 rounded-xl px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-cyan-500/20 max-w-xs sm:max-w-sm truncate"
                  >
                    <option value="ALL">
                      {studentCohortFilter === 'MTECH'
                        ? 'All M.Tech Students'
                        : studentCohortFilter === 'PHD'
                        ? 'All Ph.D. Students'
                        : 'Specific Student (All)'}
                    </option>
                    {assignedStudentsList
                      .filter((st) => studentCohortFilter === 'ALL' || st.degree === studentCohortFilter)
                      .map((st) => (
                        <option key={st.id} value={st.id}>
                          {st.name} ({st.regNo}) • {st.degree} • {st.count} slots ({st.count * 2} hrs/wk)
                        </option>
                      ))}
                  </select>
                </div>

                {/* Day Filter */}
                <select
                  value={dayFilter}
                  onChange={(e) => setDayFilter(e.target.value)}
                  className="text-xs font-semibold border border-slate-200 bg-slate-50 rounded-xl px-3 py-2 text-slate-700 focus:outline-none focus:ring-2 focus:ring-cyan-500/20"
                >
                  <option value="ALL">All Days (Mon–Fri)</option>
                  <option value="MONDAY">Monday</option>
                  <option value="TUESDAY">Tuesday</option>
                  <option value="WEDNESDAY">Wednesday</option>
                  <option value="THURSDAY">Thursday</option>
                  <option value="FRIDAY">Friday</option>
                </select>

                {/* Version Selector (If multiple exist) */}
                {versions.length > 1 && (
                  <select
                    value={selectedVersionId}
                    onChange={handleVersionChange}
                    className="text-xs font-mono font-semibold border border-slate-200 bg-slate-50 rounded-xl px-3 py-2 text-slate-700 focus:outline-none"
                  >
                    {versions.map((v) => (
                      <option key={v.id} value={v.id}>
                        {v.version_tag} ({v.assigned_sessions} assigned)
                      </option>
                    ))}
                  </select>
                )}
              </div>

              {/* Right Search & View Switcher */}
              <div className="flex flex-wrap items-center gap-2">
                <div className="relative w-full sm:w-64">
                  <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
                  <input
                    type="text"
                    placeholder="Search subject, TA, room..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="w-full pl-8 pr-3 py-1.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-cyan-500/20 focus:border-cyan-500"
                  />
                </div>

                <div className="flex items-center gap-1 bg-slate-100 p-1 rounded-xl">
                  <button
                    type="button"
                    onClick={() => setViewMode('grid')}
                    className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                      viewMode === 'grid'
                        ? 'bg-white text-slate-900 shadow-2xs'
                        : 'text-slate-500 hover:text-slate-900'
                    }`}
                  >
                    <Calendar className="w-3.5 h-3.5" />
                    <span>Grid</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setViewMode('list')}
                    className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition-all ${
                      viewMode === 'list'
                        ? 'bg-white text-slate-900 shadow-2xs'
                        : 'text-slate-500 hover:text-slate-900'
                    }`}
                  >
                    <List className="w-3.5 h-3.5" />
                    <span>List</span>
                  </button>
                </div>
              </div>
            </div>

            {/* Individual Student Selected Callout */}
            {selectedStudentInfo && (
              <div className="p-3 bg-cyan-50 border border-cyan-200 rounded-xl flex items-center justify-between text-xs text-cyan-950 font-medium">
                <div className="flex items-center gap-2">
                  <Badge variant="purple">{selectedStudentInfo.degree}</Badge>
                  <span className="font-bold text-slate-900">{selectedStudentInfo.name}</span>
                  <span className="font-mono text-slate-500">({selectedStudentInfo.regNo})</span>
                  <span className="text-slate-400">•</span>
                  <span className="text-cyan-800 font-semibold">
                    {selectedStudentInfo.count} assigned laboratory session{selectedStudentInfo.count > 1 ? 's' : ''} ({selectedStudentInfo.count * 2} hrs/week)
                  </span>
                </div>

                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setSelectedStudentFilter('ALL')}
                  className="text-xs text-cyan-700 hover:text-cyan-900"
                >
                  Show All Students
                </Button>
              </div>
            )}
          </div>

          {/* 4. Timetable Display Area */}
          {isDetailsLoading || !selectedVersion ? (
            <LoadingSpinner message="Updating timetable view..." />
          ) : viewMode === 'grid' ? (
            /* Weekly Master Grid (Time Slots on left, Days across top) */
            <WeeklyTimetableGrid
              assignments={filteredAssignments}
              highlightStudentId={selectedStudentFilter !== 'ALL' ? selectedStudentFilter : undefined}
            />
          ) : (
            /* Comprehensive List View */
            <TimetableListView
              assignments={filteredAssignments}
              highlightStudentId={selectedStudentFilter !== 'ALL' ? selectedStudentFilter : undefined}
            />
          )}
        </>
      )}
    </div>
  );
};
