import openpyxl
from collections import defaultdict

path = r'C:/Users/nikhi/.gemini/antigravity/brain/6ebbccda-2177-4f01-b743-8bde92c4bec4/.user_uploaded/media_1794633268902_929df5ae.xlsx'
wb = openpyxl.load_workbook(path, data_only=True)
sheet = wb.active

rows = list(sheet.iter_rows(values_only=True))
print("Sample first 10 rows:")
for r in rows[1:11]:
    print(r)

fac_counts = defaultdict(int)
venue_counts = defaultdict(int)
day_slot_counts = defaultdict(int)

for r in rows[1:]:
    if not any(r): continue
    sno, venue, day, slot, course_sec, fac, ta, cap = r[:8]
    venue_counts[venue] += 1
    day_slot_counts[(day, slot)] += 1
    if fac:
        for f in str(fac).split(','):
            fac_counts[f.strip()] += 1

print("\nVenues count:", len(venue_counts))
print("Faculties count:", len(fac_counts))
for f, cnt in sorted(fac_counts.items(), key=lambda x: -x[1])[:10]:
    print(f"  {f}: {cnt} sessions")

