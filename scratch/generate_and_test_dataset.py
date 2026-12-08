import os
import sys
import uuid
import openpyxl
from collections import defaultdict

# Ensure backend can be imported
sys.path.insert(0, os.path.abspath('.'))

source_excel = r'C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.user_uploaded\media_1794922196273_82fc591b.xlsx'
target_excel = r'c:\Users\nikhi\OneDrive\문서\UROP\final_dataset_100_100.xlsx'

wb_src = openpyxl.load_workbook(source_excel, data_only=True)
wb_out = openpyxl.Workbook()
# remove default sheet
wb_out.remove(wb_out.active)

# 1. Faculty
ws_src_fac = wb_src['Faculty']
ws_out_fac = wb_out.create_sheet(title='Faculty')
for r in ws_src_fac.iter_rows(values_only=True):
    ws_out_fac.append(r)
fac_rows = list(ws_src_fac.iter_rows(values_only=True))
fac_list = [r[fac_rows[0].index('employee_id')] for r in fac_rows[1:]]

# 2. Laboratories
ws_src_lab = wb_src['Laboratories']
ws_out_lab = wb_out.create_sheet(title='Laboratories')
for r in ws_src_lab.iter_rows(values_only=True):
    ws_out_lab.append(r)
lab_rows = list(ws_src_lab.iter_rows(values_only=True))
lab_list = [r[lab_rows[0].index('room_number')] for r in lab_rows[1:]]

# 3. Subjects
ws_src_sub = wb_src['Subjects']
ws_out_sub = wb_out.create_sheet(title='Subjects')
for r in ws_src_sub.iter_rows(values_only=True):
    ws_out_sub.append(r)
sub_rows = list(ws_src_sub.iter_rows(values_only=True))
h_sub = sub_rows[0]
y234_subjs = [(r[h_sub.index('code')], int(r[h_sub.index('btech_year')])) for r in sub_rows[1:] if int(r[h_sub.index('btech_year')]) in (2, 3, 4)]
y2_subjs = [s[0] for s in y234_subjs if s[1] == 2]
y3_subjs = [s[0] for s in y234_subjs if s[1] == 3]
y4_subjs = [s[0] for s in y234_subjs if s[1] == 4]

# 4. Sections
ws_src_sec = wb_src['Sections']
ws_out_sec = wb_out.create_sheet(title='Sections')
for r in ws_src_sec.iter_rows(values_only=True):
    ws_out_sec.append(r)
sec_rows = list(ws_src_sec.iter_rows(values_only=True))
h_sec = sec_rows[0]
y1_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 1]
y2_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 2]
y3_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 3]
y4_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 4]

# 5. Students: EXACTLY 100 M.Tech and 100 Ph.D.
ws_src_stu = wb_src['Students']
ws_out_stu = wb_out.create_sheet(title='Students')
stu_rows = list(ws_src_stu.iter_rows(values_only=True))
h_stu = stu_rows[0]
ws_out_stu.append(h_stu)

mtech_all = [r for r in stu_rows[1:] if 'PH' not in str(r[h_stu.index('degree_program')]).upper()]
phd_all = [r for r in stu_rows[1:] if 'PH' in str(r[h_stu.index('degree_program')]).upper()]

mtech_100 = mtech_all[:100]
phd_100 = phd_all[:100]

for r in mtech_100:
    ws_out_stu.append(r)
for r in phd_100:
    ws_out_stu.append(r)

print(f"Added {len(mtech_100)} M.Tech students and {len(phd_100)} Ph.D. students.")

# 6. BTech_Sessions: EXACTLY 500 sessions (200 Y1 + 300 Y2-4)
ws_out_sess = wb_out.create_sheet(title='BTech_Sessions')
sess_headers = ['subject_code', 'laboratory_room', 'faculty_employee_id', 'day_of_week', 'slot_index', 'section_name', 'btech_year', 'department_code', 'academic_year', 'semester']
ws_out_sess.append(sess_headers)

days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
slots = [1, 2, 3, 4]
time_slots = [(d, s) for d in days for s in slots] # 20 time slots

# In each of the 20 slots:
# - 10 sessions for Year 1 (CSE101) -> 10 * 20 = 200 sessions (Labs 0..9, Fac 0..9)
# - 6 sessions for Year 2 -> 6 * 20 = 120 sessions (Labs 10..15, Fac 10..15)
# - 5 sessions for Year 3 -> 5 * 20 = 100 sessions (Labs 16..20, Fac 16..20)
# - 4 sessions for Year 4 -> 4 * 20 = 80 sessions (Labs 21..24, Fac 21..24)
# Total per slot = 10 + 6 + 5 + 4 = 25 sessions <= 29 labs, <= 30 faculties!
# Total sessions = 200 + 120 + 100 + 80 = 500 sessions!

all_sessions = []
for ts_idx, (d, s) in enumerate(time_slots):
    # Year 1: 10 sessions
    for k in range(10):
        lab = lab_list[k]
        fac = fac_list[k]
        sec_name = y1_secs[(ts_idx * 10 + k) % len(y1_secs)]
        row = ["CSE101", lab, fac, d, s, sec_name, 1, "CSE", 2026, "ODD"]
        all_sessions.append(row)
        ws_out_sess.append(row)

    # Year 2: 6 sessions
    for k in range(6):
        lab = lab_list[10 + k]
        fac = fac_list[10 + k]
        subj = y2_subjs[(ts_idx * 6 + k) % len(y2_subjs)]
        sec_name = y2_secs[(ts_idx * 6 + k) % len(y2_secs)]
        row = [subj, lab, fac, d, s, sec_name, 2, "CSE", 2026, "ODD"]
        all_sessions.append(row)
        ws_out_sess.append(row)

    # Year 3: 5 sessions
    for k in range(5):
        lab = lab_list[16 + k]
        fac = fac_list[16 + k]
        subj = y3_subjs[(ts_idx * 5 + k) % len(y3_subjs)]
        sec_name = y3_secs[(ts_idx * 5 + k) % len(y3_secs)]
        row = [subj, lab, fac, d, s, sec_name, 3, "CSE", 2026, "ODD"]
        all_sessions.append(row)
        ws_out_sess.append(row)

    # Year 4: 4 sessions
    for k in range(4):
        lab = lab_list[21 + k]
        fac = fac_list[21 + k]
        subj = y4_subjs[(ts_idx * 4 + k) % len(y4_subjs)]
        sec_name = y4_secs[(ts_idx * 4 + k) % len(y4_secs)]
        row = [subj, lab, fac, d, s, sec_name, 4, "CSE", 2026, "ODD"]
        all_sessions.append(row)
        ws_out_sess.append(row)

wb_out.save(target_excel)
print(f"Saved {len(all_sessions)} sessions to {target_excel}")
