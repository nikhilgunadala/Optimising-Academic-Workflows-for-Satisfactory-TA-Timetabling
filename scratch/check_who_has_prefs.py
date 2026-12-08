import sqlite3

conn = sqlite3.connect('app.db')
c = conn.cursor()
rows = c.execute("SELECT student_reg_no, student_name, subject_code, subject_name, preference_rank FROM student_preferences").fetchall()
print(f"Total rows: {len(rows)}")
mtech_prefs = [r for r in rows if 'MT' in r[0]]
phd_prefs = [r for r in rows if 'PHD' in r[0]]
print(f"M.Tech preference rows: {len(mtech_prefs)}")
print(f"Ph.D. preference rows: {len(phd_prefs)}")
print("\nSample Ph.D. rows:")
for r in phd_prefs[:5]:
    print(" ", r)
conn.close()
