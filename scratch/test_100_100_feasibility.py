import os
import sys
from collections import defaultdict
import openpyxl
from ortools.sat.python import cp_model

excel_path = r'C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.user_uploaded\media_1794674940429_4f8e1ac2.xlsx'
wb = openpyxl.load_workbook(excel_path, data_only=True)

# 1. Read Students
ws_stu = wb['Students']
stu_rows = list(ws_stu.iter_rows(values_only=True))
h_stu = stu_rows[0]
mtech_all = [r for r in stu_rows[1:] if 'PH' not in str(r[h_stu.index('degree_program')]).upper()]
phd_all = [r for r in stu_rows[1:] if 'PH' in str(r[h_stu.index('degree_program')]).upper()]

mtech_100 = mtech_all[:100]
phd_100 = phd_all[:100]

print(f"M.Tech 100 students selected (Available: {len(mtech_all)})")
print(f"Ph.D. 100 students selected (Available: {len(phd_all)})")

# 2. Read Faculty and Labs
ws_fac = wb['Faculty']
fac_rows = list(ws_fac.iter_rows(values_only=True))
fac_list = [r[fac_rows[0].index('employee_id')] for r in fac_rows[1:]]

ws_lab = wb['Laboratories']
lab_rows = list(ws_lab.iter_rows(values_only=True))
lab_list = [r[lab_rows[0].index('room_number')] for r in lab_rows[1:]]

# Read Subjects
ws_sub = wb['Subjects']
sub_rows = list(ws_sub.iter_rows(values_only=True))
h_sub = sub_rows[0]
y1_subjs = [r[h_sub.index('code')] for r in sub_rows[1:] if int(r[h_sub.index('btech_year')]) == 1]
y234_subjs = [(r[h_sub.index('code')], int(r[h_sub.index('btech_year')])) for r in sub_rows[1:] if int(r[h_sub.index('btech_year')]) in (2, 3, 4)]

# Read Sections
ws_sec = wb['Sections']
sec_rows = list(ws_sec.iter_rows(values_only=True))
h_sec = sec_rows[0]
y1_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 1]
y2_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 2]
y3_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 3]
y4_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 4]

print(f"Faculty: {len(fac_list)}, Labs: {len(lab_list)}")
print(f"Y1 Sections: {len(y1_secs)}, Y2 Sections: {len(y2_secs)}, Y3: {len(y3_secs)}, Y4: {len(y4_secs)}")
