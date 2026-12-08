import sqlite3
import shutil

for db_path in ["app.db"]:
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    print("Timetable versions in app.db:")
    rows = cur.execute("SELECT id, version_tag, created_at, assigned_sessions FROM timetable_versions ORDER BY created_at;").fetchall()
    for r in rows:
        print(" ", r)
    
    # If there are old versions, let's keep only the latest version and delete old ones
    if len(rows) > 1:
        latest_id = rows[-1][0]
        latest_tag = rows[-1][1]
        print(f"Keeping latest version: {latest_tag} ({latest_id})")
        cur.execute("DELETE FROM timetable_assignments WHERE version_id != ?;", (latest_id,))
        cur.execute("DELETE FROM timetable_conflicts WHERE version_id != ?;", (latest_id,))
        cur.execute("DELETE FROM timetable_versions WHERE id != ?;", (latest_id,))
        conn.commit()
        print("Cleaned older versions!")
        
    cnt = cur.execute("SELECT COUNT(*) FROM timetable_assignments;").fetchone()[0]
    print(f"Active timetable_assignments: {cnt}")
    conn.close()

shutil.copy2("app.db", "frontend/app.db")
print("Synchronized to frontend/app.db")
