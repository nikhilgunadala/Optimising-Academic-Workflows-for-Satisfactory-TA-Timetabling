import sqlite3

conn = sqlite3.connect('app.db')
cur = conn.cursor()

tables = cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';").fetchall()
print(f"Total Tables in c:\\Users\\nikhi\\OneDrive\\문서\\UROP\\app.db: {len(tables)}\n")

for t in sorted(tables):
    t_name = t[0]
    count = cur.execute(f"SELECT count(*) FROM {t_name};").fetchone()[0]
    cols = [col[1] for col in cur.execute(f"PRAGMA table_info({t_name});").fetchall()]
    print(f"Table: {t_name:<25} | Rows: {count:<6} | Columns: {len(cols)}")

conn.close()
