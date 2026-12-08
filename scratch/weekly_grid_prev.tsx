Created At: 2026-11-14T12:50:33+05:30
Completed At: 2026-11-14T12:50:33+05:30
Created At: 2026-11-14T12:50:33+05:30
Completed At: 2026-11-14T12:50:33+05:30
Showing lines 1-144 of 144
1: import React from 'react';
2: import { DayOfWeek, SchedulingAssignmentResult, BTechLabSession } from '../../types';
3: import { Badge } from '../common/Badge';
4: 
5: interface WeeklyTimetableGridProps {
6:   assignments?: SchedulingAssignmentResult[];
7:   sessions?: BTechLabSession[];
8:   highlightStudentId?: string;
9: }
10: 
11: export const WeeklyTimetableGrid: React.FC<WeeklyTimetableGridProps> = ({
12:   assignments = [],
13:   sessions = [],
14:   highlightStudentId,
15: }) => {
16:   const days: DayOfWeek[] = ['MONDAY', 'TUESDAY', 'WEDNESDAY', 'THURSDAY', 'FRIDAY'];
17:   const slotLabels = [
18:     { index: 1, time: '09:00 - 11:00', label: 'Slot 1' },
19:     { index: 2, time: '11:00 - 13:00', label: 'Slot 2' },
20:     { index: 3, time: '13:00 - 15:00', label: 'Slot 3' },
21:     { index: 4, time: '15:00 - 17:00', label: 'Slot 4' },
22:   ];
23: 
24:   // Helper to find items matching (day, slot_index)
25:   const getCellAssignments = (day: DayOfWeek, slotIndex: number) => {
26:     return assignments.filter((a) => a.day_of_week === day && a.slot_index === slotIndex);
27:   };
28: 
29:   const getCellSessions = (day: DayOfWeek, slotIndex: number) => {
30:     return sessions.filter((s) => s.day_of_week === day && s.slot_index === slotIndex);
31:   };
32: 
33:   return (
34:     <div className="overflow-x-auto border border-slate-200 rounded-xl bg-white shadow-sm">
35:       <table className="min-w-full divide-y divide-slate-200 text-left text-xs">
36:         <thead className="bg-slate-50">
37:           <tr>
38:             <th className="px-4 py-3 font-semibold text-slate-700 w-32 border-r border-slate-200">
39:               Time Slot
40:             </th>
41:             {days.map((day) => (
42:               <th
43:                 key={day}
44:                 className="px-4 py-3 font-semibold text-slate-700 te
<truncated 3400 bytes>
           );
101:                         })}
102:                       </div>
103:                     )}
104: 
105:                     {/* Render Fixed Upstream Sessions (when viewing raw B.Tech timetable) */}
106:                     {cellSessions.length > 0 && cellAssignments.length === 0 && (
107:                       <div className="space-y-2">
108:                         {cellSessions.map((s) => (
109:                           <div
110:                             key={s.id}
111:                             className="p-2.5 rounded-lg border bg-sky-50/60 border-sky-200 text-slate-800 text-[11px]"
112:                           >
113:                             <div className="flex items-center justify-between gap-1 mb-1">
114:                               <span className="font-bold text-slate-900">{s.subject_code}</span>
115:                               <Badge variant="info" size="sm">
116:                                 {s.laboratory_room}
117:                               </Badge>
118:                             </div>
119:                             <div className="text-slate-600 truncate">{s.subject_name}</div>
120:                             <div className="mt-1 text-[10px] text-slate-500 flex justify-between">
121:                               <span>Sec: {s.section_name} (Yr {s.btech_year})</span>
122:                               <span>{s.faculty_name}</span>
123:                             </div>
124:                           </div>
125:                         ))}
126:                       </div>
127:                     )}
128: 
129:                     {!hasContent && (
130:                       <div className="h-16 flex items-center justify-center text-slate-300 text-[11px] italic">
131:                         Empty
132:                       </div>
133:                     )}
134:                   </td>
135:                 );
136:               })}
137:             </tr>
138:           ))}
139:         </tbody>
140:       </table>
141:     </div>
142:   );
143: };
144: 