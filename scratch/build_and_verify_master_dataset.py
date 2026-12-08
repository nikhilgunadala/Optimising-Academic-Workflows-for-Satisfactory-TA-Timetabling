import os
import sys
from collections import defaultdict
from ortools.sat.python import cp_model
import openpyxl

excel_path = r'C:\Users\nikhi\.gemini\antigravity\brain\6ebbccda-2177-4f01-b743-8bde92c4bec4\.user_uploaded\media_1794674940429_4f8e1ac2.xlsx'
wb = openpyxl.load_workbook(excel_path, data_only=True)

# 1. Read existing sheets
ws_fac = wb['Faculty']
ws_lab = wb['Laboratories']
ws_sub = wb['Subjects']
ws_sec = wb['Sections']
ws_stu = wb['Students']
ws_ses = wb['BTech_Sessions']

fac_rows = list(ws_fac.iter_rows(values_only=True))
lab_rows = list(ws_lab.iter_rows(values_only=True))
sub_rows = list(ws_sub.iter_rows(values_only=True))
sec_rows = list(ws_sec.iter_rows(values_only=True))
stu_rows = list(ws_stu.iter_rows(values_only=True))
ses_rows = list(ws_ses.iter_rows(values_only=True))

h_stu = stu_rows[0]
mtech_all = [r for r in stu_rows[1:] if 'PH' not in str(r[h_stu.index('degree_program')]).upper()]
phd_all = [r for r in stu_rows[1:] if 'PH' in str(r[h_stu.index('degree_program')]).upper()]

h_ses = ses_rows[0]
y234_sess = [r for r in ses_rows[1:] if int(r[h_ses.index('btech_year')]) in (2, 3, 4)]
y1_sess_orig = [r for r in ses_rows[1:] if int(r[h_ses.index('btech_year')]) == 1]

print(f"Original Y1 sessions: {len(y1_sess_orig)}, Y2-4 sessions: {len(y234_sess)}")
print(f"Total original sessions: {len(y1_sess_orig) + len(y234_sess)}")

# Let's test solving for 59 Ph.D. students on the 177 Y2-4 sessions
model_p = cp_model.CpModel()
x_p = {}
for s_idx in range(len(phd_all)):
    for sess_idx in range(len(y234_sess)):
        x_p[(s_idx, sess_idx)] = model_p.NewBoolVar(f"xp_{s_idx}_{sess_idx}")

for sess_idx in range(len(y234_sess)):
    model_p.Add(sum(x_p[(s_idx, sess_idx)] for s_idx in range(len(phd_all))) <= 1)

sess_by_slot = defaultdict(list)
for sess_idx, r in enumerate(y234_sess):
    sess_by_slot[(r[h_ses.index('day_of_week')], int(r[h_ses.index('slot_index')]))].append(sess_idx)

for s_idx in range(len(phd_all)):
    for t_slot, s_list in sess_by_slot.items():
        if len(s_list) > 1:
            model_p.Add(sum(x_p[(s_idx, sess_idx)] for sess_idx in s_list) <= 1)

is_active_p = [model_p.NewBoolVar(f"actp_{s_idx}") for s_idx in range(len(phd_all))]
for s_idx in range(len(phd_all)):
    model_p.Add(sum(x_p[(s_idx, sess_idx)] for sess_idx in range(len(y234_sess))) == 3 * is_active_p[s_idx])

# Prioritize guide match
guide_matches = []
h_fac_id = h_ses.index('faculty_employee_id')
h_guide_id = h_stu.index('guide_employee_id')
for s_idx, s_row in enumerate(phd_all):
    s_guide = str(s_row[h_guide_id]).strip() if s_row[h_guide_id] else None
    for sess_idx, sess_row in enumerate(y234_sess):
        f_emp = str(sess_row[h_fac_id]).strip()
        if s_guide and f_emp == s_guide:
            guide_matches.append(x_p[(s_idx, sess_idx)])

model_p.Maximize(sum(is_active_p) * 1000 + sum(guide_matches))
solver_p = cp_model.CpSolver()
solver_p.parameters.num_search_workers = 8
res_p = solver_p.Solve(model_p)

print(f"Ph.D. Solve Status: {solver_p.StatusName(res_p)}")
active_phd_indices = [s_idx for s_idx in range(len(phd_all)) if solver_p.Value(is_active_p[s_idx]) == 1]
print(f"Selected {len(active_phd_indices)} Ph.D. students. All have EXACTLY 3 slots (6 hours)!")
print(f"Guide matches achieved: {sum(solver_p.Value(v) for v in guide_matches)}")
