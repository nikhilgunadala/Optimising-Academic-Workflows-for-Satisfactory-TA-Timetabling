import sqlite3

conn = sqlite3.connect('app.db')
cur = conn.cursor()

# 1. Update student_preferences
cols_pref = [c[1] for c in cur.execute("PRAGMA table_info(student_preferences);").fetchall()]
print("Current student_preferences columns:", cols_pref)

if "student_reg_no" not in cols_pref:
    cur.execute("ALTER TABLE student_preferences ADD COLUMN student_reg_no VARCHAR(50);")
    print("Added student_reg_no to student_preferences")
if "student_name" not in cols_pref:
    cur.execute("ALTER TABLE student_preferences ADD COLUMN student_name VARCHAR(255);")
    print("Added student_name to student_preferences")
if "subject_code" not in cols_pref:
    cur.execute("ALTER TABLE student_preferences ADD COLUMN subject_code VARCHAR(50);")
    print("Added subject_code to student_preferences")
if "subject_name" not in cols_pref:
    cur.execute("ALTER TABLE student_preferences ADD COLUMN subject_name VARCHAR(255);")
    print("Added subject_name to student_preferences")
if "years_handled" not in cols_pref:
    cur.execute("ALTER TABLE student_preferences ADD COLUMN years_handled INTEGER DEFAULT 1;")
    print("Added years_handled to student_preferences")

# 2. Update student_lab_experience
cols_exp = [c[1] for c in cur.execute("PRAGMA table_info(student_lab_experience);").fetchall()]
print("Current student_lab_experience columns:", cols_exp)

if "student_reg_no" not in cols_exp:
    cur.execute("ALTER TABLE student_lab_experience ADD COLUMN student_reg_no VARCHAR(50);")
    print("Added student_reg_no to student_lab_experience")
if "student_name" not in cols_exp:
    cur.execute("ALTER TABLE student_lab_experience ADD COLUMN student_name VARCHAR(255);")
    print("Added student_name to student_lab_experience")
if "subject_code" not in cols_exp:
    cur.execute("ALTER TABLE student_lab_experience ADD COLUMN subject_code VARCHAR(50);")
    print("Added subject_code to student_lab_experience")
if "subject_name" not in cols_exp:
    cur.execute("ALTER TABLE student_lab_experience ADD COLUMN subject_name VARCHAR(255);")
    print("Added subject_name to student_lab_experience")

# 3. Update student_availability
cols_avail = [c[1] for c in cur.execute("PRAGMA table_info(student_availability);").fetchall()]
if "student_reg_no" not in cols_avail:
    cur.execute("ALTER TABLE student_availability ADD COLUMN student_reg_no VARCHAR(50);")
if "student_name" not in cols_avail:
    cur.execute("ALTER TABLE student_availability ADD COLUMN student_name VARCHAR(255);")
if "day_of_week" not in cols_avail:
    cur.execute("ALTER TABLE student_availability ADD COLUMN day_of_week VARCHAR(20);")
if "slot_index" not in cols_avail:
    cur.execute("ALTER TABLE student_availability ADD COLUMN slot_index INTEGER;")

# 4. Backfill student_preferences
cur.execute("""
    UPDATE student_preferences
    SET 
        student_reg_no = (SELECT registration_number FROM students WHERE students.id = student_preferences.student_id),
        student_name = (SELECT full_name FROM students WHERE students.id = student_preferences.student_id),
        subject_code = (SELECT code FROM subjects WHERE subjects.id = student_preferences.subject_id),
        subject_name = (SELECT name FROM subjects WHERE subjects.id = student_preferences.subject_id),
        years_handled = COALESCE(
            (SELECT years_handled FROM student_lab_experience WHERE student_lab_experience.student_id = student_preferences.student_id AND student_lab_experience.subject_id = student_preferences.subject_id),
            1
        );
""")
print(f"Backfilled {cur.rowcount} rows in student_preferences.")

# 5. Backfill student_lab_experience
cur.execute("""
    UPDATE student_lab_experience
    SET 
        student_reg_no = (SELECT registration_number FROM students WHERE students.id = student_lab_experience.student_id),
        student_name = (SELECT full_name FROM students WHERE students.id = student_lab_experience.student_id),
        subject_code = (SELECT code FROM subjects WHERE subjects.id = student_lab_experience.subject_id),
        subject_name = (SELECT name FROM subjects WHERE subjects.id = student_lab_experience.subject_id);
""")
print(f"Backfilled {cur.rowcount} rows in student_lab_experience.")

# 6. Create clean user-friendly View in SQLite
cur.execute("DROP VIEW IF EXISTS student_preferences_detailed;")
cur.execute("""
    CREATE VIEW student_preferences_detailed AS
    SELECT 
        sp.preference_rank AS "Choice Rank",
        s.registration_number AS "Student Reg No",
        s.full_name AS "Student Name",
        s.degree_program AS "Degree",
        sub.code AS "Subject Code",
        sub.name AS "Subject Name",
        sub.btech_year AS "BTech Year",
        COALESCE(sp.years_handled, exp.years_handled, 1) AS "Years Handled (Experience)",
        sp.created_at AS "Submitted At"
    FROM student_preferences sp
    LEFT JOIN students s ON sp.student_id = s.id
    LEFT JOIN subjects sub ON sp.subject_id = sub.id
    LEFT JOIN student_lab_experience exp ON exp.student_id = sp.student_id AND exp.subject_id = sp.subject_id
    ORDER BY s.registration_number, sp.preference_rank;
""")
print("Created view: student_preferences_detailed")

conn.commit()

# Inspect updated rows
print("\nUpdated rows in student_preferences:")
rows = cur.execute("SELECT preference_rank, student_reg_no, student_name, subject_code, subject_name, years_handled FROM student_preferences;").fetchall()
for r in rows:
    print(" ", r)

print("\nRows from view student_preferences_detailed:")
v_rows = cur.execute("SELECT * FROM student_preferences_detailed;").fetchall()
for r in v_rows:
    print(" ", r)

conn.close()
