import sqlite3

conn = sqlite3.connect('app.db')
cur = conn.cursor()

tables = [t[0] for t in cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';").fetchall()]

for t in sorted(tables):
    cols = cur.execute(f"PRAGMA table_info({t});").fetchall()
    col_names = [c[1] for c in cols]
    print(f"Table: {t}")
    print(f"  Columns: {col_names}")
    row = cur.execute(f"SELECT * FROM {t} LIMIT 1;").fetchone()
    if row:
        print(f"  Sample row: {row[:5]}...")
    print()

conn.close()
