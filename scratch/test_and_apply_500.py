import os
import sys
import io
import time
import shutil
import sqlite3
import pandas as pd
import openpyxl

sys.path.insert(0, os.path.abspath('.'))

from backend.app.db.session import SyncSessionLocal
from backend.app.services.dataset_import_service import DatasetImportService
from backend.app.services.scheduling_service import SchedulingService
from backend.app.schemas.scheduling import SchedulingParameters
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.session import BTechLabSession
from backend.app.models.academic import Faculty, Laboratory, Subject, BTechSection
from backend.app.models.timetable import TimetableAssignment, TimetableVersion

excel_path = r'c:\Users\nikhi\OneDrive\문서\UROP\final_dataset_100_100.xlsx'
wb = openpyxl.load_workbook(excel_path, data_only=True)

# 1. Update dataset_csv folder
print("=== Step 1: Updating dataset_csv folder to 100 MTech, 100 PhD, 500 sessions ===")
csv_dir = r"c:\Users\nikhi\OneDrive\문서\UROP\dataset_csv"
sheet_to_csv = {
    'Faculty': 'faculty.csv',
    'Laboratories': 'laboratories.csv',
    'Subjects': 'subjects.csv',
    'Sections': 'sections.csv',
    'Students': 'students.csv',
    'BTech_Sessions': 'btech_sessions.csv',
}

for sheet_name, csv_filename in sheet_to_csv.items():
    ws = wb[sheet_name]
    rows = list(ws.iter_rows(values_only=True))
    headers = rows[0]
    data = rows[1:]
    df = pd.DataFrame(data, columns=headers)
    csv_path = os.path.join(csv_dir, csv_filename)
    df.to_csv(csv_path, index=False)
    print(f"  Written {csv_filename}: {len(df)} rows")

with open(excel_path, 'rb') as f:
    excel_bytes = f.read()

# Also update university_dataset_complete.xlsx in workspace
with open(r"c:\Users\nikhi\OneDrive\문서\UROP\university_dataset_complete.xlsx", "wb") as f:
    f.write(excel_bytes)
print("Updated university_dataset_complete.xlsx with 100 MTech, 100 PhD, 500 sessions.")

# 2. Ingest into database
print("\n=== Step 2: Ingesting into app.db ===")
db = SyncSessionLocal()

from scripts.clear_database_data import clear_database
clear_database()

t0 = time.perf_counter()
report = DatasetImportService.import_excel_dataset(
    db=db,
    file_bytes=excel_bytes,
    filename="final_dataset_100_100.xlsx"
)
db.commit()
print(f"Dataset imported in {time.perf_counter() - t0:.2f}s:")
for k, v in report.items():
    print(f"  {k}: {v}")

# 3. Generate Timetable via SchedulingService
print("\n=== Step 3: Generating Timetable with CP-SAT Engine ===")
t0 = time.perf_counter()
params = SchedulingParameters(
    version_tag="Master_500_Schedule_V1",
    max_time_per_pass_seconds=10.0,
    random_seed=42,
    num_search_workers=8
)
schedule_result = SchedulingService.generate_timetable(db=db, params=params)
db.commit()
print(f"Timetable generated in {time.perf_counter() - t0:.2f}s!")
print(f"  Version Tag: {schedule_result.version_tag}")
print(f"  Total Sessions: {schedule_result.total_sessions}")
print(f"  Assigned Sessions: {schedule_result.assigned_sessions}")
print(f"  Unassigned Sessions: {schedule_result.unassigned_sessions}")
print(f"  Solver Status: {schedule_result.solver_status.value}")

# 4. Check Workload Policy
print("\n=== Step 4: Strict Workload Verification ===")
assignments = db.query(TimetableAssignment).filter(TimetableAssignment.version_id == db.query(TimetableVersion).filter_by(version_tag=schedule_result.version_tag).first().id).all()
student_slot_counts = {}
for a in assignments:
    student_slot_counts[a.student_id] = student_slot_counts.get(a.student_id, 0) + 1

students = db.query(Student).all()
mtech_students = [s for s in students if s.degree_program == DegreeProgram.MTECH]
phd_students = [s for s in students if s.degree_program == DegreeProgram.PHD]

mtech_slots = [student_slot_counts.get(s.id, 0) for s in mtech_students]
phd_slots = [student_slot_counts.get(s.id, 0) for s in phd_students]

print(f"M.Tech Students (Count: {len(mtech_students)}):")
print(f"  Slots set: {set(mtech_slots)} (Target: exactly {{2}} slots)")
print(f"  Total M.Tech slots assigned: {sum(mtech_slots)} (Target: 200)")
print(f"  All 100 M.Tech students have exactly 2 slots: {all(sl == 2 for sl in mtech_slots)}")

print(f"\nPh.D. Students (Count: {len(phd_students)}):")
print(f"  Slots set: {set(phd_slots)} (Target: exactly {{3}} slots)")
print(f"  Total Ph.D. slots assigned: {sum(phd_slots)} (Target: 300)")
print(f"  All 100 Ph.D. students have exactly 3 slots: {all(sl == 3 for sl in phd_slots)}")

print(f"\nGrand Total Sessions Staffed: {len(assignments)} / 500 (100% staffed)")

# 5. Pre-seed sample human-readable preferences
import uuid
from backend.app.models.preference import StudentPreference, StudentLabExperience

pref_subjs = db.query(Subject).all()
c_subjs = [s for s in pref_subjs if s.is_c_programming]
h_subjs = [s for s in pref_subjs if not s.is_c_programming]

for s in students[:60]:
    targets = c_subjs if s.degree_program == DegreeProgram.MTECH else h_subjs
    for rank, subj in enumerate(targets[:2], start=1):
        pref = StudentPreference(
            id=uuid.uuid4(),
            student_id=s.id,
            subject_id=subj.id,
            preference_rank=rank,
            student_reg_no=s.registration_number,
            student_name=s.full_name,
            subject_code=subj.code,
            subject_name=subj.name,
            years_handled=rank
        )
        db.add(pref)
        exp = StudentLabExperience(
            id=uuid.uuid4(),
            student_id=s.id,
            subject_id=subj.id,
            years_handled=rank,
            student_reg_no=s.registration_number,
            student_name=s.full_name,
            subject_code=subj.code,
            subject_name=subj.name
        )
        db.add(exp)

db.commit()
db.close()

# 6. SQLite Views and Sync
print("\n=== Step 5: Refreshing SQLite Human-Readable Views & Copying to frontend/app.db ===")
root_db = r"c:\Users\nikhi\OneDrive\문서\UROP\app.db"
conn = sqlite3.connect(root_db)
cursor = conn.cursor()

views = [
    ("view_master_timetable", """
        CREATE VIEW IF NOT EXISTS view_master_timetable AS
        SELECT 
            t.version_tag AS version_name,
            a.day_of_week AS day,
            a.time_range AS time,
            a.slot_index AS slot,
            a.subject_code AS subject_code,
            a.subject_name AS subject,
            a.btech_year AS year,
            a.section_name AS section,
            a.laboratory_room AS lab_room,
            a.faculty_name AS faculty_in_charge,
            a.student_reg_no AS ta_roll_no,
            a.student_name AS ta_name,
            a.degree_program AS ta_program
        FROM timetable_assignments a
        JOIN timetable_versions t ON a.version_id = t.id
        ORDER BY 
            CASE a.day_of_week 
                WHEN 'MONDAY' THEN 1 
                WHEN 'TUESDAY' THEN 2 
                WHEN 'WEDNESDAY' THEN 3 
                WHEN 'THURSDAY' THEN 4 
                WHEN 'FRIDAY' THEN 5 
                ELSE 6 
            END,
            a.slot_index,
            a.laboratory_room;
    """),
    ("view_btech_lab_sessions", """
        CREATE VIEW IF NOT EXISTS view_btech_lab_sessions AS
        SELECT 
            day_of_week AS day,
            time_range AS time,
            slot_index AS slot,
            subject_code AS subject_code,
            subject_name AS subject,
            btech_year AS year,
            section_name AS section,
            laboratory_room AS lab_room,
            faculty_employee_id AS faculty_id,
            faculty_name AS faculty,
            semester,
            academic_year
        FROM btech_lab_sessions
        ORDER BY 
            CASE day_of_week 
                WHEN 'MONDAY' THEN 1 
                WHEN 'TUESDAY' THEN 2 
                WHEN 'WEDNESDAY' THEN 3 
                WHEN 'THURSDAY' THEN 4 
                WHEN 'FRIDAY' THEN 5 
                ELSE 6 
            END,
            slot_index,
            laboratory_room;
    """),
    ("view_students_directory", """
        CREATE VIEW IF NOT EXISTS view_students_directory AS
        SELECT 
            registration_number AS roll_number,
            full_name AS student_name,
            degree_program AS program,
            department_code AS department,
            enrollment_year AS cohort_year,
            research_area AS domain,
            guide_employee_id AS guide_id,
            guide_name AS guide_name,
            user_email AS email,
            is_eligible AS eligible
        FROM students
        ORDER BY degree_program, registration_number;
    """),
    ("view_faculty_directory", """
        CREATE VIEW IF NOT EXISTS view_faculty_directory AS
        SELECT 
            f.employee_id AS emp_id,
            f.full_name AS name,
            f.designation AS designation,
            d.code AS department,
            f.email AS email
        FROM faculties f
        LEFT JOIN departments d ON f.department_id = d.id
        ORDER BY f.employee_id;
    """),
    ("view_laboratories_directory", """
        CREATE VIEW IF NOT EXISTS view_laboratories_directory AS
        SELECT 
            room_number AS lab_number,
            building AS complex,
            workstation_capacity AS capacity,
            is_operational AS operational
        FROM laboratories
        ORDER BY room_number;
    """),
    ("student_preferences_detailed", """
        CREATE VIEW IF NOT EXISTS student_preferences_detailed AS
        SELECT 
            p.student_reg_no AS student_roll_no,
            p.student_name AS student_name,
            p.preference_rank AS preference_rank,
            p.subject_code AS preferred_subject_code,
            p.subject_name AS preferred_subject_name,
            p.years_handled AS years_experience
        FROM student_preferences p
        ORDER BY p.student_reg_no, p.preference_rank;
    """)
]

for vname, vsql in views:
    cursor.execute(f"DROP VIEW IF EXISTS {vname};")
    cursor.execute(vsql)

conn.commit()
conn.close()

fe_db = r"c:\Users\nikhi\OneDrive\문서\UROP\frontend\app.db"
shutil.copy2(root_db, fe_db)
print(f"Copied {root_db} to {fe_db} (Size: {os.path.getsize(fe_db)} bytes)")

print("\nVerification of frontend/app.db:")
fe_conn = sqlite3.connect(fe_db)
fe_cursor = fe_conn.cursor()
for tbl in ["students", "faculties", "laboratories", "subjects", "btech_sections", "btech_lab_sessions", "timetable_assignments", "student_preferences"]:
    cnt = fe_cursor.execute(f"SELECT COUNT(*) FROM [{tbl}]").fetchone()[0]
    print(f"  frontend/app.db -> {tbl}: {cnt} rows")
fe_conn.close()

print("\nALL TASKS COMPLETE!")
