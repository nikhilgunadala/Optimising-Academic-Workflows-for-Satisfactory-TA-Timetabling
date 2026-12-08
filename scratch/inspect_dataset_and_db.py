import os
import sqlite3
import pandas as pd

csv_dir = r"c:\Users\nikhi\OneDrive\문서\UROP\dataset_csv"
print("--- CSV FILES IN dataset_csv ---")
for f in sorted(os.listdir(csv_dir)):
    if f.endswith('.csv'):
        path = os.path.join(csv_dir, f)
        df = pd.read_csv(path)
        print(f"{f}: shape={df.shape}, cols={list(df.columns[:5])}...")
        if 'student_type' in df.columns or 'type' in df.columns:
            col = 'student_type' if 'student_type' in df.columns else 'type'
            print(f"  {col} counts:\n{df[col].value_counts().to_dict()}")

print("\n--- DATABASE: root app.db ---")
conn = sqlite3.connect(r"c:\Users\nikhi\OneDrive\문서\UROP\app.db")
cursor = conn.cursor()
tables = [row[0] for row in cursor.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
print(f"Total tables: {len(tables)}")
for t in tables:
    try:
        cnt = cursor.execute(f"SELECT COUNT(*) FROM [{t}]").fetchone()[0]
        print(f"  {t}: {cnt} rows")
    except Exception as e:
        print(f"  {t}: error {e}")
conn.close()
