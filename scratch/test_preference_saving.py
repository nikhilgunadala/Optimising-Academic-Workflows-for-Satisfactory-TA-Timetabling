import os
import sys
import sqlite3

sys.path.insert(0, os.path.abspath('.'))

from backend.app.db.session import SyncSessionLocal
from backend.app.models.student import Student
from backend.app.models.academic import Subject
from backend.app.models.preference import StudentPreference, StudentLabExperience
from backend.app.schemas.management import StudentPreferenceRequest, StudentExperienceRequest
from backend.app.api.v1.student_portal import set_own_preference, declare_own_experience

db = SyncSessionLocal()

# Pick a student and a subject
student = db.query(Student).first()
subject = db.query(Subject).first()

print(f"Testing preference entry for student: {student.registration_number} ({student.full_name})")
print(f"Subject: {subject.code} ({subject.name})")

# Simulate auth tuple
auth = (None, student)

# Set preference: Rank 1, 2 years experience
req_pref = StudentPreferenceRequest(
    subject_id=subject.id,
    preference_rank=1,
    years_handled=2
)
res_pref = set_own_preference(payload=req_pref, auth=auth, db=db)
print("\nPreference Saved Response:")
print(" ", res_pref.model_dump())

# Declare experience: 3 years
req_exp = StudentExperienceRequest(
    subject_id=subject.id,
    years_handled=3
)
res_exp = declare_own_experience(payload=req_exp, auth=auth, db=db)
print("\nExperience Saved Response:")
print(" ", res_exp.model_dump())

db.close()

# Verify directly in SQLite
conn = sqlite3.connect('app.db')
cur = conn.cursor()

print("\n--- Direct SQLite Inspection of table 'student_preferences' ---")
cur.execute("""
    SELECT preference_rank, student_reg_no, student_name, subject_code, subject_name, years_handled 
    FROM student_preferences 
    WHERE student_reg_no = ?;
""", (student.registration_number,))
for r in cur.fetchall():
    print(" ", r)

print("\n--- Direct SQLite Inspection of table 'student_lab_experience' ---")
cur.execute("""
    SELECT years_handled, student_reg_no, student_name, subject_code, subject_name 
    FROM student_lab_experience 
    WHERE student_reg_no = ?;
""", (student.registration_number,))
for r in cur.fetchall():
    print(" ", r)

print("\n--- Direct SQLite Inspection of View 'student_preferences_detailed' ---")
cur.execute("""
    SELECT * FROM student_preferences_detailed 
    WHERE "Student Reg No" = ?;
""", (student.registration_number,))
for r in cur.fetchall():
    print(" ", r)

conn.close()
