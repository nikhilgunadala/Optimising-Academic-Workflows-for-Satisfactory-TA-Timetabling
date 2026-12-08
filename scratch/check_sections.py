import openpyxl
from collections import defaultdict

p1 = r'C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.user_uploaded\media_1794922196273_82fc591b.xlsx'
wb = openpyxl.load_workbook(p1, data_only=True)
ws = wb['Sections']
h = [cell.value for cell in ws[1] if cell.value is not None]
sec_by_year = defaultdict(list)
for r in ws.iter_rows(min_row=2, values_only=True):
    name = r[h.index('section_name')]
    yr = int(r[h.index('btech_year')])
    sec_by_year[yr].append(name)

for yr, secs in sorted(sec_by_year.items()):
    print(f"Year {yr}: {len(secs)} sections. Sample: {secs[:5]}")
