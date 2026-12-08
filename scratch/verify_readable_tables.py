import sqlite3

conn = sqlite3.connect('app.db')
cur = conn.cursor()

print("--- 1. Sample from timetable_assignments ---")
cur.execute("""
    SELECT student_reg_no, student_name, degree_program, subject_code, subject_name, day_of_week, slot_index, time_range, laboratory_room, faculty_name, section_name 
    FROM timetable_assignments LIMIT 3;
""")
for r in cur.fetchall():
    print(" ", r)

print("\n--- 2. Sample from btech_lab_sessions ---")
cur.execute("""
    SELECT day_of_week, slot_index, time_range, btech_year, subject_code, subject_name, section_name, laboratory_room, faculty_name 
    FROM btech_lab_sessions LIMIT 3;
""")
for r in cur.fetchall():
    print(" ", r)

print("\n--- 3. Sample from students ---")
cur.execute("""
    SELECT registration_number, full_name, degree_program, department_code, guide_employee_id, guide_name, user_email 
    FROM students LIMIT 3;
""")
for r in cur.fetchall():
    print(" ", r)

print("\n--- 4. Sample from faculties ---")
cur.execute("""
    SELECT employee_id, full_name, email, department_code, research_areas_text 
    FROM faculties LIMIT 3;
""")
for r in cur.fetchall():
    print(" ", r)

print("\n--- 5. Sample from view_master_timetable ---")
cur.execute("""
    SELECT * FROM view_master_timetable LIMIT 3;
""")
for r in cur.fetchall():
    print(" ", r)

conn.close()
