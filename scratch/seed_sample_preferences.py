import os
import sys
import uuid
import shutil
import sqlite3

sys.path.insert(0, os.path.abspath('.'))

from backend.app.db.session import SyncSessionLocal
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.academic import Subject
from backend.app.models.preference import StudentPreference, StudentLabExperience

db = SyncSessionLocal()

students = db.query(Student).all()
subjects = db.query(Subject).all()

c_prog_subjs = [s for s in subjects if s.is_c_programming]
higher_subjs = [s for s in subjects if not s.is_c_programming]

print(f"Total students: {len(students)}, C Prog subjs: {len(c_prog_subjs)}, Higher subjs: {len(higher_subjs)}")

# Seed preferences for 40 MTech students and 40 PhD students
pref_count = 0
for i, st in enumerate(students[:80]):
    if st.degree_program == DegreeProgram.MTECH:
        eligible_subjs = c_prog_subjs
    else:
        eligible_subjs = higher_subjs
    
    # Give 1 or 2 preferences
    for rank, subj in enumerate(eligible_subjs[:2], start=1):
        pref = StudentPreference(
            id=uuid.uuid4(),
            student_id=st.id,
            subject_id=subj.id,
            preference_rank=rank,
            student_reg_no=st.registration_number,
            student_name=st.full_name,
            subject_code=subj.code,
            subject_name=subj.name,
            years_handled=rank
        )
        db.add(pref)
        pref_count += 1
        
        # Also add experience
        exp = StudentLabExperience(
            id=uuid.uuid4(),
            student_id=st.id,
            subject_id=subj.id,
            years_handled=rank,
            student_reg_no=st.registration_number,
            student_name=st.full_name,
            subject_code=subj.code,
            subject_name=subj.name
        )
        db.add(exp)

db.commit()
print(f"Seeded {pref_count} preferences with full human-readable fields!")
db.close()

# Copy to frontend/app.db
shutil.copy2("app.db", "frontend/app.db")
print("Synchronized to frontend/app.db")
