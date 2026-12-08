import os
import pandas as pd

csv_dir = r"c:\Users\nikhi\OneDrive\문서\UROP\dataset_csv"
for f in sorted(os.listdir(csv_dir)):
    if f.endswith('.csv'):
        print(f"=== {f} ===")
        df = pd.read_csv(os.path.join(csv_dir, f))
        print("Columns:", list(df.columns))
        print(df.head(2))
        print()
