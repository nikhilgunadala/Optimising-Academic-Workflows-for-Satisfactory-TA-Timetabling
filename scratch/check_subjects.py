import openpyxl

p1 = r'C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.user_uploaded\media_1794922196273_82fc591b.xlsx'
wb = openpyxl.load_workbook(p1, data_only=True)
ws = wb['Subjects']
for r in ws.iter_rows(values_only=True):
    print(r)
