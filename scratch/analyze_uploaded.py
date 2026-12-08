import openpyxl
from collections import Counter

path = r'C:/Users/nikhi/.gemini/antigravity/brain/6ebbccda-2177-4f01-b743-8bde92c4bec4/.user_uploaded/media_1794633268902_929df5ae.xlsx'
wb = openpyxl.load_workbook(path, data_only=True)
sheet = wb.active

venues = set()
days = set()
slots = set()
courses = set()
faculties = set()
tas = set()

rows = list(sheet.iter_rows(values_only=True))
header = rows[0]
print("Header:", header)
print("Total rows:", len(rows) - 1)

for r in rows[1:]:
    if not any(r): continue
    sno, venue, day, slot, course_sec, fac, ta, cap = r[:8]
    if venue: venues.add(str(venue).strip())
    if day: days.add(str(day).strip())
    if slot: slots.add(str(slot).strip())
    if course_sec: courses.add(str(course_sec).strip())
    if fac:
        for f in str(fac).split(','):
            if f.strip(): faculties.add(f.strip())
    if ta:
        for t in str(ta).split(','):
            if t.strip(): tas.add(t.strip())

print(f"Unique venues ({len(venues)}):", sorted(list(venues)))
print(f"Unique days ({len(days)}):", sorted(list(days)))
print(f"Unique slots ({len(slots)}):", sorted(list(slots)))
print(f"Unique faculties ({len(faculties)}):", len(faculties), list(faculties)[:10])
print(f"Unique TAs ({len(tas)}):", len(tas), list(tas)[:10])
print(f"Sample courses/sections ({len(courses)}):", list(courses)[:15])

