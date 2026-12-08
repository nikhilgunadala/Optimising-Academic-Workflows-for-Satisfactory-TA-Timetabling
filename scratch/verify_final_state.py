import sqlite3

for db_path in ["app.db", "frontend/app.db"]:
    print(f"\n==================== {db_path} ====================")
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    
    tables = [
        "students", "faculties", "laboratories", "subjects", 
        "btech_sections", "btech_lab_sessions", "timetable_assignments",
        "student_preferences", "student_lab_experience"
    ]
    for t in tables:
        cnt = cur.execute(f"SELECT COUNT(*) FROM [{t}]").fetchone()[0]
        print(f"Table [{t}]: {cnt} rows")
        
    print("\nSample from 'view_master_timetable':")
    for row in cur.execute("SELECT day, time, subject, year, section, lab_room, ta_name, ta_program FROM view_master_timetable LIMIT 3").fetchall():
        print(" ", row)

    print("\nSample from 'student_preferences_detailed':")
    for row in cur.execute("SELECT student_roll_no, student_name, preference_rank, preferred_subject_code, preferred_subject_name, years_experience FROM student_preferences_detailed LIMIT 3").fetchall():
        print(" ", row)
        
    conn.close()
