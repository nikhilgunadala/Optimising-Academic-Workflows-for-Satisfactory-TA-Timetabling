import openpyxl

path = r'C:/Users/nikhi/.gemini/antigravity/brain/6ebbccda-2177-4f01-b743-8bde92c4bec4/.user_uploaded/media_1794633268902_929df5ae.xlsx'
wb = openpyxl.load_workbook(path, data_only=True)
print('Sheets in uploaded file:', wb.sheetnames)

for name in wb.sheetnames:
    sheet = wb[name]
    print(f"\n--- Sheet: {name} (rows: {sheet.max_row}, cols: {sheet.max_column}) ---")
    for r in range(1, min(15, sheet.max_row + 1)):
        row_vals = [sheet.cell(r, c).value for c in range(1, min(15, sheet.max_column + 1))]
        if any(v is not None for v in row_vals):
            print(f"  Row {r}: {row_vals}")

