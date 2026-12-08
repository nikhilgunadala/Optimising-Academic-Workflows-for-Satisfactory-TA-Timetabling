import os
import sys
import sqlite3
import shutil

root_db = r"c:\Users\nikhi\OneDrive\문서\UROP\app.db"
fe_db = r"c:\Users\nikhi\OneDrive\문서\UROP\frontend\app.db"

# Clear default preferences from app.db
conn = sqlite3.connect(root_db, timeout=60)
conn.execute("PRAGMA busy_timeout = 60000;")
conn.execute("PRAGMA foreign_keys = OFF;")
cur = conn.cursor()

cur.execute("DELETE FROM student_preferences;")
cur.execute("DELETE FROM student_lab_experience;")
conn.commit()
conn.execute("PRAGMA foreign_keys = ON;")

pref_cnt = cur.execute("SELECT COUNT(*) FROM student_preferences;").fetchone()[0]
exp_cnt = cur.execute("SELECT COUNT(*) FROM student_lab_experience;").fetchone()[0]
print(f"app.db - student_preferences count: {pref_cnt}")
print(f"app.db - student_lab_experience count: {exp_cnt}")
conn.close()

# Copy to frontend/app.db
shutil.copy2(root_db, fe_db)
print(f"Synchronized clean database to {fe_db}")

fe_conn = sqlite3.connect(fe_db)
fe_cur = fe_conn.cursor()
fe_pref_cnt = fe_cur.execute("SELECT COUNT(*) FROM student_preferences;").fetchone()[0]
fe_exp_cnt = fe_cur.execute("SELECT COUNT(*) FROM student_lab_experience;").fetchone()[0]
print(f"frontend/app.db - student_preferences count: {fe_pref_cnt}")
print(f"frontend/app.db - student_lab_experience count: {fe_exp_cnt}")
fe_conn.close()

print("\nDefault preferences successfully cleared! Ready for manual student submission.")
