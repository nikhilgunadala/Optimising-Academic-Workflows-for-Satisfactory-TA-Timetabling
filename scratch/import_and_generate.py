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
from backend.app.models.student import Student
from backend.app.models.session import BTechLabSession
from backend.app.models.academic import Faculty, Laboratory, Subject, BTechSection
from backend.app.models.timetable import TimetableAssignment, TimetableVersion

print("=== Step 1: Building Excel Workbook from dataset_csv ===")
csv_dir = r"c:\Users\nikhi\OneDrive\문서\UROP\dataset_csv"
sheet_mapping = {
    'Laboratories': 'laboratories.csv',
    'Faculty': 'faculty.csv',
    'Subjects': 'subjects.csv',
    'Sections': 'sections.csv',
    'Students': 'students.csv',
    'BTech_Sessions': 'btech_sessions.csv',
}

wb = openpyxl.Workbook()
wb.remove(wb.active)  # remove default sheet

for sheet_name, csv_filename in sheet_mapping.items():
    csv_path = os.path.join(csv_dir, csv_filename)
    df = pd.read_csv(csv_path)
    ws = wb.create_sheet(title=sheet_name)
    # Write header
    ws.append(list(df.columns))
    # Write rows
    for row in df.itertuples(index=False):
        ws.append(list(row))
    print(f"  Added sheet '{sheet_name}' with {len(df)} rows from {csv_filename}")

# Save to bytes
excel_buffer = io.BytesIO()
wb.save(excel_buffer)
excel_bytes = excel_buffer.getvalue()

# Also save to university_dataset_complete.xlsx in workspace
with open(r"c:\Users\nikhi\OneDrive\문서\UROP\university_dataset_complete.xlsx", "wb") as f:
    f.write(excel_bytes)
print("Saved university_dataset_complete.xlsx (size:", len(excel_bytes), "bytes)")

print("\n=== Step 2: Importing Dataset into app.db via DatasetImportService ===")
db = SyncSessionLocal()

# Clear existing operational tables first
try:
    from scripts.clear_database_data import clear_database
    clear_database()
except Exception as e:
    print(f"Clear database notice: {e}")

# Ingest dataset
t0 = time.perf_counter()
report = DatasetImportService.import_excel_dataset(
    db=db,
    file_bytes=excel_bytes,
    filename="university_dataset_complete.xlsx"
)
db.commit()
print(f"Dataset imported in {time.perf_counter() - t0:.2f}s:")
for k, v in report.items():
    print(f"  {k}: {v}")

print("\n=== Step 3: Generating Timetable via SchedulingService ===")
t0 = time.perf_counter()
params = SchedulingParameters(
    version_tag="Master_Schedule_V1",
    max_time_per_pass_seconds=5.0,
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

# Verify row counts
fac_cnt = db.query(Faculty).count()
stud_cnt = db.query(Student).count()
lab_cnt = db.query(Laboratory).count()
sec_cnt = db.query(BTechSection).count()
subj_cnt = db.query(Subject).count()
sess_cnt = db.query(BTechLabSession).count()
assign_cnt = db.query(TimetableAssignment).count()

print("\n=== Database Counts in app.db ===")
print(f"  Faculty: {fac_cnt}")
print(f"  Students: {stud_cnt}")
print(f"  Laboratories: {lab_cnt}")
print(f"  Sections: {sec_cnt}")
print(f"  Subjects: {subj_cnt}")
print(f"  BTech Lab Sessions: {sess_cnt}")
print(f"  Timetable Assignments: {assign_cnt}")

db.close()

print("\n=== Step 4: Creating / Refreshing SQLite Human-Readable Views ===")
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
    print(f"  Created view: {vname}")

conn.commit()
conn.close()

print("\n=== Step 5: Synchronizing to frontend/app.db ===")
fe_db = r"c:\Users\nikhi\OneDrive\문서\UROP\frontend\app.db"
shutil.copy2(root_db, fe_db)
print(f"Copied {root_db} to {fe_db} (Size: {os.path.getsize(fe_db)} bytes)")

print("\nVerification of frontend/app.db:")
fe_conn = sqlite3.connect(fe_db)
fe_cursor = fe_conn.cursor()
for tbl in ["students", "faculties", "laboratories", "subjects", "btech_sections", "btech_lab_sessions", "timetable_assignments"]:
    cnt = fe_cursor.execute(f"SELECT COUNT(*) FROM [{tbl}]").fetchone()[0]
    print(f"  frontend/app.db -> {tbl}: {cnt} rows")
fe_conn.close()

print("\nALL TASKS COMPLETED SUCCESSFULLY!")
