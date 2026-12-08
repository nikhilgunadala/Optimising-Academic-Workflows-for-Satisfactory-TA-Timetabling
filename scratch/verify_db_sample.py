import sqlite3

conn = sqlite3.connect('app.db')
cur = conn.cursor()

print("Sample Students:")
for r in cur.execute("SELECT registration_number, full_name, degree_program FROM students LIMIT 5;").fetchall():
    print(" ", r)

print("\nSample Sessions:")
for r in cur.execute("SELECT academic_year, semester, is_active FROM btech_lab_sessions LIMIT 5;").fetchall():
    print(" ", r)

print("\nSample Admin Users:")
for r in cur.execute("SELECT email, role, is_active FROM users WHERE role='ADMIN';").fetchall():
    print(" ", r)

conn.close()
