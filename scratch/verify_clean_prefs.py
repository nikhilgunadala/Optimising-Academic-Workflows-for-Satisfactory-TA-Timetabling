import sqlite3

for db_path in ["app.db", "frontend/app.db"]:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    print(f"=== {db_path} ===")
    for tbl in ["students", "faculties", "laboratories", "subjects", "btech_sections", "btech_lab_sessions", "timetable_assignments", "student_preferences", "student_lab_experience"]:
        cnt = cur.execute(f"SELECT COUNT(*) FROM [{tbl}];").fetchone()[0]
        print(f"  {tbl}: {cnt} rows")
    conn.close()
