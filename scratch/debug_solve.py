import sys
import os
sys.path.insert(0, os.path.abspath('.'))

from backend.app.db.session import SyncSessionLocal
from backend.app.services.eligibility_service import EligibilityService
from backend.app.scheduler.engine import CPSATSchedulerEngine
from backend.app.schemas.scheduling import SchedulingParameters

db = SyncSessionLocal()
graphs = EligibilityService.build_candidate_graph(db)
print(f"Built graphs: {len(graphs)} sessions. Total candidates: {sum(len(g.candidates) for g in graphs)}")

params = SchedulingParameters(version_tag='DEBUG_RUN', max_time_per_pass_seconds=5, num_search_workers=4)
status, stats, passes, assigns, unassigned, evals = CPSATSchedulerEngine.solve(graphs, params)
print("Solver status:", status)
for p in passes:
    print(f"Pass {p.pass_number} ({p.name}): status={p.status}, optimum={p.optimum_value}, time={p.solve_time_ms}ms, constraint={p.constraint_added}")
print(f"Assigned: {len(assigns)}, Unassigned: {len(unassigned)}")
db.close()
