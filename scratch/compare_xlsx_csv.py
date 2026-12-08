import os
import openpyxl
import pandas as pd

excel_path = r"c:\Users\nikhi\OneDrive\문서\UROP\university_dataset_complete.xlsx"
wb = openpyxl.load_workbook(excel_path, read_only=True)
print("Sheets in university_dataset_complete.xlsx:", wb.sheetnames)

csv_dir = r"c:\Users\nikhi\OneDrive\문서\UROP\dataset_csv"
for s in wb.sheetnames:
    csv_file = os.path.join(csv_dir, f"{s.lower()}.csv")
    if os.path.exists(csv_file):
        df_csv = pd.read_csv(csv_file)
        print(f"Sheet '{s}': CSV rows={len(df_csv)}")
    else:
        print(f"Sheet '{s}': No matching CSV found at {csv_file}")
