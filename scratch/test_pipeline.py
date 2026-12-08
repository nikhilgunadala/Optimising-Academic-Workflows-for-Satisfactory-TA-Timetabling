import os
import sys
import time

sys.path.insert(0, os.path.abspath('.'))

from backend.app.db.session import SyncSessionLocal
from backend.app.services.dataset_import_service import DatasetImportService
from backend.app.services.eligibility_service import EligibilityService
from backend.app.scheduler.engine import CPSATSchedulerEngine
from backend.app.schemas.scheduling import SchedulingParameters
from backend.app.models.student import Student, DegreeProgram
from backend.app.models.timetable import TimetableAssignment

excel_path = r'c:\Users\nikhi\OneDrive\문서\UROP\final_dataset_100_100.xlsx'
with open(excel_path, 'rb') as f:
    file_bytes = f.read()

db = SyncSessionLocal()

print("--- 1. Testing Dataset Import ---")
t0 = time.perf_counter()
report = DatasetImportService.import_excel_dataset(db, file_bytes, filename="final_dataset_100_100.xlsx")
db.commit()
t_import = time.perf_counter() - t0
print(f"Import completed in {t_import:.2f} seconds!")
print(f"Report: {report}")

print("\n--- 2. Testing Eligibility Graph Construction ---")
t0 = time.perf_counter()
candidate_graph = EligibilityService.build_candidate_graph(db)
t_graph = time.perf_counter() - t0
print(f"Eligibility graph built in {t_graph:.2f} seconds! (Sessions: {len(candidate_graph)})")

print("\n--- 3. Testing Scheduler Engine ---")
params = SchedulingParameters(
    max_time_per_pass_seconds=2.0,
    random_seed=42,
    num_search_workers=8
)
t0 = time.perf_counter()
engine = CPSATSchedulerEngine()
status, stats, passes, assignments, unassigned, metrics = engine.solve(candidate_graph, params)
t_solve = time.perf_counter() - t0
print(f"Solver completed in {t_solve:.2f} seconds with status: {status.value}!")
print(f"Total sessions: {stats.total_sessions}")
print(f"Assigned sessions: {len(assignments)}")
print(f"Unassigned sessions: {len(unassigned)}")

for p in passes:
    print(f"  Pass {p.pass_number} ({p.name}): status={p.status.value}, time={p.solve_time_ms}ms, val={p.optimum_value}, constraint={p.constraint_added}")

# Count assignments per student
student_counts = {}
for sess_id, student_id in assignments.items():
    student_counts[student_id] = student_counts.get(student_id, 0) + 1

students = db.query(Student).all()
mtech_students = [s for s in students if s.degree_program == DegreeProgram.MTECH]
phd_students = [s for s in students if s.degree_program == DegreeProgram.PHD]

mtech_loads = [student_counts.get(s.id, 0) for s in mtech_students]
phd_loads = [student_counts.get(s.id, 0) for s in phd_students]

print(f"\n--- 4. Workload Policy Verification ---")
print(f"M.Tech Students (Total: {len(mtech_students)}):")
print(f"  Slots set: {set(mtech_loads)} (Target: exactly {{2}} slots)")
print(f"  Hours set: {set(l * 2 for l in mtech_loads)} (Target: exactly {{4}} hours)")
print(f"  All 100 M.Tech students have exactly 2 slots (4 hours): {all(l == 2 for l in mtech_loads)}")

print(f"\nPh.D. Students (Total: {len(phd_students)}):")
print(f"  Slots set: {set(phd_loads)} (Target: exactly {{3}} slots)")
print(f"  Hours set: {set(l * 2 for l in phd_loads)} (Target: exactly {{6}} hours)")
print(f"  All 100 Ph.D. students have exactly 3 slots (6 hours): {all(l == 3 for l in phd_loads)}")

db.close()
