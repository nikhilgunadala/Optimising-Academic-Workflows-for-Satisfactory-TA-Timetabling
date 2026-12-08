import os
import sys
import uuid
import shutil
import sqlite3
import time

sys.path.insert(0, os.path.abspath('.'))

root_db = r"c:\Users\nikhi\OneDrive\문서\UROP\app.db"

# Direct SQLite connection with 60s timeout to write preferences cleanly
conn = sqlite3.connect(root_db, timeout=60)
conn.execute("PRAGMA busy_timeout = 60000;")
conn.execute("PRAGMA foreign_keys = OFF;")
cur = conn.cursor()

# 1. Fetch all students
cur.execute("SELECT id, registration_number, full_name, degree_program, enrollment_year, research_area FROM students ORDER BY registration_number;")
students = cur.fetchall()

# 2. Fetch all subjects
cur.execute("SELECT id, code, name, btech_year, is_c_programming FROM subjects;")
subjects = cur.fetchall()

sub_by_code = {s[1]: s for s in subjects}
c_subjs = [s for s in subjects if s[4]]
higher_subjs = [s for s in subjects if not s[4]]

domain_map = {
    'Machine Learning': ['CSE303', 'CSE457', 'CSE204'],
    'Deep Learning': ['CSE457', 'CSE303', 'CSE204'],
    'Computer Networks': ['CSE301', 'CSE469', 'CSE302'],
    'Edge Computing': ['CSE469', 'CSE301', 'CSE302'],
    'Operating Systems': ['CSE302', 'CSE305', 'CSE202'],
    'Cyber Security': ['CSE461', 'CSE301', 'CSE302'],
    'Vulnerability Analysis': ['CSE461', 'CSE301', 'CSE204'],
    'Big Data Management': ['CSE465', 'CSE303', 'CSE309'],
    'DAA': ['CSE204', 'CSE202', 'CSE305'],
    'Computer Organisation and Architecture': ['CSE305', 'CSE302', 'CSE202'],
    'Oops with C++': ['CSE202', 'CSE204', 'CSE309'],
    'Advanced Java Programming': ['CSE309', 'CSE202', 'CSE465'],
}

# Clear previous preferences and experience
cur.execute("DELETE FROM student_preferences;")
cur.execute("DELETE FROM student_lab_experience;")

now_str = time.strftime('%Y-%m-%d %H:%M:%S')

mtech_cnt = 0
phd_cnt = 0

for st_id, reg_no, full_name, degree_prog, enroll_yr, res_area in students:
    if degree_prog == 'MTECH':
        sub = c_subjs[0]
        sub_id, sub_code, sub_name, b_yr, is_c = sub
        exp_yrs = 1 if enroll_yr == 2026 else 2
        pref_id = uuid.uuid4().hex
        exp_id = uuid.uuid4().hex
        
        cur.execute("""
            INSERT INTO student_preferences 
            (id, student_id, subject_id, preference_rank, created_at, student_reg_no, student_name, subject_code, subject_name, years_handled)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (pref_id, st_id, sub_id, 1, now_str, reg_no, full_name, sub_code, sub_name, exp_yrs))
        
        cur.execute("""
            INSERT INTO student_lab_experience 
            (id, student_id, subject_id, years_handled, created_at, student_reg_no, student_name, subject_code, subject_name)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (exp_id, st_id, sub_id, exp_yrs, now_str, reg_no, full_name, sub_code, sub_name))
        
        mtech_cnt += 1
    else:
        # Ph.D. students: Top 3 choices based on domain
        area = res_area or 'Machine Learning'
        pref_codes = domain_map.get(area, ['CSE303', 'CSE301', 'CSE204'])
        cohort_exp = max(1, 2027 - (enroll_yr or 2026))
        
        for rank, code in enumerate(pref_codes[:3], start=1):
            if code in sub_by_code:
                sub = sub_by_code[code]
                sub_id, sub_code, sub_name, b_yr, is_c = sub
                exp_yrs = max(1, cohort_exp - rank + 1)
                pref_id = uuid.uuid4().hex
                exp_id = uuid.uuid4().hex
                
                cur.execute("""
                    INSERT INTO student_preferences 
                    (id, student_id, subject_id, preference_rank, created_at, student_reg_no, student_name, subject_code, subject_name, years_handled)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (pref_id, st_id, sub_id, rank, now_str, reg_no, full_name, sub_code, sub_name, exp_yrs))
                
                cur.execute("""
                    INSERT INTO student_lab_experience 
                    (id, student_id, subject_id, years_handled, created_at, student_reg_no, student_name, subject_code, subject_name)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                """, (exp_id, st_id, sub_id, exp_yrs, now_str, reg_no, full_name, sub_code, sub_name))
                
                phd_cnt += 1

conn.commit()
conn.execute("PRAGMA foreign_keys = ON;")

total_prefs = cur.execute("SELECT COUNT(*) FROM student_preferences;").fetchone()[0]
total_exp = cur.execute("SELECT COUNT(*) FROM student_lab_experience;").fetchone()[0]
print(f"Direct SQLite write complete!")
print(f"  M.Tech preference records: {mtech_cnt}")
print(f"  Ph.D. preference records: {phd_cnt}")
print(f"  Total student_preferences: {total_prefs}")
print(f"  Total student_lab_experience: {total_exp}")

# Refresh view
cur.execute("DROP VIEW IF EXISTS student_preferences_detailed;")
cur.execute("""
    CREATE VIEW student_preferences_detailed AS
    SELECT 
        p.student_reg_no AS student_roll_no,
        p.student_name AS student_name,
        s.degree_program AS degree_program,
        p.preference_rank AS preference_rank,
        p.subject_code AS preferred_subject_code,
        p.subject_name AS preferred_subject_name,
        p.years_handled AS years_experience
    FROM student_preferences p
    JOIN students s ON p.student_id = s.id
    ORDER BY s.degree_program, p.student_reg_no, p.preference_rank;
""")
conn.commit()
conn.close()

# Synchronize to frontend/app.db
fe_db = r"c:\Users\nikhi\OneDrive\문서\UROP\frontend\app.db"
shutil.copy2(root_db, fe_db)
print(f"Synchronized to {fe_db} (Size: {os.path.getsize(fe_db)} bytes)")

# Verify sample
fe_conn = sqlite3.connect(fe_db)
fe_cur = fe_conn.cursor()
print("\nSample M.Tech Preferences from frontend/app.db (student_preferences_detailed):")
for row in fe_cur.execute("SELECT * FROM student_preferences_detailed WHERE degree_program='MTECH' LIMIT 3;").fetchall():
    print(" ", row)

print("\nSample Ph.D. Preferences from frontend/app.db (student_preferences_detailed):")
for row in fe_cur.execute("SELECT * FROM student_preferences_detailed WHERE degree_program='PHD' LIMIT 5;").fetchall():
    print(" ", row)
fe_conn.close()

print("\nSUCCESS!")
