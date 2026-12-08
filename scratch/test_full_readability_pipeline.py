import os
import sys
import sqlite3

sys.path.insert(0, os.path.abspath('.'))

from backend.app.db.session import SyncSessionLocal
from backend.app.services.dataset_import_service import DatasetImportService
from backend.app.services.scheduling_service import SchedulingService
from backend.app.schemas.scheduling import SchedulingParameters

# 1. Test Dataset Import
print("--- 1. Testing Dataset Import ---")
db = SyncSessionLocal()
with open('final_dataset_100_100.xlsx', 'rb') as f:
    report = DatasetImportService.import_excel_dataset(db, f.read(), filename="final_dataset_100_100.xlsx")
db.close()
print("Import report:", report)

# 2. Test Timetable Generation
print("\n--- 2. Testing Timetable Generation ---")
db = SyncSessionLocal()
params = SchedulingParameters(
    max_time_per_pass_seconds=2.0,
    random_seed=42,
    num_search_workers=8
)
resp = SchedulingService.generate_timetable(db, params=params)
print(f"Generated version: {resp.version_tag} | Status: {resp.status} | Total: {resp.total_sessions} | Assigned: {resp.assigned_sessions}")
db.close()

# 3. Direct SQLite Readability Verification
print("\n--- 3. Verifying Direct SQLite Tables ---")
conn = sqlite3.connect('app.db')
cur = conn.cursor()

print("\n[A] Table: btech_lab_sessions (First 3 rows):")
for r in cur.execute("SELECT day_of_week, slot_index, time_range, btech_year, subject_code, subject_name, section_name, laboratory_room, faculty_name FROM btech_lab_sessions LIMIT 3;").fetchall():
    print(" ", r)

print("\n[B] Table: timetable_assignments (First 3 rows):")
for r in cur.execute("SELECT student_reg_no, student_name, degree_program, subject_code, subject_name, day_of_week, slot_index, time_range, laboratory_room, faculty_name, section_name FROM timetable_assignments WHERE version_id = (SELECT id FROM timetable_versions ORDER BY created_at DESC LIMIT 1) LIMIT 3;").fetchall():
    print(" ", r)

print("\n[C] Table: students (First 3 rows):")
for r in cur.execute("SELECT registration_number, full_name, degree_program, department_code, guide_employee_id, guide_name, user_email FROM students LIMIT 3;").fetchall():
    print(" ", r)

print("\n[D] Table: faculties (First 3 rows):")
for r in cur.execute("SELECT employee_id, full_name, email, department_code, research_areas_text FROM faculties LIMIT 3;").fetchall():
    print(" ", r)

print("\n[E] View: view_master_timetable (First 3 rows):")
for r in cur.execute("SELECT * FROM view_master_timetable LIMIT 3;").fetchall():
    print(" ", r)

conn.close()
print("\nVerification successful!")
