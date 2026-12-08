import openpyxl

p1 = r'C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.user_uploaded\media_1794922196273_82fc591b.xlsx'
wb = openpyxl.load_workbook(p1, data_only=True)
print('Sheets in uploaded file:', wb.sheetnames)
for name in wb.sheetnames:
    ws = wb[name]
    headers = [cell.value for cell in ws[1] if cell.value is not None]
    print(f'Sheet {name}: rows={ws.max_row - 1}, headers={headers}')
