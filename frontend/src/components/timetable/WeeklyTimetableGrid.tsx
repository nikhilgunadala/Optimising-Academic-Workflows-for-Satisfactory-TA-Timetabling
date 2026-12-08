import React from 'react';
import { DayOfWeek, SchedulingAssignmentResult, BTechLabSession } from '../../types';
import { Badge } from '../common/Badge';

interface WeeklyTimetableGridProps {
  assignments?: SchedulingAssignmentResult[];
  sessions?: BTechLabSession[];
  highlightStudentId?: string;
}

export const WeeklyTimetableGrid: React.FC<WeeklyTimetableGridProps> = ({
  assignments = [],
  sessions = [],
  highlightStudentId,
}) => {
  // Week days appear on the left side (as rows)
  const days: { key: DayOfWeek; label: string; short: string }[] = [
    { key: 'MONDAY', label: 'Monday', short: 'MON' },
    { key: 'TUESDAY', label: 'Tuesday', short: 'TUE' },
    { key: 'WEDNESDAY', label: 'Wednesday', short: 'WED' },
    { key: 'THURSDAY', label: 'Thursday', short: 'THU' },
    { key: 'FRIDAY', label: 'Friday', short: 'FRI' },
  ];

  // Time slots appear on the top side (as columns)
  const slotLabels = [
    { index: 1, time: '09:00 - 11:00 AM', label: 'Slot 1' },
    { index: 2, time: '11:00 - 01:00 PM', label: 'Slot 2' },
    { index: 3, time: '01:00 - 03:00 PM', label: 'Slot 3' },
    { index: 4, time: '03:00 - 05:00 PM', label: 'Slot 4' },
  ];

  // Helper to find items matching (day, slot_index)
  const getCellAssignments = (day: DayOfWeek, slotIndex: number) => {
    return assignments.filter((a) => a.day_of_week === day && a.slot_index === slotIndex);
  };

  const getCellSessions = (day: DayOfWeek, slotIndex: number) => {
    return sessions.filter((s) => s.day_of_week === day && s.slot_index === slotIndex);
  };

  return (
    <div className="overflow-x-auto border border-slate-200 rounded-xl bg-white shadow-sm">
      <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
        {/* Top Header: Time Slots appear on the top side */}
        <thead className="bg-slate-50">
          <tr>
            <th className="px-5 py-3.5 font-semibold text-slate-700 w-36 uppercase tracking-wider text-[11px] border-r border-slate-200">
              Day \ Time Slot
            </th>
            {slotLabels.map((slot) => (
              <th
                key={slot.index}
                className="px-4 py-3.5 font-semibold text-center border-r border-slate-200 last:border-r-0 min-w-[210px]"
              >
                <div className="text-xs font-bold text-slate-900">{slot.label}</div>
                <div className="text-[11px] font-normal text-slate-500 mt-0.5 font-mono">{slot.time}</div>
              </th>
            ))}
          </tr>
        </thead>

        {/* Body: Week Days appear on the left side */}
        <tbody className="divide-y divide-slate-200">
          {days.map((dayObj) => (
            <tr key={dayObj.key} className="hover:bg-slate-50/50 transition-colors">
              {/* Left-side Header: Week Day */}
              <td className="px-5 py-4 bg-slate-50/80 font-medium text-slate-800 border-r border-slate-200 align-top">
                <div className="flex flex-col">
                  <span className="text-xs font-bold text-slate-900 uppercase tracking-wider">
                    {dayObj.label}
                  </span>
                  <span className="text-[10px] text-slate-400 font-mono mt-0.5 uppercase">
                    {dayObj.short}
                  </span>
                </div>
              </td>

              {/* Time Slot Columns */}
              {slotLabels.map((slot) => {
                const cellAssignments = getCellAssignments(dayObj.key, slot.index);
                const cellSessions = getCellSessions(dayObj.key, slot.index);
                const hasContent = cellAssignments.length > 0 || cellSessions.length > 0;

                return (
                  <td
                    key={`${dayObj.key}-${slot.index}`}
                    className={`px-3 py-3 border-r border-slate-200 last:border-r-0 align-top ${
                      hasContent ? 'bg-white' : 'bg-slate-50/30'
                    }`}
                  >
                    {/* Render Student TA Assignments */}
                    {cellAssignments.length > 0 && (
                      <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
                        {cellAssignments.map((a) => {
                          const isMine = highlightStudentId && a.student_id === highlightStudentId;
                          return (
                            <div
                              key={a.assignment_id}
                              className={`p-2.5 rounded-lg border text-[11px] shadow-xs transition-shadow ${
                                isMine
                                  ? 'bg-brand-50/80 border-brand-300 text-brand-950 font-medium ring-1 ring-brand-400'
                                  : a.degree_program === 'MTECH'
                                  ? 'bg-blue-50/60 border-blue-200 hover:bg-blue-50 text-slate-800'
                                  : 'bg-emerald-50/60 border-emerald-200 hover:bg-emerald-50 text-slate-800'
                              }`}
                            >
                              <div className="flex items-center justify-between gap-1 mb-1">
                                <span className="font-bold text-slate-900">{a.subject_code}</span>
                                <Badge variant="success" size="sm">
                                  {a.laboratory_room}
                                </Badge>
                              </div>
                              <div className="text-slate-600 truncate" title={a.subject_name}>
                                {a.subject_name}
                              </div>
                              <div className="mt-1 flex items-center justify-between text-[10px] text-slate-500 pt-1 border-t border-slate-200/50">
                                <span className="font-semibold text-slate-800 truncate">
                                  TA: {a.student_name}
                                </span>
                                <Badge variant={a.degree_program === 'PHD' ? 'purple' : 'info'} size="sm">
                                  {a.degree_program}
                                </Badge>
                              </div>
                              <div className="text-[10px] text-slate-500 mt-0.5 flex justify-between">
                                <span className="truncate">Faculty: {a.faculty_name}</span>
                                <span className="font-mono text-slate-500 text-[9px]">{a.student_reg_no}</span>
                              </div>
                            </div>
                          );
                        })}
                      </div>
                    )}

                    {/* Render Fixed Upstream Sessions (when viewing raw B.Tech timetable) */}
                    {cellSessions.length > 0 && cellAssignments.length === 0 && (
                      <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
                        {cellSessions.map((s) => (
                          <div
                            key={s.id}
                            className="p-2.5 rounded-lg border bg-sky-50/60 border-sky-200 text-slate-800 text-[11px]"
                          >
                            <div className="flex items-center justify-between gap-1 mb-1">
                              <span className="font-bold text-slate-900">{s.subject_code}</span>
                              <Badge variant="info" size="sm">
                                {s.laboratory_room}
                              </Badge>
                            </div>
                            <div className="text-slate-600 truncate" title={s.subject_name}>
                              {s.subject_name}
                            </div>
                            <div className="mt-1 text-[10px] text-slate-500 flex justify-between">
                              <span>Sec: {s.section_name} (Yr {s.btech_year})</span>
                              <span>{s.faculty_name}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}

                    {!hasContent && (
                      <div className="h-16 flex items-center justify-center text-slate-300 text-[11px] italic">
                        Empty
                      </div>
                    )}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
