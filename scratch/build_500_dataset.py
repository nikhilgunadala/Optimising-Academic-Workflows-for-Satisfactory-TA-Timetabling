import os
import sys
from collections import defaultdict
import openpyxl
from ortools.sat.python import cp_model

excel_path = r'C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.user_uploaded\media_1794674940429_4f8e1ac2.xlsx'
wb = openpyxl.load_workbook(excel_path, data_only=True)

# 1. 100 M.Tech & 100 Ph.D.
ws_stu = wb['Students']
stu_rows = list(ws_stu.iter_rows(values_only=True))
h_stu = stu_rows[0]
mtech_all = [r for r in stu_rows[1:] if 'PH' not in str(r[h_stu.index('degree_program')]).upper()]
phd_all = [r for r in stu_rows[1:] if 'PH' in str(r[h_stu.index('degree_program')]).upper()]

mtech_100 = mtech_all[:100]
phd_100 = phd_all[:100]

# 2. Labs & Faculty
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
y234_subjs = [(r[h_sub.index('code')], int(r[h_sub.index('btech_year')])) for r in sub_rows[1:] if int(r[h_sub.index('btech_year')]) in (2, 3, 4)]

# Read Sections
ws_sec = wb['Sections']
sec_rows = list(ws_sec.iter_rows(values_only=True))
h_sec = sec_rows[0]
y1_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 1]
y2_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 2]
y3_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 3]
y4_secs = [r[h_sec.index('section_name')] for r in sec_rows[1:] if int(r[h_sec.index('btech_year')]) == 4]

days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
slots = [1, 2, 3, 4]
time_slots = [(d, s) for d in days for s in slots] # 20 time slots

# We need:
# - 200 sessions for Year 1 (10 sessions per time slot, exactly 10 labs and 10 faculties per slot)
# - 300 sessions for Years 2, 3, 4 (15 sessions per time slot, exactly 15 labs and 15 faculties per slot)
# In each slot: 10 + 15 = 25 sessions <= 29 labs, <= 30 faculty! Perfect!

occupied_lab_slot = set()
occupied_fac_slot = set()
occupied_sec_slot = set()

# A. Generate 200 Year-1 sessions (C Language: CSE101)
y1_sessions = []
sess_id = 0
for ts_idx, (d, s) in enumerate(time_slots):
    # Place exactly 10 sessions in this time slot
    for k in range(10):
        lab = lab_list[k]
        fac = fac_list[k]
        sec_name = y1_secs[(ts_idx * 10 + k) % len(y1_secs)]
        occupied_lab_slot.add((lab, d, s))
        occupied_fac_slot.add((fac, d, s))
        occupied_sec_slot.add((1, sec_name, d, s))
        y1_sessions.append([
            "CSE101", lab, fac, d, s, sec_name, 1, "CSE", 2026, "ODD"
        ])

print(f"Generated {len(y1_sessions)} Year-1 sessions (Target: 200)")

# B. Generate 300 Year 2-4 sessions (15 sessions per time slot)
y234_sessions = []
# Available labs for Y2-4 in each slot: lab_list[10:25] (15 labs)
# Available fac for Y2-4 in each slot: fac_list[10:25] (15 fac)
y2_subjs = [s[0] for s in y234_subjs if s[1] == 2]
y3_subjs = [s[0] for s in y234_subjs if s[1] == 3]
y4_subjs = [s[0] for s in y234_subjs if s[1] == 4]

# In each of the 20 slots, place 15 sessions:
# 6 from Year 2 (6 * 20 = 120 sessions)
# 5 from Year 3 (5 * 20 = 100 sessions)
# 4 from Year 4 (4 * 20 = 80 sessions)
# Total = 120 + 100 + 80 = 300 sessions!
for ts_idx, (d, s) in enumerate(time_slots):
    # Year 2: 6 sessions (labs 10 to 15, fac 10 to 15)
    for k in range(6):
        lab = lab_list[10 + k]
        fac = fac_list[10 + k]
        subj = y2_subjs[(ts_idx * 6 + k) % len(y2_subjs)]
        sec_name = y2_secs[(ts_idx * 6 + k) % len(y2_secs)]
        occupied_lab_slot.add((lab, d, s))
        occupied_fac_slot.add((fac, d, s))
        occupied_sec_slot.add((2, sec_name, d, s))
        y234_sessions.append([
            subj, lab, fac, d, s, sec_name, 2, "CSE", 2026, "ODD"
        ])

    # Year 3: 5 sessions (labs 16 to 20, fac 16 to 20)
    for k in range(5):
        lab = lab_list[16 + k]
        fac = fac_list[16 + k]
        subj = y3_subjs[(ts_idx * 5 + k) % len(y3_subjs)]
        sec_name = y3_secs[(ts_idx * 5 + k) % len(y3_secs)]
        occupied_lab_slot.add((lab, d, s))
        occupied_fac_slot.add((fac, d, s))
        occupied_sec_slot.add((3, sec_name, d, s))
        y234_sessions.append([
            subj, lab, fac, d, s, sec_name, 3, "CSE", 2026, "ODD"
        ])

    # Year 4: 4 sessions (labs 21 to 24, fac 21 to 24)
    for k in range(4):
        lab = lab_list[21 + k]
        fac = fac_list[21 + k]
        subj = y4_subjs[(ts_idx * 4 + k) % len(y4_subjs)]
        sec_name = y4_secs[(ts_idx * 4 + k) % len(y4_secs)]
        occupied_lab_slot.add((lab, d, s))
        occupied_fac_slot.add((fac, d, s))
        occupied_sec_slot.add((4, sec_name, d, s))
        y234_sessions.append([
            subj, lab, fac, d, s, sec_name, 4, "CSE", 2026, "ODD"
        ])

print(f"Generated {len(y234_sessions)} Year 2-4 sessions (Target: 300)")
print(f"Total sessions generated: {len(y1_sessions) + len(y234_sessions)} (Target: 500)")

# Test M.Tech 100 solve on 200 Y1 sessions
model_m = cp_model.CpModel()
x_m = {}
for s_idx in range(len(mtech_100)):
    for sess_idx in range(len(y1_sessions)):
        x_m[(s_idx, sess_idx)] = model_m.NewBoolVar(f"xm_{s_idx}_{sess_idx}")

for sess_idx in range(len(y1_sessions)):
    model_m.Add(sum(x_m[(s_idx, sess_idx)] for s_idx in range(len(mtech_100))) == 1)

# Student slot overlap
m_slot_map = defaultdict(list)
for sess_idx, r in enumerate(y1_sessions):
    m_slot_map[(r[3], r[4])].append(sess_idx)

for s_idx in range(len(mtech_100)):
    for t_slot, s_list in m_slot_map.items():
        if len(s_list) > 1:
            model_m.Add(sum(x_m[(s_idx, sess_idx)] for sess_idx in s_list) <= 1)

# Exactly 2 slots per M.Tech student
for s_idx in range(len(mtech_100)):
    model_m.Add(sum(x_m[(s_idx, sess_idx)] for sess_idx in range(len(y1_sessions))) == 2)

solver_m = cp_model.CpSolver()
status_m = solver_m.Solve(model_m)
print(f"\nM.Tech 100 Solve Status: {solver_m.StatusName(status_m)}")
if status_m in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    loads = [sum(solver_m.Value(x_m[(s_idx, sess_idx)]) for sess_idx in range(len(y1_sessions))) for s_idx in range(len(mtech_100))]
    print(f"  ALL 100 M.Tech students have EXACTLY {set(loads)} slots ({set(l*2 for l in loads)} hours)!")

# Test Ph.D. 100 solve on 300 Y2-4 sessions
model_p = cp_model.CpModel()
x_p = {}
for s_idx in range(len(phd_100)):
    for sess_idx in range(len(y234_sessions)):
        x_p[(s_idx, sess_idx)] = model_p.NewBoolVar(f"xp_{s_idx}_{sess_idx}")

for sess_idx in range(len(y234_sessions)):
    model_p.Add(sum(x_p[(s_idx, sess_idx)] for s_idx in range(len(phd_100))) == 1)

p_slot_map = defaultdict(list)
for sess_idx, r in enumerate(y234_sessions):
    p_slot_map[(r[3], r[4])].append(sess_idx)

for s_idx in range(len(phd_100)):
    for t_slot, s_list in p_slot_map.items():
        if len(s_list) > 1:
            model_p.Add(sum(x_p[(s_idx, sess_idx)] for sess_idx in s_list) <= 1)

# Exactly 3 slots per Ph.D. student
for s_idx in range(len(phd_100)):
    model_p.Add(sum(x_p[(s_idx, sess_idx)] for sess_idx in range(len(y234_sessions))) == 3)

solver_p = cp_model.CpSolver()
status_p = solver_p.Solve(model_p)
print(f"\nPh.D. 100 Solve Status: {solver_p.StatusName(status_p)}")
if status_p in (cp_model.OPTIMAL, cp_model.FEASIBLE):
    loads_p = [sum(solver_p.Value(x_p[(s_idx, sess_idx)]) for sess_idx in range(len(y234_sessions))) for s_idx in range(len(phd_100))]
    print(f"  ALL 100 Ph.D. students have EXACTLY {set(loads_p)} slots ({set(l*2 for l in loads_p)} hours)!")
