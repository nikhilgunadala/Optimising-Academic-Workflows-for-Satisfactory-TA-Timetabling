import openpyxl

p1 = r'C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.user_uploaded\media_1794922196273_82fc591b.xlsx'
wb = openpyxl.load_workbook(p1, data_only=True)
ws = wb['Students']
rows = list(ws.iter_rows(values_only=True))
h = rows[0]
prog_idx = h.index('degree_program')
mtech = [r for r in rows[1:] if 'PH' not in str(r[prog_idx]).upper()]
phd = [r for r in rows[1:] if 'PH' in str(r[prog_idx]).upper()]

print(f"Total students: {len(rows)-1}")
print(f"Total M.Tech: {len(mtech)}")
print(f"Total Ph.D.: {len(phd)}")
