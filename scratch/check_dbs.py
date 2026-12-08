import os
import sqlite3

for root, dirs, files in os.walk('.'):
    # skip .git and node_modules
    if 'node_modules' in root or '.git' in root or '.venv' in root:
        continue
    for f in files:
        if f.endswith('.db'):
            p = os.path.join(root, f)
            print(f"Database file found: {p} (Size: {os.path.getsize(p)} bytes)")
            try:
                conn = sqlite3.connect(p)
                cur = conn.cursor()
                tables = cur.execute("SELECT name FROM sqlite_master WHERE type='table';").fetchall()
                print(f"  Tables ({len(tables)}): {[t[0] for t in tables]}")
                conn.close()
            except Exception as e:
                print(f"  Error reading {p}: {e}")
