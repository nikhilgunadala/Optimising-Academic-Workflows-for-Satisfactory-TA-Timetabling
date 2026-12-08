import sqlite3

def run_migration():
    conn = sqlite3.connect('app.db')
    cur = conn.cursor()

    def get_columns(table_name):
        return [c[1] for c in cur.execute(f"PRAGMA table_info({table_name});").fetchall()]

    print("=== 1. Updating timetable_assignments ===")
    cols = get_columns("timetable_assignments")
    new_cols_assignments = [
        ("student_reg_no", "VARCHAR(50)"),
        ("student_name", "VARCHAR(255)"),
        ("degree_program", "VARCHAR(20)"),
        ("subject_code", "VARCHAR(50)"),
        ("subject_name", "VARCHAR(255)"),
        ("day_of_week", "VARCHAR(20)"),
        ("slot_index", "INTEGER"),
        ("time_range", "VARCHAR(50)"),
        ("laboratory_room", "VARCHAR(50)"),
        ("faculty_name", "VARCHAR(255)"),
        ("section_name", "VARCHAR(50)"),
        ("btech_year", "INTEGER")
    ]
    for c_name, c_type in new_cols_assignments:
        if c_name not in cols:
            cur.execute(f"ALTER TABLE timetable_assignments ADD COLUMN {c_name} {c_type};")
            print(f"  Added {c_name} to timetable_assignments")

    cur.execute("""
        UPDATE timetable_assignments
        SET 
            student_reg_no = (SELECT registration_number FROM students WHERE students.id = timetable_assignments.student_id),
            student_name = (SELECT full_name FROM students WHERE students.id = timetable_assignments.student_id),
            degree_program = (SELECT degree_program FROM students WHERE students.id = timetable_assignments.student_id),
            subject_code = (SELECT sub.code FROM btech_lab_sessions s JOIN subjects sub ON s.subject_id = sub.id WHERE s.id = timetable_assignments.session_id),
            subject_name = (SELECT sub.name FROM btech_lab_sessions s JOIN subjects sub ON s.subject_id = sub.id WHERE s.id = timetable_assignments.session_id),
            btech_year = (SELECT sub.btech_year FROM btech_lab_sessions s JOIN subjects sub ON s.subject_id = sub.id WHERE s.id = timetable_assignments.session_id),
            day_of_week = (SELECT ts.day_of_week FROM btech_lab_sessions s JOIN time_slots ts ON s.time_slot_id = ts.id WHERE s.id = timetable_assignments.session_id),
            slot_index = (SELECT ts.slot_index FROM btech_lab_sessions s JOIN time_slots ts ON s.time_slot_id = ts.id WHERE s.id = timetable_assignments.session_id),
            time_range = (SELECT SUBSTR(ts.start_time, 1, 5) || ' - ' || SUBSTR(ts.end_time, 1, 5) FROM btech_lab_sessions s JOIN time_slots ts ON s.time_slot_id = ts.id WHERE s.id = timetable_assignments.session_id),
            laboratory_room = (SELECT lab.room_number FROM btech_lab_sessions s JOIN laboratories lab ON s.laboratory_id = lab.id WHERE s.id = timetable_assignments.session_id),
            faculty_name = (SELECT fac.full_name FROM btech_lab_sessions s JOIN faculties fac ON s.faculty_id = fac.id WHERE s.id = timetable_assignments.session_id),
            section_name = (SELECT sec.section_name FROM btech_lab_sessions s JOIN btech_sections sec ON s.section_id = sec.id WHERE s.id = timetable_assignments.session_id);
    """)
    print(f"  Backfilled {cur.rowcount} rows in timetable_assignments")

    print("\n=== 2. Updating btech_lab_sessions ===")
    cols = get_columns("btech_lab_sessions")
    new_cols_sessions = [
        ("subject_code", "VARCHAR(50)"),
        ("subject_name", "VARCHAR(255)"),
        ("btech_year", "INTEGER"),
        ("section_name", "VARCHAR(50)"),
        ("laboratory_room", "VARCHAR(50)"),
        ("faculty_employee_id", "VARCHAR(50)"),
        ("faculty_name", "VARCHAR(255)"),
        ("day_of_week", "VARCHAR(20)"),
        ("slot_index", "INTEGER"),
        ("time_range", "VARCHAR(50)")
    ]
    for c_name, c_type in new_cols_sessions:
        if c_name not in cols:
            cur.execute(f"ALTER TABLE btech_lab_sessions ADD COLUMN {c_name} {c_type};")
            print(f"  Added {c_name} to btech_lab_sessions")

    cur.execute("""
        UPDATE btech_lab_sessions
        SET 
            subject_code = (SELECT code FROM subjects WHERE subjects.id = btech_lab_sessions.subject_id),
            subject_name = (SELECT name FROM subjects WHERE subjects.id = btech_lab_sessions.subject_id),
            btech_year = (SELECT btech_year FROM subjects WHERE subjects.id = btech_lab_sessions.subject_id),
            section_name = (SELECT section_name FROM btech_sections WHERE btech_sections.id = btech_lab_sessions.section_id),
            laboratory_room = (SELECT room_number FROM laboratories WHERE laboratories.id = btech_lab_sessions.laboratory_id),
            faculty_employee_id = (SELECT employee_id FROM faculties WHERE faculties.id = btech_lab_sessions.faculty_id),
            faculty_name = (SELECT full_name FROM faculties WHERE faculties.id = btech_lab_sessions.faculty_id),
            day_of_week = (SELECT day_of_week FROM time_slots WHERE time_slots.id = btech_lab_sessions.time_slot_id),
            slot_index = (SELECT slot_index FROM time_slots WHERE time_slots.id = btech_lab_sessions.time_slot_id),
            time_range = (SELECT SUBSTR(start_time, 1, 5) || ' - ' || SUBSTR(end_time, 1, 5) FROM time_slots WHERE time_slots.id = btech_lab_sessions.time_slot_id);
    """)
    print(f"  Backfilled {cur.rowcount} rows in btech_lab_sessions")

    print("\n=== 3. Updating students ===")
    cols = get_columns("students")
    new_cols_students = [
        ("department_code", "VARCHAR(20)"),
        ("guide_employee_id", "VARCHAR(50)"),
        ("guide_name", "VARCHAR(255)"),
        ("user_email", "VARCHAR(255)")
    ]
    for c_name, c_type in new_cols_students:
        if c_name not in cols:
            cur.execute(f"ALTER TABLE students ADD COLUMN {c_name} {c_type};")
            print(f"  Added {c_name} to students")

    cur.execute("""
        UPDATE students
        SET 
            department_code = (SELECT code FROM departments WHERE departments.id = students.department_id),
            guide_employee_id = (SELECT employee_id FROM faculties WHERE faculties.id = students.guide_faculty_id),
            guide_name = (SELECT full_name FROM faculties WHERE faculties.id = students.guide_faculty_id),
            user_email = (SELECT email FROM users WHERE users.id = students.user_id);
    """)
    print(f"  Backfilled {cur.rowcount} rows in students")

    print("\n=== 4. Updating faculties ===")
    cols = get_columns("faculties")
    new_cols_fac = [
        ("department_code", "VARCHAR(20)"),
        ("research_areas_text", "VARCHAR(500)")
    ]
    for c_name, c_type in new_cols_fac:
        if c_name not in cols:
            cur.execute(f"ALTER TABLE faculties ADD COLUMN {c_name} {c_type};")
            print(f"  Added {c_name} to faculties")

    cur.execute("""
        UPDATE faculties
        SET 
            department_code = (SELECT code FROM departments WHERE departments.id = faculties.department_id),
            research_areas_text = (
                SELECT GROUP_CONCAT(research_area, ', ') 
                FROM faculty_research_areas 
                WHERE faculty_research_areas.faculty_id = faculties.id
            );
    """)
    print(f"  Backfilled {cur.rowcount} rows in faculties")

    print("\n=== 5. Updating faculty_research_areas ===")
    cols = get_columns("faculty_research_areas")
    new_cols_fra = [
        ("faculty_employee_id", "VARCHAR(50)"),
        ("faculty_name", "VARCHAR(255)")
    ]
    for c_name, c_type in new_cols_fra:
        if c_name not in cols:
            cur.execute(f"ALTER TABLE faculty_research_areas ADD COLUMN {c_name} {c_type};")
            print(f"  Added {c_name} to faculty_research_areas")

    cur.execute("""
        UPDATE faculty_research_areas
        SET 
            faculty_employee_id = (SELECT employee_id FROM faculties WHERE faculties.id = faculty_research_areas.faculty_id),
            faculty_name = (SELECT full_name FROM faculties WHERE faculties.id = faculty_research_areas.faculty_id);
    """)
    print(f"  Backfilled {cur.rowcount} rows in faculty_research_areas")

    print("\n=== 6. Updating subjects ===")
    cols = get_columns("subjects")
    if "department_code" not in cols:
        cur.execute("ALTER TABLE subjects ADD COLUMN department_code VARCHAR(20);")
        print("  Added department_code to subjects")

    cur.execute("""
        UPDATE subjects
        SET department_code = (SELECT code FROM departments WHERE departments.id = subjects.department_id);
    """)
    print(f"  Backfilled {cur.rowcount} rows in subjects")

    print("\n=== 7. Updating btech_sections ===")
    cols = get_columns("btech_sections")
    if "department_code" not in cols:
        cur.execute("ALTER TABLE btech_sections ADD COLUMN department_code VARCHAR(20);")
        print("  Added department_code to btech_sections")

    cur.execute("""
        UPDATE btech_sections
        SET department_code = (SELECT code FROM departments WHERE departments.id = btech_sections.department_id);
    """)
    print(f"  Backfilled {cur.rowcount} rows in btech_sections")

    print("\n=== 8. Updating timetable_conflicts ===")
    cols = get_columns("timetable_conflicts")
    new_cols_conf = [
        ("subject_code", "VARCHAR(50)"),
        ("subject_name", "VARCHAR(255)"),
        ("laboratory_room", "VARCHAR(50)"),
        ("faculty_name", "VARCHAR(255)"),
        ("day_of_week", "VARCHAR(20)"),
        ("slot_index", "INTEGER"),
        ("section_name", "VARCHAR(50)")
    ]
    for c_name, c_type in new_cols_conf:
        if c_name not in cols:
            cur.execute(f"ALTER TABLE timetable_conflicts ADD COLUMN {c_name} {c_type};")
            print(f"  Added {c_name} to timetable_conflicts")

    cur.execute("""
        UPDATE timetable_conflicts
        SET 
            subject_code = (SELECT sub.code FROM btech_lab_sessions s JOIN subjects sub ON s.subject_id = sub.id WHERE s.id = timetable_conflicts.session_id),
            subject_name = (SELECT sub.name FROM btech_lab_sessions s JOIN subjects sub ON s.subject_id = sub.id WHERE s.id = timetable_conflicts.session_id),
            laboratory_room = (SELECT lab.room_number FROM btech_lab_sessions s JOIN laboratories lab ON s.laboratory_id = lab.id WHERE s.id = timetable_conflicts.session_id),
            faculty_name = (SELECT fac.full_name FROM btech_lab_sessions s JOIN faculties fac ON s.faculty_id = fac.id WHERE s.id = timetable_conflicts.session_id),
            day_of_week = (SELECT ts.day_of_week FROM btech_lab_sessions s JOIN time_slots ts ON s.time_slot_id = ts.id WHERE s.id = timetable_conflicts.session_id),
            slot_index = (SELECT ts.slot_index FROM btech_lab_sessions s JOIN time_slots ts ON s.time_slot_id = ts.id WHERE s.id = timetable_conflicts.session_id),
            section_name = (SELECT sec.section_name FROM btech_lab_sessions s JOIN btech_sections sec ON s.section_id = sec.id WHERE s.id = timetable_conflicts.session_id);
    """)
    print(f"  Backfilled {cur.rowcount} rows in timetable_conflicts")

    print("\n=== 9. Creating User-Friendly Database Views ===")

    # Master Timetable View
    cur.execute("DROP VIEW IF EXISTS view_master_timetable;")
    cur.execute("""
        CREATE VIEW view_master_timetable AS
        SELECT 
            v.version_tag AS "Schedule Version",
            a.day_of_week AS "Day",
            a.slot_index AS "Slot #",
            a.time_range AS "Timing",
            a.btech_year AS "BTech Year",
            a.subject_code AS "Subject Code",
            a.subject_name AS "Subject Name",
            a.section_name AS "Section",
            a.laboratory_room AS "Lab Room",
            a.faculty_name AS "Faculty Supervisor",
            a.student_reg_no AS "TA Roll No",
            a.student_name AS "TA Name",
            a.degree_program AS "TA Degree"
        FROM timetable_assignments a
        JOIN timetable_versions v ON a.version_id = v.id
        ORDER BY v.created_at DESC, a.day_of_week, a.slot_index, a.laboratory_room;
    """)
    print("  Created view_master_timetable")

    # Lab Sessions View
    cur.execute("DROP VIEW IF EXISTS view_btech_lab_sessions;")
    cur.execute("""
        CREATE VIEW view_btech_lab_sessions AS
        SELECT 
            s.day_of_week AS "Day",
            s.slot_index AS "Slot #",
            s.time_range AS "Timing",
            s.btech_year AS "BTech Year",
            s.subject_code AS "Subject Code",
            s.subject_name AS "Subject Name",
            s.section_name AS "Section",
            s.laboratory_room AS "Lab Room",
            s.faculty_employee_id AS "Faculty ID",
            s.faculty_name AS "Faculty Name",
            s.semester AS "Semester",
            s.academic_year AS "Academic Year"
        FROM btech_lab_sessions s
        ORDER BY s.day_of_week, s.slot_index, s.laboratory_room;
    """)
    print("  Created view_btech_lab_sessions")

    # Students Directory View
    cur.execute("DROP VIEW IF EXISTS view_students_directory;")
    cur.execute("""
        CREATE VIEW view_students_directory AS
        SELECT 
            registration_number AS "Roll Number",
            full_name AS "Full Name",
            degree_program AS "Degree",
            department_code AS "Department",
            enrollment_year AS "Batch Year",
            guide_employee_id AS "Guide ID",
            guide_name AS "Guide Name",
            research_area AS "Research Area",
            user_email AS "Email",
            CASE WHEN is_eligible = 1 THEN 'Active' ELSE 'Inactive' END AS "Status"
        FROM students
        ORDER BY registration_number;
    """)
    print("  Created view_students_directory")

    # Faculty Directory View
    cur.execute("DROP VIEW IF EXISTS view_faculty_directory;")
    cur.execute("""
        CREATE VIEW view_faculty_directory AS
        SELECT 
            employee_id AS "Employee ID",
            full_name AS "Faculty Name",
            email AS "Email",
            department_code AS "Department",
            research_areas_text AS "Research Areas"
        FROM faculties
        ORDER BY employee_id;
    """)
    print("  Created view_faculty_directory")

    # Laboratories Directory View
    cur.execute("DROP VIEW IF EXISTS view_laboratories_directory;")
    cur.execute("""
        CREATE VIEW view_laboratories_directory AS
        SELECT 
            room_number AS "Room Number",
            building AS "Building",
            workstation_capacity AS "Workstations",
            CASE WHEN is_operational = 1 THEN 'Operational' ELSE 'Under Maintenance' END AS "Status"
        FROM laboratories
        ORDER BY room_number;
    """)
    print("  Created view_laboratories_directory")

    conn.commit()
    conn.close()
    print("\n>>> All database tables and views successfully migrated to human-readable fields! <<<")

if __name__ == '__main__':
    run_migration()
