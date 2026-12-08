import React, { useEffect, useState } from 'react';
import { studentApi } from '../../api/student';
import { SchedulingAssignmentResult } from '../../types';
import { WeeklyTimetableGrid } from '../../components/timetable/WeeklyTimetableGrid';
import { TimetableListView } from '../../components/timetable/TimetableListView';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import {
  Calendar,
  List,
  Info,
  FileText,
  FileSpreadsheet,
  CheckCircle2,
  Clock,
  Sparkles,
  Layers,
  MapPin,
  RefreshCw,
} from 'lucide-react';
import { exportsApi } from '../../api/exports';

export const StudentTimetablePage: React.FC = () => {
  const [assignments, setAssignments] = useState<SchedulingAssignmentResult[]>([]);
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchTimetable = async () => {
    try {
      setIsLoading(true);
      setError(null);
      const data = await studentApi.getOwnTimetable();
      setAssignments(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load personal timetable.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchTimetable();
  }, []);

  const totalWeeklyHours = assignments.length * 2;
  const uniqueLabs = new Set(assignments.map((a) => a.laboratory_room)).size;

  return (
    <div className="space-y-6">
      {/* Header and Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-xl font-bold text-slate-900 tracking-tight">My Teaching Assistant Schedule</h2>
            <Badge variant="purple" size="sm">Student Portal</Badge>
          </div>
          <p className="text-xs text-slate-500 mt-0.5">
            Your official B.Tech laboratory assignments and weekly schedule
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            size="sm"
            variant="secondary"
            onClick={fetchTimetable}
            icon={<RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />}
          >
            Refresh
          </Button>

          {assignments.length > 0 && (
            <>
              <Button
                size="sm"
                variant="secondary"
                onClick={() => exportsApi.exportMyTimetablePdf()}
                icon={<FileText className="w-4 h-4 text-rose-600" />}
              >
                Download PDF
              </Button>
              <Button
                size="sm"
                variant="secondary"
                onClick={() => exportsApi.exportMyTimetableExcel()}
                icon={<FileSpreadsheet className="w-4 h-4 text-emerald-600" />}
              >
                Download Excel
              </Button>
            </>
          )}

          <div className="flex items-center gap-1 bg-slate-200/80 p-1 rounded-lg">
            <Button
              size="sm"
              variant={viewMode === 'grid' ? 'primary' : 'ghost'}
              onClick={() => setViewMode('grid')}
              icon={<Calendar className="w-4 h-4" />}
            >
              Weekly Grid
            </Button>
            <Button
              size="sm"
              variant={viewMode === 'list' ? 'primary' : 'ghost'}
              onClick={() => setViewMode('list')}
              icon={<List className="w-4 h-4" />}
            >
              List View
            </Button>
          </div>
        </div>
      </div>

      {error && <Alert type="error" onClose={() => setError(null)}>{error}</Alert>}

      {/* Published Timetable Banner */}
      {assignments.length > 0 ? (
        <div className="p-5 bg-gradient-to-r from-emerald-500/10 via-brand-500/10 to-indigo-500/10 border border-emerald-300/80 rounded-2xl flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-xs card-hover-floating card-hover-glow-emerald">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-emerald-600 text-white flex items-center justify-center shrink-0 shadow-sm shadow-emerald-600/30">
              <CheckCircle2 className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-slate-900 leading-tight">Official Allocation Timetable Published</h3>
              <p className="text-xs text-slate-600 mt-0.5">
                You have been assigned to <strong className="text-emerald-700">{assignments.length} laboratory sessions</strong> across <strong className="text-slate-900">{uniqueLabs} venues</strong>.
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 text-xs font-semibold text-slate-700 bg-white/90 px-3.5 py-2 rounded-xl border border-slate-200/80 shadow-2xs">
            <div className="flex items-center gap-1.5 text-slate-700">
              <Clock className="w-3.5 h-3.5 text-brand-600" />
              <span>{assignments.length} slots ({totalWeeklyHours} hrs/week)</span>
            </div>
            <div className="w-px h-4 bg-slate-200 hidden sm:block" />
            <div className="flex items-center gap-1.5 text-slate-700">
              <MapPin className="w-3.5 h-3.5 text-indigo-600" />
              <span>{uniqueLabs} Labs</span>
            </div>
            <div className="w-px h-4 bg-slate-200 hidden sm:block" />
            <Badge variant="purple" size="sm">
              Standard: 2 hrs / slot
            </Badge>
          </div>
        </div>
      ) : (
        <div className="p-10 text-center bg-white border border-slate-200 rounded-3xl shadow-xs card-hover-floating">
          <Calendar className="w-12 h-12 text-slate-300 mx-auto mb-3" />
          <h3 className="text-base font-bold text-slate-800">No Laboratory Assignments Yet</h3>
          <p className="text-xs text-slate-500 mt-1 max-w-md mx-auto">
            The administrator has not yet generated the official timetable for this semester. Your assigned sessions will appear automatically once published.
          </p>
        </div>
      )}

      {/* Main Timetable View */}
      {isLoading ? (
        <LoadingSpinner message="Querying your assigned timetable records..." />
      ) : assignments.length > 0 ? (
        viewMode === 'grid' ? (
          <Card
            title="Weekly Schedule (20 Time Slots)"
            subtitle="Monday through Friday across standard 2-hour laboratory blocks"
          >
            <WeeklyTimetableGrid assignments={assignments} />
          </Card>
        ) : (
          <Card
            title="Detailed Lab Sessions List"
            subtitle="Chronological list of all supervised lab sessions"
          >
            <TimetableListView assignments={assignments} />
          </Card>
        )
      ) : null}
    </div>
  );
};
