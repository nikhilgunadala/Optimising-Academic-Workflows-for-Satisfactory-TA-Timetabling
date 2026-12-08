import openpyxl

wb = openpyxl.load_workbook(r'c:\Users\nikhi\OneDrive\문서\UROP\final_dataset_100_100.xlsx', data_only=True)
print("Sheets:", wb.sheetnames)
for s in wb.sheetnames:
    ws = wb[s]
    rows = list(ws.iter_rows(values_only=True))
    print(f"Sheet {s}: {len(rows)-1} data rows, columns={rows[0]}")
    if s == 'Students':
        mtech = sum(1 for r in rows[1:] if 'PH' not in str(r[4]).upper())
        phd = sum(1 for r in rows[1:] if 'PH' in str(r[4]).upper())
        print(f"  M.Tech count: {mtech}, Ph.D. count: {phd}")
    if s == 'BTech_Sessions':
        y1 = sum(1 for r in rows[1:] if int(r[6]) == 1)
        y234 = sum(1 for r in rows[1:] if int(r[6]) in (2, 3, 4))
        print(f"  Year 1 sessions: {y1}, Year 2-4 sessions: {y234}, Total: {len(rows)-1}")
