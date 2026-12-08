import sys
import os
sys.path.insert(0, os.path.abspath('.'))

from sqlalchemy import select
from sqlalchemy.orm import joinedload
from backend.app.db.session import SyncSessionLocal
from backend.app.models.timetable import TimetableAssignment, TimetableVersion, TimetableStatus
from backend.app.models.session import BTechLabSession
from backend.app.models.student import Student, DegreeProgram

db = SyncSessionLocal()
version = db.execute(select(TimetableVersion).order_by(TimetableVersion.created_at.desc())).scalars().first()
print(f"Checking Timetable Version: {version.version_tag} ({version.status.value})")

assignments = db.execute(
    select(TimetableAssignment)
    .options(
        joinedload(TimetableAssignment.student),
        joinedload(TimetableAssignment.session).joinedload(BTechLabSession.subject),
    )
    .where(TimetableAssignment.version_id == version.id)
).scalars().all()

print(f"Total assignments: {len(assignments)}")

student_loads = {}
mtech_viol = 0
phd_viol = 0
mtech_yr_viol = 0
phd_yr_viol = 0

for a in assignments:
    sid = a.student_id
    student_loads[sid] = student_loads.get(sid, 0) + 1
    prog = a.student.degree_program
    subj_yr = a.session.subject.btech_year

    if prog == DegreeProgram.MTECH:
        if subj_yr != 1:
            mtech_yr_viol += 1
    elif prog == DegreeProgram.PHD:
        if subj_yr not in (2, 3, 4):
            phd_yr_viol += 1

mtech_max = 0
phd_max = 0
for sid, load in student_loads.items():
    st = db.get(Student, sid)
    if st.degree_program == DegreeProgram.MTECH:
        mtech_max = max(mtech_max, load)
        if load > 2:
            mtech_viol += 1
    elif st.degree_program == DegreeProgram.PHD:
        phd_max = max(phd_max, load)
        if load > 6:
            phd_viol += 1

print(f"M.Tech workload: max={mtech_max} slots/week (Cap: 2). Violations: {mtech_viol}")
print(f"M.Tech year violations (Must be Year 1 only): {mtech_yr_viol}")
print(f"Ph.D. workload: max={phd_max} slots/week (Cap: 6). Violations: {phd_viol}")
print(f"Ph.D. year violations (Must be Years 2, 3, 4 only): {phd_yr_viol}")
print(f"Assigned students count: {len(student_loads)} out of 320 students")

db.close()

