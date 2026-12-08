import sqlite3

conn = sqlite3.connect('app.db')
cur = conn.cursor()
cur.execute("DELETE FROM student_preferences WHERE student_reg_no = 'MT2026001';")
cur.execute("DELETE FROM student_lab_experience WHERE student_reg_no = 'MT2026001';")
conn.commit()
print("Cleaned up test record. Remaining preferences count:", cur.execute("SELECT count(*) FROM student_preferences;").fetchone()[0])
conn.close()
