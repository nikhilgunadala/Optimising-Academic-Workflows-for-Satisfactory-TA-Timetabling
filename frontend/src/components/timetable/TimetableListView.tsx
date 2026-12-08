import React from 'react';
import { SchedulingAssignmentResult } from '../../types';
import { Badge } from '../common/Badge';

interface TimetableListViewProps {
  assignments: SchedulingAssignmentResult[];
  highlightStudentId?: string;
}

export const TimetableListView: React.FC<TimetableListViewProps> = ({
  assignments,
  highlightStudentId,
}) => {
  if (assignments.length === 0) {
    return (
      <div className="p-8 text-center text-slate-400 bg-white border border-slate-200 rounded-xl">
        No timetable assignments found.
      </div>
    );
  }

  return (
    <div className="overflow-x-auto border border-slate-200 rounded-xl bg-white shadow-sm">
      <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
        <thead className="bg-slate-50 text-slate-700 font-semibold">
          <tr>
            <th className="px-4 py-3">Day</th>
            <th className="px-4 py-3">Time Slot</th>
            <th className="px-4 py-3">Subject</th>
            <th className="px-4 py-3">Laboratory</th>
            <th className="px-4 py-3">Assigned TA</th>
            <th className="px-4 py-3">Degree</th>
            <th className="px-4 py-3">Faculty</th>
            <th className="px-4 py-3">Match Details</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {assignments.map((a) => {
            const isMine = highlightStudentId && a.student_id === highlightStudentId;
            return (
              <tr
                key={a.assignment_id}
                className={`hover:bg-slate-50 transition-colors ${
                  isMine ? 'bg-brand-50/50 font-medium' : ''
                }`}
              >
                <td className="px-4 py-3 font-medium text-slate-900">{a.day_of_week}</td>
                <td className="px-4 py-3 text-slate-600">Slot {a.slot_index}</td>
                <td className="px-4 py-3">
                  <div className="font-bold text-slate-900">{a.subject_code}</div>
                  <div className="text-slate-500 text-[11px] truncate max-w-xs">{a.subject_name}</div>
                </td>
                <td className="px-4 py-3">
                  <Badge variant="neutral">{a.laboratory_room}</Badge>
                </td>
                <td className="px-4 py-3">
                  <div className="text-slate-900 font-medium">{a.student_name}</div>
                  <div className="text-slate-400 font-mono text-[11px]">{a.student_reg_no}</div>
                </td>
                <td className="px-4 py-3">
                  <Badge variant={a.degree_program === 'PHD' ? 'purple' : 'info'}>
                    {a.degree_program}
                  </Badge>
                </td>
                <td className="px-4 py-3 text-slate-700">{a.faculty_name}</td>
                <td className="px-4 py-3 space-x-1">
                  {a.guide_matched && <Badge variant="success">Guide Match</Badge>}
                  {a.domain_matched && <Badge variant="info">Domain Match</Badge>}
                  {a.preference_rank && (
                    <Badge variant="warning">Pref #{a.preference_rank}</Badge>
                  )}
                  {a.years_handled && (
                    <Badge variant="neutral">{a.years_handled}y Exp</Badge>
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};

