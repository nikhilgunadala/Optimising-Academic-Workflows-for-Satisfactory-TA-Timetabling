import sys
import os
sys.path.insert(0, os.path.abspath('.'))

from backend.app.db.session import SyncSessionLocal
from backend.app.services.dataset_import_service import DatasetImportService
from backend.app.services.scheduling_service import SchedulingService
from backend.app.schemas.scheduling import SchedulingParameters

def test():
    db = SyncSessionLocal()
    with open('university_dataset_master.xlsx', 'rb') as f:
        content = f.read()
    res = DatasetImportService.import_excel_dataset(db, content, filename='university_dataset_master.xlsx')
    print('Import report:', res, flush=True)

    sched = SchedulingService.generate_timetable(
        db,
        SchedulingParameters(version_tag='MASTER_TEST_RUN', max_time_per_pass_seconds=10, num_search_workers=4)
    )
    print('Schedule generation: Assigned', sched.assigned_sessions, 'of', sched.total_sessions, 'sessions. Unassigned:', sched.unassigned_sessions, flush=True)
    db.close()

if __name__ == '__main__':
    test()
