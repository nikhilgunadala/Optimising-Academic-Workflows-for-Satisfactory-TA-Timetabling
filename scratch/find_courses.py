import openpyxl
import re

path = r'C:/Users/nikhi/.gemini/antigravity/brain/6ebbccda-2177-4f01-b743-8bde92c4bec4/.user_uploaded/media_1794633268902_929df5ae.xlsx'
wb = openpyxl.load_workbook(path, data_only=True)
sheet = wb.active

course_patterns = set()
for r in sheet.iter_rows(min_row=2, values_only=True):
    if not any(r): continue
    course_sec = str(r[4]).strip()
    course_patterns.add(course_sec)

print("Total course_sec patterns:", len(course_patterns))
codes = set()
for c in course_patterns:
    match = re.search(r'([A-Z]{3}\d{3})', c)
    if match:
        codes.add(match.group(1))
    else:
        # Check non standard
        parts = c.split()
        codes.add(parts[2] if len(parts) > 2 else c)

print("Codes found:", sorted(list(codes)))

