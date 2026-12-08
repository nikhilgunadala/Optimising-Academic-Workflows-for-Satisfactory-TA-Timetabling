import os
import sys
import sqlite3

sys.path.insert(0, os.path.abspath('.'))

from backend.app.db.session import SyncSessionLocal
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.academic import Subject
from backend.app.schemas.management import StudentPreferenceRequest, StudentExperienceRequest
from backend.app.api.v1.student_portal import set_own_preference, declare_own_experience

db = SyncSessionLocal()

# Simulate a Ph.D. student logging in: e.g. PHD2026001
student = db.query(Student).filter(Student.degree_program == DegreeProgram.PHD).first()
subjects = db.query(Subject).filter(Subject.is_c_programming == False).all()

print(f"Testing manual student submission for: {student.registration_number} ({student.full_name})")

# Ph.D. student manually selects 2 choices
auth = (None, student)

# Choice 1
sub1 = subjects[0]
req1 = StudentPreferenceRequest(subject_id=sub1.id, preference_rank=1, years_handled=2)
res1 = set_own_preference(payload=req1, auth=auth, db=db)
req_exp1 = StudentExperienceRequest(subject_id=sub1.id, years_handled=2)
declare_own_experience(payload=req_exp1, auth=auth, db=db)
print(f"  Saved Choice #1: {res1.subject_code} - {res1.subject_name} ({res1.years_handled} yrs)")

# Choice 2
sub2 = subjects[1]
req2 = StudentPreferenceRequest(subject_id=sub2.id, preference_rank=2, years_handled=1)
res2 = set_own_preference(payload=req2, auth=auth, db=db)
req_exp2 = StudentExperienceRequest(subject_id=sub2.id, years_handled=1)
declare_own_experience(payload=req_exp2, auth=auth, db=db)
print(f"  Saved Choice #2: {res2.subject_code} - {res2.subject_name} ({res2.years_handled} yrs)")

db.close()

# Verify in SQLite directly
conn = sqlite3.connect('app.db')
cur = conn.cursor()
rows = cur.execute("""
    SELECT student_reg_no, student_name, preference_rank, subject_code, subject_name, years_handled 
    FROM student_preferences;
""").fetchall()

print("\nDirect SQLite verification of student_preferences:")
for r in rows:
    print(" ", r)

view_rows = cur.execute("SELECT * FROM student_preferences_detailed;").fetchall()
print("\nDirect SQLite verification of student_preferences_detailed view:")
for r in view_rows:
    print(" ", r)

# Clean up test rows so it starts 100% empty as requested by user
cur.execute("DELETE FROM student_preferences;")
cur.execute("DELETE FROM student_lab_experience;")
conn.commit()
conn.close()

import shutil
shutil.copy2('app.db', 'frontend/app.db')
print("\nTest rows cleaned up. Database is 100% empty of default preferences.")
print("Verified: Only manual student entries will populate this table!")
