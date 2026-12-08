import React, { useEffect, useState } from 'react';
import { adminApi } from '../../api/admin';
import { BTechLabSession } from '../../types';
import { WeeklyTimetableGrid } from '../../components/timetable/WeeklyTimetableGrid';
import { Card } from '../../components/common/Card';
import { Button } from '../../components/common/Button';
import { Badge } from '../../components/common/Badge';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { Calendar, List, Lock, ShieldCheck } from 'lucide-react';

export const BTechTimetablePage: React.FC = () => {
  const [sessions, setSessions] = useState<BTechLabSession[]>([]);
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadSessions = async () => {
      try {
        setIsLoading(true);
        const data = await adminApi.listBTechSessions();
        setSessions(data);
      } catch (err: any) {
        setError(err.message || 'Failed to load fixed B.Tech timetable.');
      } finally {
        setIsLoading(false);
      }
    };
    loadSessions();
  }, []);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Fixed B.Tech Laboratory Timetable</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Upstream timetable defining fixed institutional sessions to be staffed with Teaching Assistants
          </p>
        </div>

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
            Session List
          </Button>
        </div>
      </div>

      {/* Immutability Banner */}
      <Alert type="warning" title="Upstream Timetable Immutability">
        <div className="flex items-start gap-2">
          <Lock className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
          <span>
            The B.Tech timetable is <strong>strictly fixed and immutable</strong>. The system only assigns
            eligible M.Tech and Ph.D. students as TAs to these existing slots. Manual editing or slot shifting
            controls are strictly disabled. Any legitimate structural update must proceed through the verified
            upstream ingestion pipeline.
          </span>
        </div>
      </Alert>

      {error && <Alert type="error">{error}</Alert>}

      {isLoading ? (
        <LoadingSpinner message="Loading B.Tech fixed sessions..." />
      ) : viewMode === 'grid' ? (
        <Card
          title="Master B.Tech Schedule Grid"
          subtitle="All scheduled laboratory sessions organized across the 20 weekly time slots"
        >
          <WeeklyTimetableGrid sessions={sessions} />
        </Card>
      ) : (
        <Card bodyClassName="p-0" className="overflow-hidden">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-700 font-semibold">
              <tr>
                <th className="px-4 py-3">Day & Slot</th>
                <th className="px-4 py-3">Subject</th>
                <th className="px-4 py-3">Section & Cohort</th>
                <th className="px-4 py-3">Laboratory Room</th>
                <th className="px-4 py-3">Supervising Faculty</th>
                <th className="px-4 py-3">Source Type</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {sessions.map((s) => (
                <tr key={s.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="px-4 py-3 font-medium text-slate-900">
                    <div>{s.day_of_week}</div>
                    <div className="text-[11px] text-slate-400">Slot {s.slot_index}</div>
                  </td>
                  <td className="px-4 py-3">
                    <div className="font-bold text-slate-900">{s.subject_code}</div>
                    <div className="text-slate-500 text-[11px]">{s.subject_name}</div>
                  </td>
                  <td className="px-4 py-3">
                    <span className="font-semibold text-slate-800">{s.section_name}</span>
                    <span className="text-slate-400 text-xs ml-1.5">(Year {s.btech_year})</span>
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant="neutral">{s.laboratory_room}</Badge>
                  </td>
                  <td className="px-4 py-3">
                    <div className="text-slate-800 font-medium">{s.faculty_name}</div>
                    <div className="text-slate-400 font-mono text-[10px]">{s.faculty_employee_id}</div>
                  </td>
                  <td className="px-4 py-3">
                    <Badge variant="info" size="sm">
                      {s.source_type}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
};

