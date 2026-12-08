import React, { useEffect, useState } from 'react';
import { adminApi } from '../../api/admin';
import { TimeSlot } from '../../types';
import { Card } from '../../components/common/Card';
import { Badge } from '../../components/common/Badge';
import { Alert } from '../../components/common/Alert';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { Clock, Lock } from 'lucide-react';

export const TimeSlotsPage: React.FC = () => {
  const [timeSlots, setTimeSlots] = useState<TimeSlot[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const loadTimeSlots = async () => {
      try {
        setIsLoading(true);
        const data = await adminApi.listTimeSlots();
        setTimeSlots(data);
      } catch (err: any) {
        setError(err.message || 'Failed to load time slots.');
      } finally {
        setIsLoading(false);
      }
    };
    loadTimeSlots();
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-slate-900">Institutional Time Slots</h2>
        <p className="text-xs text-slate-500 mt-0.5">
          Canonical weekly time slot definitions (Monday through Friday, 4 two-hour blocks)
        </p>
      </div>

      <Alert type="info" title="Read-Only Institutional Reference Data">
        <div className="flex items-center gap-2">
          <Lock className="w-4 h-4 text-sky-600 shrink-0" />
          <span>
            Time slots are foundational institutional reference data. They are intentionally immutable
            and read-only to preserve timetable consistency across academic years.
          </span>
        </div>
      </Alert>

      {error && <Alert type="error">{error}</Alert>}

      {isLoading ? (
        <LoadingSpinner message="Loading weekly time slots..." />
      ) : (
        <Card bodyClassName="p-0" className="overflow-hidden">
          <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
            <thead className="bg-slate-50 text-slate-700 font-semibold">
              <tr>
                <th className="px-4 py-3">Day of Week</th>
                <th className="px-4 py-3">Slot Index</th>
                <th className="px-4 py-3">Start Time</th>
                <th className="px-4 py-3">End Time</th>
                <th className="px-4 py-3">Duration</th>
                <th className="px-4 py-3">Access Level</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {timeSlots.map((ts) => (
                <tr key={ts.id} className="hover:bg-slate-50/70 transition-colors">
                  <td className="px-4 py-3 font-semibold text-slate-900">{ts.day_of_week}</td>
                  <td className="px-4 py-3">
                    <Badge variant="neutral">Slot {ts.slot_index}</Badge>
                  </td>
                  <td className="px-4 py-3 font-mono text-slate-700">{ts.start_time.slice(0, 5)}</td>
                  <td className="px-4 py-3 font-mono text-slate-700">{ts.end_time.slice(0, 5)}</td>
                  <td className="px-4 py-3 text-slate-500">2 Hours</td>
                  <td className="px-4 py-3">
                    <Badge variant="purple">Read-Only</Badge>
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

