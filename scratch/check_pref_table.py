import sqlite3

conn = sqlite3.connect('app.db')
cur = conn.cursor()

print("PRAGMA table_info(student_preferences):")
for col in cur.execute("PRAGMA table_info(student_preferences);").fetchall():
    print(" ", col)

print("\nRows in student_preferences:")
for row in cur.execute("SELECT * FROM student_preferences LIMIT 10;").fetchall():
    print(" ", row)

print("\nPRAGMA table_info(student_lab_experience):")
for col in cur.execute("PRAGMA table_info(student_lab_experience);").fetchall():
    print(" ", col)

print("\nRows in student_lab_experience:")
for row in cur.execute("SELECT * FROM student_lab_experience LIMIT 10;").fetchall():
    print(" ", row)

conn.close()
