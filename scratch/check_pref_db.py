import sqlite3

for db in ['app.db', 'frontend/app.db']:
    conn = sqlite3.connect(db)
    c = conn.cursor()
    cnt = c.execute('SELECT COUNT(*) FROM student_preferences').fetchone()[0]
    print(db, 'student_preferences count:', cnt)
    rows = c.execute('SELECT * FROM student_preferences LIMIT 5').fetchall()
    cols = [d[0] for d in c.description]
    print('  Columns:', cols)
    for r in rows:
        print(' ', r)
    conn.close()
