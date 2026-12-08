import os
import sys
import shutil

sys.path.insert(0, os.path.abspath('.'))

from backend.app.db.session import SyncSessionLocal
from backend.app.services.scheduling_service import SchedulingService
from backend.app.schemas.scheduling import SchedulingParameters
from backend.app.models.timetable import TimetableAssignment

db = SyncSessionLocal()
params = SchedulingParameters(
    version_tag="Master_500_Schedule_Final",
    max_time_per_pass_seconds=10.0,
    random_seed=42,
    num_search_workers=8
)
res = SchedulingService.generate_timetable(db=db, params=params)
db.commit()

print(f"Schedule solved: {res.assigned_sessions}/{res.total_sessions} assigned ({res.solver_status.value})")

# Count how many assignments matched preference
match_cnt = sum(1 for a in res.assignments if a.preference_rank is not None)
print(f"Assignments matched with preference rank: {match_cnt} / {res.assigned_sessions}")
db.close()

# Sync to frontend/app.db
shutil.copy2("app.db", "frontend/app.db")
print("Synchronized to frontend/app.db")
